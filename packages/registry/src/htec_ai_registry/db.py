"""Database connection and the base class of all tables."""

from datetime import datetime

from sqlalchemy import DateTime, Engine, MetaData, Text, create_engine
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class of all tables."""

    # Every constraint gets a predictable name, so migrations can change it and tests can check it.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {  # noqa: RUF012 (SQLAlchemy reads this as a plain class attribute)
        str: Text,
        datetime: DateTime(timezone=True),
    }


def make_engine(database_url: str) -> Engine:
    """Create the engine, which opens connections when they are needed."""
    # pre_ping replaces connections that died, for example after a database restart.
    # The timeouts are in seconds: one for a free place in the pool, one for connecting. With the
    # defaults, visitors would wait up to minutes for a database that doesn't answer.
    return create_engine(
        database_url, pool_pre_ping=True, pool_timeout=5, connect_args={"connect_timeout": 5}
    )
