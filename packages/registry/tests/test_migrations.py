from collections.abc import Callable, Iterator

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, inspect, make_url, text

from htec_ai_registry.db import make_engine

TABLES = {"users", "groups", "memberships", "packages", "versions", "dependencies"}


@pytest.fixture
def empty_database_url(engine: Engine, database_url: str) -> Iterator[str]:
    """A separate database, so removing its tables doesn't affect other tests."""
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        connection.execute(text("CREATE DATABASE migration_test"))
        yield make_url(database_url).set(database="migration_test").render_as_string(False)
        # FORCE: a test that failed halfway may have left a connection open.
        connection.execute(text("DROP DATABASE migration_test WITH (FORCE)"))


def test_migrations_run_up_and_down(
    empty_database_url: str, alembic_config: Callable[[str], Config]
) -> None:
    config = alembic_config(empty_database_url)
    engine = make_engine(empty_database_url)

    command.upgrade(config, "head")
    tables_after_upgrade = set(inspect(engine).get_table_names())
    command.downgrade(config, "base")
    tables_after_downgrade = set(inspect(engine).get_table_names())
    command.upgrade(config, "head")
    tables_after_second_upgrade = set(inspect(engine).get_table_names())
    engine.dispose()

    assert tables_after_upgrade == TABLES | {"alembic_version"}
    assert tables_after_downgrade == {"alembic_version"}
    assert tables_after_second_upgrade == tables_after_upgrade


def test_migrations_match_models(
    engine: Engine, database_url: str, alembic_config: Callable[[str], Config]
) -> None:
    # Raises if there is a difference. It can't see primary keys or CHECK rules: see test_models.
    command.check(alembic_config(database_url))
