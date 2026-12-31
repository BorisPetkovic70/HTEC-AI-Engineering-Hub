"""Find packages in the registry."""

from dataclasses import dataclass
from datetime import datetime

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from htec_ai_manifest import PackageName, PackageType
from htec_ai_registry.models import Dependency, Group, Package, User, Version

# Used when a visitor or CLI doesn't choose. The API and the portal must use the same values.
FIRST_PAGE = 1
DEFAULT_PER_PAGE = 20

_PACKAGE_NAME = TypeAdapter(PackageName)  # checks a full name with the manifest's rules


@dataclass(frozen=True)
class PackageSummary:
    """A package as shown in a list. The content is that of its latest version."""

    name: str  # with namespace, e.g. `@embedded/cpp-code-review`
    type: str
    description: str
    tags: list[str]
    targets: list[str]
    latest_version: str


@dataclass(frozen=True)
class PackagePage:
    """One page of packages, and the number of packages on all pages together."""

    items: list[PackageSummary]
    total: int


def list_packages(
    session: Session,
    *,
    q: str | None = None,
    type: PackageType | None = None,
    tag: str | None = None,
    page: int = FIRST_PAGE,
    per_page: int = DEFAULT_PER_PAGE,
) -> PackagePage:
    """Return one page of the packages that have a latest version and match every given filter."""
    # Joining on the latest version leaves out packages that have none.
    matches = (
        select(
            Group.name.label("namespace"),
            Package.name,
            Package.type,
            Version.description,
            Version.tags,
            Version.targets,
            Version.version,
        )
        .join(Group, Package.group_id == Group.id)
        .join(Version, Package.latest_version_id == Version.id)
    )
    # SQL that builds one text for each package row. A word has no spaces, so it can't match across
    # two parts.
    text = func.concat_ws(
        " ",
        func.concat("@", Group.name, "/", Package.name),
        Version.description,
        func.array_to_string(Version.tags, " "),
    )
    for word in (q or "").split():
        # autoescape: % and _ are wildcards in SQL, but visitors mean the characters.
        matches = matches.where(text.icontains(word, autoescape=True))
    if type is not None:
        matches = matches.where(Package.type == type)
    if tag is not None:
        matches = matches.where(Version.tags.contains([tag]))
    total = session.scalar(select(func.count()).select_from(matches.subquery())) or 0
    rows = session.execute(
        # Two packages never share both names, so the order is the same on every page.
        matches.order_by(Package.name, Group.name).limit(per_page).offset((page - 1) * per_page)
    )
    items = [
        PackageSummary(
            name=f"@{row.namespace}/{row.name}",
            type=row.type,
            description=row.description,
            tags=row.tags,
            targets=row.targets,
            latest_version=row.version,
        )
        for row in rows
    ]
    return PackagePage(items=items, total=total)


@dataclass(frozen=True)
class Author:
    """Who published a version. The email address is left out, because it's never shown."""

    handle: str
    display_name: str


@dataclass(frozen=True)
class PackageDependency:
    """A package that another one needs, and which versions of it work."""

    name: str  # with namespace
    range: str
    has_page: bool  # False if it has only pre-releases, because then it can't be viewed


@dataclass(frozen=True)
class PackageDetail:
    """One package in detail. The content is that of its latest version."""

    name: str  # with namespace
    type: str
    description: str
    tags: list[str]
    targets: list[str]
    latest_version: str
    published_at: datetime
    author: Author
    dependencies: list[PackageDependency]
    storage_key: str  # where its archive is; never shown to visitors


def get_package(session: Session, *, namespace: str, name: str) -> PackageDetail | None:
    """Return a package, or None if it can't be viewed. The namespace includes its `@`."""
    full_name = f"{namespace}/{name}"
    try:
        # Also refuses null characters, which would be an error in PostgreSQL.
        _PACKAGE_NAME.validate_python(full_name)
    except ValidationError:
        return None
    row = session.execute(
        select(
            Package.type,
            Version.id.label("version_id"),
            Version.description,
            Version.tags,
            Version.targets,
            Version.version,
            Version.published_at,
            Version.storage_key,
            User.handle,
            User.display_name,
        )
        .join(Group, Package.group_id == Group.id)
        # Leaves out a package without a latest version, as in the list.
        .join(Version, Package.latest_version_id == Version.id)
        .join(User, Version.author_id == User.id)
        .where(Group.name == namespace.removeprefix("@"), Package.name == name)
    ).one_or_none()
    if row is None:
        return None
    return PackageDetail(
        name=full_name,
        type=row.type,
        description=row.description,
        tags=row.tags,
        targets=row.targets,
        latest_version=row.version,
        published_at=row.published_at,
        author=Author(handle=row.handle, display_name=row.display_name),
        dependencies=_list_dependencies(session, row.version_id),
        storage_key=row.storage_key,
    )


def _list_dependencies(session: Session, version_id: int) -> list[PackageDependency]:
    rows = session.execute(
        select(
            Group.name.label("namespace"),
            Package.name,
            Package.latest_version_id,
            Dependency.range,
        )
        .join(Package, Dependency.package_id == Package.id)
        .join(Group, Package.group_id == Group.id)
        .where(Dependency.version_id == version_id)
        .order_by(Package.name, Group.name)
    )
    return [
        PackageDependency(
            name=f"@{row.namespace}/{row.name}",
            range=row.range,
            has_page=row.latest_version_id is not None,
        )
        for row in rows
    ]
