"""Add package versions to the registry."""

import gzip
import hashlib
import io
import tarfile
from collections.abc import Iterable
from pathlib import Path

import psycopg
import semver
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from htec_ai_manifest import Manifest, parse_manifest
from htec_ai_registry.models import Dependency, Group, Package, User, Version
from htec_ai_registry.storage import KeyExistsError, Storage

MANIFEST_FILE = "manifest.yaml"


class PublishError(Exception):
    """The version is refused. The message can be shown to its author."""


def latest_version(versions: Iterable[str]) -> str | None:
    """Return the highest version by semver that isn't a pre-release."""
    stable = [version for version in versions if semver.Version.parse(version).prerelease is None]
    return max(stable, key=semver.Version.parse, default=None)


def build_archive(folder: Path) -> tuple[Manifest, bytes]:
    """Validate a package folder and pack it as `.tar.gz`.

    The same files give the same bytes, unless the compression library (zlib) changes.
    Raises `PublishError` if the folder doesn't hold exactly the files in its manifest, and the
    errors of `parse_manifest` if the manifest is invalid.
    """
    try:
        text = (folder / MANIFEST_FILE).read_text(encoding="utf-8")
    except (FileNotFoundError, UnicodeDecodeError) as error:
        raise PublishError(f"{MANIFEST_FILE} is missing or isn't UTF-8 text") from error
    manifest = parse_manifest(text)
    expected = {MANIFEST_FILE, *manifest.files}
    found = {path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file()}
    if missing := expected - found:
        raise PublishError(f"files in the manifest that don't exist: {', '.join(sorted(missing))}")
    if unlisted := found - expected:
        raise PublishError(f"files missing from the manifest: {', '.join(sorted(unlisted))}")

    buffer = io.BytesIO()
    # gzip stores the current time by default, which would change the checksum on every build.
    # Its default compression level also differs between Python versions.
    # TarInfo's own defaults leave out the time, owner and permissions of each file.
    with (
        gzip.GzipFile(
            filename="", fileobj=buffer, mode="wb", compresslevel=9, mtime=0
        ) as compressed,
        tarfile.open(fileobj=compressed, mode="w") as tar,
    ):
        for name in sorted(expected):
            data = (folder / name).read_bytes()
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return manifest, buffer.getvalue()


def add_version(
    session: Session, storage: Storage, *, manifest: Manifest, archive: bytes, author: User
) -> Version:
    """Save a new version and its archive, and commit. A refused version leaves no row behind.

    The caller has checked that the archive belongs to the manifest and that the author may publish.
    On an error, everything uncommitted in the session is rolled back.
    """
    try:
        version = _insert_version(session, manifest, archive, author)
        # Rows first, then the file, then the commit (ADR-0003): a row never points at a missing
        # file. If the commit fails, the file stays without a row, and a retry can use it.
        _store_archive(storage, version.storage_key, manifest, archive)
        session.commit()
    except Exception:
        session.rollback()
        raise
    return version


def _insert_version(session: Session, manifest: Manifest, archive: bytes, author: User) -> Version:
    package = _find_package(session, manifest.name)
    if package is None:
        package = _insert_package(session, manifest)
    elif package.type != manifest.type:
        raise PublishError(f"{manifest.name} is a {package.type}; its type can't change")

    version = Version(
        package_id=package.id,
        version=manifest.version,
        schema_version=manifest.schema_version,
        description=manifest.description,
        targets=manifest.targets,
        tags=manifest.tags,
        manifest=manifest.model_dump(mode="json"),
        checksum=hashlib.sha256(archive).hexdigest(),
        size_bytes=len(archive),
        storage_key=f"{manifest.name.removeprefix('@')}/{manifest.version}.tar.gz",
        author_id=author.id,
    )
    session.add(version)
    try:
        session.flush()
    except IntegrityError as error:
        if _broken_constraint(error) != "uq_versions_package_id_version":
            raise
        raise PublishError(f"{manifest.name} {manifest.version} already exists") from error

    for dependency in manifest.dependencies:
        needed = _find_package(session, dependency.name)
        if needed is None:
            raise PublishError(f"the dependency {dependency.name} doesn't exist")
        session.add(
            Dependency(version_id=version.id, package_id=needed.id, range=dependency.version)
        )
    _update_latest_version(session, package)
    session.flush()
    return version


def _find_package(session: Session, full_name: str) -> Package | None:
    namespace, name = full_name.removeprefix("@").split("/")
    return session.scalar(
        select(Package).join(Group).where(Group.name == namespace, Package.name == name)
    )


def _insert_package(session: Session, manifest: Manifest) -> Package:
    namespace, name = manifest.name.removeprefix("@").split("/")
    group_id = session.scalar(select(Group.id).where(Group.name == namespace))
    if group_id is None:
        raise PublishError(f"the namespace @{namespace} doesn't exist")
    package = Package(group_id=group_id, name=name, type=manifest.type)
    session.add(package)
    session.flush()
    return package


def _update_latest_version(session: Session, package: Package) -> None:
    rows = session.execute(
        select(Version.version, Version.id).where(Version.package_id == package.id)
    )
    ids = {version: version_id for version, version_id in rows}
    latest = latest_version(ids)
    package.latest_version_id = None if latest is None else ids[latest]


def _store_archive(storage: Storage, key: str, manifest: Manifest, archive: bytes) -> None:
    try:
        storage.put(key, archive)
    except KeyExistsError as error:
        # Left over from an attempt whose commit failed. The same bytes can be used again.
        if storage.get(key) != archive:
            raise PublishError(
                f"{manifest.name} {manifest.version} is already stored with other content; "
                "an admin must remove it first"
            ) from error


def _broken_constraint(error: IntegrityError) -> str | None:
    original = error.orig
    return original.diag.constraint_name if isinstance(original, psycopg.Error) else None
