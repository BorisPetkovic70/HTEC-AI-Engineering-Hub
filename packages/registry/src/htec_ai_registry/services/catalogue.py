"""Find packages in the registry."""

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from htec_ai_manifest import PackageType
from htec_ai_registry.models import Group, Package, Version

# Used when a visitor or CLI doesn't choose. The API and the portal must use the same values.
FIRST_PAGE = 1
DEFAULT_PER_PAGE = 20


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
