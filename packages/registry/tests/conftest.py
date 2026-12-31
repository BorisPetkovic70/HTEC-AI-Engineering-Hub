import io
import tarfile
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session
from testcontainers.community.postgres import PostgresContainer

from htec_ai_manifest import Manifest
from htec_ai_registry.app import create_app
from htec_ai_registry.db import make_engine
from htec_ai_registry.dependencies import get_session, get_storage
from htec_ai_registry.models import Group, User
from htec_ai_registry.seed import seed
from htec_ai_registry.services.publishing import add_version
from htec_ai_registry.storage import LocalStorage

SEED_FOLDER = Path(__file__).parents[1] / "seed"
AddPackage = Callable[..., None]
MakeArchive = Callable[[dict[str, bytes]], bytes]


@pytest.fixture(scope="session")
def database_url() -> Iterator[str]:
    """One PostgreSQL container for the whole test run."""
    with PostgresContainer("postgres:19.0", driver="psycopg") as postgres:
        yield postgres.get_connection_url()


@pytest.fixture(scope="session")
def alembic_config() -> Callable[[str], Config]:
    """Build the Alembic configuration for a given database."""

    def make(url: str) -> Config:
        config = Config()
        config.set_main_option("script_location", "htec_ai_registry:migrations")
        config.attributes["database_url"] = url
        return config

    return make


@pytest.fixture(scope="session")
def engine(database_url: str, alembic_config: Callable[[str], Config]) -> Iterator[Engine]:
    """A database whose tables were created by the migrations."""
    command.upgrade(alembic_config(database_url), "head")
    engine = make_engine(database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    """A session whose changes, even committed ones, are undone after the test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def storage(tmp_path: Path) -> LocalStorage:
    """An empty storage."""
    return LocalStorage(tmp_path / "storage")


@pytest.fixture
def client(session: Session, storage: LocalStorage) -> TestClient:
    """The app, using the test's own session and storage."""
    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_storage] = lambda: storage
    return TestClient(app)


@pytest.fixture
def seed_packages(session: Session, storage: LocalStorage) -> None:
    """The packages of `make seed`."""
    seed(session, storage, SEED_FOLDER)


@pytest.fixture
def add_package(session: Session, storage: LocalStorage) -> AddPackage:
    """Add a version through the real service, which also sets the latest version."""
    author = User(handle="ana", display_name="Ana", email="ana@example.com")
    session.add(author)
    session.flush()

    def add(
        name: str, version: str = "1.0.0", *, archive: bytes = b"archive", **fields: object
    ) -> None:
        namespace = name.removeprefix("@").split("/")[0]
        if session.scalar(select(Group).where(Group.name == namespace)) is None:
            session.add(Group(name=namespace, kind="team"))
            session.flush()
        manifest = Manifest.model_validate(
            {
                "schema_version": 1,
                "name": name,
                "version": version,
                "type": "skill",
                "description": "Synthetic package",
                "targets": ["claude"],
                "files": ["README.md"],
            }
            | fields
        )
        add_version(session, storage, manifest=manifest, archive=archive, author=author)

    return add


@pytest.fixture
def make_archive() -> MakeArchive:
    """Pack files as `.tar.gz`, without the checks of the real service."""

    def make(files: dict[str, bytes]) -> bytes:
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode="w:gz") as tar:
            for name, data in files.items():
                info = tarfile.TarInfo(name)
                info.size = len(data)
                tar.addfile(info, io.BytesIO(data))
        return buffer.getvalue()

    return make
