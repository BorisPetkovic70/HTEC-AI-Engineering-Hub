from collections.abc import Callable, Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine
from sqlalchemy.orm import Session
from testcontainers.community.postgres import PostgresContainer

from htec_ai_registry.db import make_engine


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
