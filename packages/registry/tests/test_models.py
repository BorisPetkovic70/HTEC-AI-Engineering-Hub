"""Rules that PostgreSQL enforces."""

from typing import get_args

import psycopg
import pytest
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from htec_ai_manifest import PackageType
from htec_ai_registry.models import Dependency, Group, Membership, Package, User, Version


@pytest.fixture
def user(session: Session) -> User:
    user = User(handle="ana", display_name="Ana", email="ana@example.com")
    session.add(user)
    session.flush()
    return user


@pytest.fixture
def group(session: Session) -> Group:
    group = Group(name="embedded", kind="team")
    session.add(group)
    session.flush()
    return group


@pytest.fixture
def package(session: Session, group: Group) -> Package:
    package = Package(group_id=group.id, name="cpp-code-review", type="skill")
    session.add(package)
    session.flush()
    return package


def new_version(package: Package, author: User, version: str) -> Version:
    return Version(
        package_id=package.id,
        author_id=author.id,
        version=version,
        schema_version=1,
        description="C++ code review workflow",
        targets=["claude"],
        tags=["cpp"],
        manifest={},
        checksum="0" * 64,
        size_bytes=1,
        storage_key=f"embedded/cpp-code-review/{version}.tar.gz",
    )


def broken_constraint(error: pytest.ExceptionInfo[IntegrityError]) -> str | None:
    """The name of the constraint that refused the row."""
    original = error.value.orig
    assert isinstance(original, psycopg.Error)
    return original.diag.constraint_name


def test_refuses_duplicate_handle(session: Session, user: User) -> None:
    session.add(User(handle=user.handle, display_name="Other", email="other@example.com"))

    with pytest.raises(IntegrityError) as error:
        session.flush()

    assert broken_constraint(error) == "uq_users_handle"


def test_refuses_duplicate_namespace(session: Session, group: Group) -> None:
    session.add(Group(name=group.name, kind="project"))

    with pytest.raises(IntegrityError) as error:
        session.flush()

    assert broken_constraint(error) == "uq_groups_name"


def test_refuses_duplicate_membership(session: Session, user: User, group: Group) -> None:
    # A plain INSERT: with two objects, SQLAlchemy could notice the duplicate first.
    add_member = insert(Membership).values(user_id=user.id, group_id=group.id)
    session.execute(add_member)

    with pytest.raises(IntegrityError) as error:
        session.execute(add_member)

    assert broken_constraint(error) == "pk_memberships"


def test_accepts_user_in_two_groups(session: Session, user: User, group: Group) -> None:
    other_group = Group(name="platform", kind="team")
    session.add(other_group)
    session.flush()

    session.add(Membership(user_id=user.id, group_id=group.id))
    session.add(Membership(user_id=user.id, group_id=other_group.id))
    session.flush()

    groups = session.scalars(select(Membership.group_id).where(Membership.user_id == user.id))
    assert set(groups) == {group.id, other_group.id}


def test_refuses_duplicate_package_in_group(session: Session, package: Package) -> None:
    session.add(Package(group_id=package.group_id, name=package.name, type="agent"))

    with pytest.raises(IntegrityError) as error:
        session.flush()

    assert broken_constraint(error) == "uq_packages_group_id_name"


def test_accepts_same_package_name_in_two_groups(session: Session, package: Package) -> None:
    other_group = Group(name="platform", kind="team")
    session.add(other_group)
    session.flush()

    session.add(Package(group_id=other_group.id, name=package.name, type="skill"))
    session.flush()

    owners = session.scalars(select(Package.group_id).where(Package.name == package.name))
    assert set(owners) == {package.group_id, other_group.id}


def test_refuses_duplicate_version_of_package(
    session: Session, package: Package, user: User
) -> None:
    session.add(new_version(package, user, "1.0.0"))
    session.flush()
    session.add(new_version(package, user, "1.0.0"))

    with pytest.raises(IntegrityError) as error:
        session.flush()

    assert broken_constraint(error) == "uq_versions_package_id_version"


def test_refuses_dependency_on_missing_package(
    session: Session, package: Package, user: User
) -> None:
    version = new_version(package, user, "1.0.0")
    session.add(version)
    session.flush()
    session.add(Dependency(version_id=version.id, package_id=package.id + 1000, range=">=1.0.0"))

    with pytest.raises(IntegrityError) as error:
        session.flush()

    assert broken_constraint(error) == "fk_dependencies_package_id_packages"


def test_refuses_duplicate_dependency_of_version(
    session: Session, package: Package, user: User
) -> None:
    needed = Package(group_id=package.group_id, name="cpp-coding-guidelines", type="skill")
    version = new_version(package, user, "1.0.0")
    session.add_all([needed, version])
    session.flush()
    session.add(Dependency(version_id=version.id, package_id=needed.id, range=">=1.0.0"))
    session.flush()
    session.add(Dependency(version_id=version.id, package_id=needed.id, range="<2.0.0"))

    with pytest.raises(IntegrityError) as error:
        session.flush()

    assert broken_constraint(error) == "uq_dependencies_version_id_package_id"


def test_refuses_unknown_group_kind(session: Session) -> None:
    session.add(Group(name="embedded", kind="banana"))

    with pytest.raises(IntegrityError) as error:
        session.flush()

    assert broken_constraint(error) == "ck_groups_kind"


@pytest.mark.parametrize("kind", ["team", "project", "personal"])
def test_accepts_every_group_kind(session: Session, kind: str) -> None:
    session.add(Group(name="embedded", kind=kind))
    session.flush()


def test_refuses_unknown_package_type(session: Session, group: Group) -> None:
    session.add(Package(group_id=group.id, name="cpp-code-review", type="banana"))

    with pytest.raises(IntegrityError) as error:
        session.flush()

    assert broken_constraint(error) == "ck_packages_type"


@pytest.mark.parametrize("package_type", get_args(PackageType))
def test_accepts_every_manifest_type(session: Session, group: Group, package_type: str) -> None:
    # Fails if a type is added to the manifest without a migration for this table.
    session.add(Package(group_id=group.id, name="cpp-code-review", type=package_type))
    session.flush()
