"""Alembic runs this file for every migration command."""

import logging

from alembic import context

from htec_ai_registry.config import Settings
from htec_ai_registry.db import make_engine
from htec_ai_registry.models import Package


def run_migrations() -> None:
    """Connect to the database and run the migrations in one transaction."""
    # Tests pass their own database; the command line uses the settings.
    url = context.config.attributes.get("database_url")
    if url is None:
        url = str(Settings().database_url)
        logging.basicConfig(level=logging.INFO, format="%(message)s")  # show which migrations run
    engine = make_engine(url)
    with engine.connect() as connection:
        # Importing a model loads all tables into the metadata they share.
        context.configure(connection=connection, target_metadata=Package.metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


run_migrations()
