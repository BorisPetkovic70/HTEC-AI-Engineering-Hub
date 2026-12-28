import hashlib
import io
import tarfile
from collections.abc import Callable
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from htec_ai_manifest import Manifest
from htec_ai_registry.models import Dependency, Group, Package, User, Version
from htec_ai_registry.services.publishing import (
    PublishError,
    add_version,
    build_archive,
    latest_version,
)
from htec_ai_registry.storage import LocalStorage, StorageError

NAME = "@embedded/cpp-code-review"
KEY = "embedded/cpp-code-review/1.0.0.tar.gz"


# Which version is the latest


@pytest.mark.parametrize(
    ("versions", "expected"),
    [
        (["1.9.0", "1.10.0"], "1.10.0"),  # as text, 1.9.0 would be higher
        (["1.10.0", "1.9.0"], "1.10.0"),  # the order doesn't matter
        (["1.10.0", "2.0.0-beta.1"], "1.10.0"),
        (["0.1.0-beta.1"], None),
        ([], None),
    ],
)
def test_latest_version_is_highest_stable(versions: list[str], expected: str | None) -> None:
    assert latest_version(versions) == expected


# Building an archive

MANIFEST_YAML = """\
schema_version: 1
name: "@embedded/cpp-code-review"
version: 1.0.0
type: skill
description: C++ code review workflow
targets: [claude]
files: [README.md, references/memory.md]
"""


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    folder = tmp_path / "package"
    (folder / "references").mkdir(parents=True)
    (folder / "manifest.yaml").write_text(MANIFEST_YAML)
    (folder / "README.md").write_text("# Review")
    (folder / "references" / "memory.md").write_text("Check ownership.")
    return folder


def test_archive_holds_manifest_and_listed_files(folder: Path) -> None:
    manifest, archive = build_archive(folder)

    assert manifest.name == NAME
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r:gz") as tar:
        assert sorted(tar.getnames()) == ["README.md", "manifest.yaml", "references/memory.md"]
        readme = tar.extractfile("README.md")
        assert readme is not None
        assert readme.read() == b"# Review"


def test_same_files_give_same_archive(folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("time.time", lambda: 1_000_000_000.0)
    _, first = build_archive(folder)
    monkeypatch.setattr("time.time", lambda: 2_000_000_000.0)
    (folder / "README.md").write_text("# Review")  # same content, new file time
    _, second = build_archive(folder)

    assert first == second


def test_archive_uses_fixed_compression_level(folder: Path) -> None:
    # Python's default level differs between versions, which would change the checksum.
    _, archive = build_archive(folder)

    assert archive[8] == 2  # in the gzip header, 2 means level 9


def test_archive_refuses_missing_manifest(folder: Path) -> None:
    (folder / "manifest.yaml").unlink()

    with pytest.raises(PublishError, match=r"manifest\.yaml"):
        build_archive(folder)


def test_archive_refuses_manifest_that_is_not_utf8(folder: Path) -> None:
    (folder / "manifest.yaml").write_bytes(b"\xff\xfe")

    with pytest.raises(PublishError, match=r"manifest\.yaml"):
        build_archive(folder)


def test_archive_refuses_missing_file(folder: Path) -> None:
    (folder / "references" / "memory.md").unlink()

    with pytest.raises(PublishError, match=r"references/memory\.md"):
        build_archive(folder)


def test_archive_refuses_unlisted_file(folder: Path) -> None:
    (folder / "notes.txt").write_text("private")

    with pytest.raises(PublishError, match=r"notes\.txt"):
        build_archive(folder)


# Adding a version


@pytest.fixture
def author(session: Session) -> User:
    """The author, with the namespace `@embedded`. Committed, so a rollback keeps them."""
    author = User(handle="ana", display_name="Ana", email="ana@example.com")
    session.add_all([author, Group(name="embedded", kind="team")])
    session.commit()
    return author


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "storage"


@pytest.fixture
def storage(root: Path) -> LocalStorage:
    return LocalStorage(root)


@pytest.fixture
def add(session: Session, storage: LocalStorage, author: User) -> Callable[..., Version]:
    """Add a valid version, with the given manifest fields changed."""

    def add(
        archive: bytes = b"archive", storage: LocalStorage = storage, **fields: object
    ) -> Version:
        manifest = Manifest.model_validate(
            {
                "schema_version": 1,
                "name": NAME,
                "version": "1.0.0",
                "type": "skill",
                "description": "C++ code review workflow",
                "targets": ["claude"],
                "files": ["README.md"],
            }
            | fields
        )
        return add_version(session, storage, manifest=manifest, archive=archive, author=author)

    return add


def count(session: Session, table: type[Package] | type[Version]) -> int:
    return session.scalar(select(func.count()).select_from(table)) or 0


def stored_files(root: Path) -> list[Path]:
    return [path for path in root.rglob("*") if path.is_file()]


def test_checksum_matches_stored_file(add: Callable[..., Version], root: Path) -> None:
    version = add(archive=b"archive")

    stored = (root / KEY).read_bytes()
    assert version.storage_key == KEY
    assert version.checksum == hashlib.sha256(stored).hexdigest()
    assert version.size_bytes == 7


def test_older_version_added_last_is_not_latest(
    session: Session, add: Callable[..., Version]
) -> None:
    newest = add(version="1.10.0")
    add(version="1.9.0")
    add(version="2.0.0-beta.1")

    assert session.scalars(select(Package.latest_version_id)).one() == newest.id


def test_saves_dependency_with_range(session: Session, add: Callable[..., Version]) -> None:
    needed = add(name="@embedded/cpp-coding-guidelines")

    version = add(dependencies=[{"name": "@embedded/cpp-coding-guidelines", "version": ">=1.0.0"}])

    dependency = session.scalars(select(Dependency)).one()
    assert dependency.version_id == version.id
    assert dependency.package_id == needed.package_id
    assert dependency.range == ">=1.0.0"


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"name": "@missing/cpp-code-review"}, "@missing"),
        ({"dependencies": [{"name": "@embedded/nope", "version": ">=1.0.0"}]}, "@embedded/nope"),
    ],
)
def test_refuses_unknown_namespace_or_dependency(
    session: Session,
    add: Callable[..., Version],
    root: Path,
    fields: dict[str, object],
    message: str,
) -> None:
    with pytest.raises(PublishError, match=message):
        add(**fields)

    assert count(session, Package) == 0
    assert stored_files(root) == []


