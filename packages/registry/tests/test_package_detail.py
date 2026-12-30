"""Rules for viewing one package (docs/specs/view-package.md)."""

from collections.abc import Callable

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from htec_ai_registry.services.catalogue import Author, PackageDetail, get_package

AddPackage = Callable[..., None]


def test_shows_everything_from_the_latest_version(
    session: Session, add_package: AddPackage
) -> None:
    name = "@embedded/cpp-code-review"
    add_package(name, "1.9.0", description="Old", tags=["old"], targets=["claude"])
    add_package(name, "1.10.0", description="Current", tags=["cpp"], targets=["codex"])
    add_package(name, "2.0.0-beta.1", description="Beta", tags=["beta"], targets=["claude"])

    package = get_package(session, namespace="@embedded", name="cpp-code-review")

    assert package == PackageDetail(
        name="@embedded/cpp-code-review",
        type="skill",
        description="Current",
        tags=["cpp"],
        targets=["codex"],
        latest_version="1.10.0",
        # The whole test is one transaction, in which now() stays the same.
        published_at=session.scalars(select(func.now())).one(),
        author=Author(handle="ana", display_name="Ana"),
    )


def test_same_name_in_two_namespaces_is_not_mixed_up(
    session: Session, add_package: AddPackage
) -> None:
    add_package("@ana/git-helpers", "1.0.0")
    add_package("@marko/git-helpers", "0.2.0")

    ana = get_package(session, namespace="@ana", name="git-helpers")
    marko = get_package(session, namespace="@marko", name="git-helpers")

    assert ana is not None
    assert (ana.name, ana.latest_version) == ("@ana/git-helpers", "1.0.0")
    assert marko is not None
    assert (marko.name, marko.latest_version) == ("@marko/git-helpers", "0.2.0")


def test_package_with_only_prereleases_is_not_found(
    session: Session, add_package: AddPackage
) -> None:
    add_package("@ana/unfinished", "0.1.0-beta.1")

    assert get_package(session, namespace="@ana", name="unfinished") is None


@pytest.mark.parametrize(
    ("namespace", "name"),
    [
        ("@embedded", "missing"),
        ("@missing", "cpp-code-review"),
        ("embedded", "cpp-code-review"),  # no @
        ("@@embedded", "cpp-code-review"),
        ("@embedded", "cpp\0code"),  # PostgreSQL refuses null characters with an error
        ("@embed\0ded", "cpp-code-review"),
    ],
)
def test_unknown_or_invalid_name_is_not_found(
    session: Session, add_package: AddPackage, namespace: str, name: str
) -> None:
    add_package("@embedded/cpp-code-review")

    assert get_package(session, namespace=namespace, name=name) is None
