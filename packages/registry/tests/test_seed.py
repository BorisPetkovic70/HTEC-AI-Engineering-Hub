import shutil
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from htec_ai_registry.db import Base
from htec_ai_registry.models import Membership, Package, Version
from htec_ai_registry.seed import SeedError, seed
from htec_ai_registry.storage import LocalStorage

SEED_FOLDER = Path(__file__).parents[1] / "seed"
REVIEW_KEY = "embedded/cpp-code-review/1.10.0.tar.gz"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    return tmp_path / "storage"


@pytest.fixture
def storage(root: Path) -> LocalStorage:
    return LocalStorage(root)


def row_counts(session: Session) -> dict[str, int | None]:
    return {
        table.name: session.scalar(select(func.count()).select_from(table))
        for table in Base.metadata.sorted_tables
    }


def stored_files(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }


def test_loads_every_seed_folder(session: Session, storage: LocalStorage) -> None:
    seed(session, storage, SEED_FOLDER)

    # Fails if a package is missing from PACKAGES, or its folder and manifest don't match.
    folders = {
        path.parent.relative_to(SEED_FOLDER).as_posix()
        for path in SEED_FOLDER.rglob("manifest.yaml")
    }
    keys = session.scalars(select(Version.storage_key))
    assert {key.removesuffix(".tar.gz") for key in keys} == folders


def test_seeding_twice_adds_nothing(session: Session, storage: LocalStorage, root: Path) -> None:
    seed(session, storage, SEED_FOLDER)
    rows, files = row_counts(session), stored_files(root)

    added = seed(session, storage, SEED_FOLDER)

    assert added == []
    assert row_counts(session) == rows
    assert stored_files(root) == files


def test_latest_code_review_is_not_the_beta(session: Session, storage: LocalStorage) -> None:
    seed(session, storage, SEED_FOLDER)

    latest = session.scalar(
        select(Version.version)
        .join(Package, Package.latest_version_id == Version.id)
        .where(Package.name == "cpp-code-review")
    )
    assert latest == "1.10.0"


def test_authors_belong_to_the_group_of_their_package(
    session: Session, storage: LocalStorage
) -> None:
    seed(session, storage, SEED_FOLDER)

    # Publishing will require this, so seed data must not break the rule.
    publishers = session.execute(
        select(Version.author_id, Package.group_id).join(Package, Version.package_id == Package.id)
    )
    members = session.execute(select(Membership.user_id, Membership.group_id))
    assert {tuple(row) for row in publishers} <= {tuple(row) for row in members}


def test_refuses_changed_content(
    session: Session, storage: LocalStorage, root: Path, tmp_path: Path
) -> None:
    folder = tmp_path / "seed"
    shutil.copytree(SEED_FOLDER, folder)
    seed(session, storage, folder)
    rows, files = row_counts(session), stored_files(root)
    (folder / "embedded/cpp-code-review/1.10.0/README.md").write_text("# Changed")

    with pytest.raises(SeedError, match=r"cpp-code-review 1\.10\.0 has changed"):
        seed(session, storage, folder)

    assert row_counts(session) == rows
    assert stored_files(root) == files


def test_reports_missing_archive(session: Session, storage: LocalStorage, root: Path) -> None:
    seed(session, storage, SEED_FOLDER)
    (root / REVIEW_KEY).unlink()

    with pytest.raises(SeedError, match=r"cpp-code-review 1\.10\.0 is missing"):
        seed(session, storage, SEED_FOLDER)