def test_refuses_changed_type(session: Session, add: Callable[..., Version], root: Path) -> None:
    add(type="skill")

    with pytest.raises(PublishError, match="skill"):
        add(version="1.1.0", type="agent")

    assert count(session, Version) == 1
    assert stored_files(root) == [root / KEY]


def test_refuses_existing_version(
    session: Session, add: Callable[..., Version], root: Path
) -> None:
    add(archive=b"archive")

    # The same bytes: storage would accept them, so only the check for an existing row can refuse.
    with pytest.raises(PublishError, match="already exists"):
        add(archive=b"archive")

    assert count(session, Version) == 1
    assert (root / KEY).read_bytes() == b"archive"


class FailingStorage(LocalStorage):
    def put(self, key: str, data: bytes) -> None:
        raise StorageError("disk full")


def test_failed_storage_leaves_no_row(
    session: Session, add: Callable[..., Version], root: Path
) -> None:
    with pytest.raises(StorageError, match="disk full"):
        add(storage=FailingStorage(root))

    assert count(session, Package) == 0


@pytest.fixture
def leftover_file(
    session: Session, add: Callable[..., Version], monkeypatch: pytest.MonkeyPatch
) -> None:
    """The archive `b"archive"` was stored, but the database commit after it failed."""

    def fail() -> None:
        raise ConnectionError("database gone")

    with monkeypatch.context() as patch:
        patch.setattr(session, "commit", fail)
        with pytest.raises(ConnectionError):
            add(archive=b"archive")


@pytest.mark.usefixtures("leftover_file")
def test_failed_commit_leaves_only_the_file(session: Session, root: Path) -> None:
    assert count(session, Package) == 0
    assert stored_files(root) == [root / KEY]


@pytest.mark.usefixtures("leftover_file")
def test_retry_with_same_bytes_works(session: Session, add: Callable[..., Version]) -> None:
    add(archive=b"archive")

    assert count(session, Version) == 1


@pytest.mark.usefixtures("leftover_file")
def test_retry_with_other_bytes_is_refused(
    session: Session, add: Callable[..., Version], root: Path
) -> None:
    with pytest.raises(PublishError, match=r"1\.0\.0"):
        add(archive=b"other")

    assert count(session, Package) == 0
    assert (root / KEY).read_bytes() == b"archive"
