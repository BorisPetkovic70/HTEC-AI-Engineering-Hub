"""Database tables (docs/design/domain-model.md)."""

from datetime import datetime
from typing import Any, Literal, get_args

from sqlalchemy import CheckConstraint, ForeignKey, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from htec_ai_manifest import PackageType
from htec_ai_registry.db import Base

GroupKind = Literal["team", "project", "personal"]


def _one_of(column: str, values: tuple[str, ...]) -> CheckConstraint:
    """Refuse any other value. Changing the values needs a hand-written migration."""
    allowed = ", ".join(f"'{value}'" for value in values)
    return CheckConstraint(f"{column} IN ({allowed})", name=column)


class User(Base):
    """A person who can log in."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    handle: Mapped[str] = mapped_column(unique=True)
    display_name: Mapped[str]
    email: Mapped[str]
    is_admin: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Group(Base):
    """The owner of packages. Its name is the namespace, e.g. `embedded` in `@embedded/...`."""

    __tablename__ = "groups"
    __table_args__ = (_one_of("kind", get_args(GroupKind)),)

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    kind: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Membership(Base):
    """A user who belongs to a group."""

    __tablename__ = "memberships"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"), primary_key=True)


class Package(Base):
    """A package, without the content that can differ between its versions."""

    __tablename__ = "packages"
    __table_args__ = (
        UniqueConstraint("group_id", "name"),
        _one_of("type", get_args(PackageType)),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id"))
    name: Mapped[str]
    type: Mapped[str]
    # packages and versions point at each other, so this key is added after both tables exist.
    latest_version_id: Mapped[int | None] = mapped_column(ForeignKey("versions.id", use_alter=True))
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Version(Base):
    """A published version. Its content never changes after insert."""

    __tablename__ = "versions"
    __table_args__ = (UniqueConstraint("package_id", "version"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    package_id: Mapped[int] = mapped_column(ForeignKey("packages.id"))
    version: Mapped[str]
    schema_version: Mapped[int]
    description: Mapped[str]
    targets: Mapped[list[str]] = mapped_column(ARRAY(Text))
    tags: Mapped[list[str]] = mapped_column(ARRAY(Text))
    manifest: Mapped[dict[str, Any]] = mapped_column(JSONB)
    checksum: Mapped[str]
    size_bytes: Mapped[int]
    storage_key: Mapped[str]
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    published_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Dependency(Base):
    """A package that a version needs."""

    __tablename__ = "dependencies"
    # version_id comes first, so its index also finds all dependencies of a version.
    __table_args__ = (UniqueConstraint("version_id", "package_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    version_id: Mapped[int] = mapped_column(ForeignKey("versions.id"))
    package_id: Mapped[int] = mapped_column(ForeignKey("packages.id"))
    range: Mapped[str]
