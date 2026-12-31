"""Rules for viewing one package (docs/specs/view-package.md)."""

from collections.abc import Callable

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from htec_ai_registry.services.catalogue import (
    Author,
    PackageDependency,
    PackageDetail,
    get_package,
)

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
        dependencies=[],
        storage_key="embedded/cpp-code-review/1.10.0.tar.gz",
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


def test_shows_dependencies_of_the_latest_version_in_order(
    session: Session, add_package: AddPackage
) -> None:
    for needed in ("@marko/git-helpers", "@ana/git-helpers", "@ana/explain-code", "@ana/old"):
        add_package(needed)
    add_package("@web/app", "1.0.0", dependencies=[{"name": "@ana/old", "version": ">=1.0.0"}])
    add_package(
        "@web/app",
        "1.1.0",
        dependencies=[
            {"name": "@marko/git-helpers", "version": ">=1.0.0, <2.0.0"},
            {"name": "@ana/git-helpers", "version": "==1.0.0"},
            {"name": "@ana/explain-code", "version": ">=1.0.0"},
        ],
    )

    package = get_package(session, namespace="@web", name="app")

    assert package is not None
    # By name, then by namespace, as in the catalogue.
    assert package.dependencies == [
        PackageDependency(name="@ana/explain-code", range=">=1.0.0", has_page=True),
        PackageDependency(name="@ana/git-helpers", range="==1.0.0", has_page=True),
        PackageDependency(name="@marko/git-helpers", range=">=1.0.0, <2.0.0", has_page=True),
    ]


def test_dependency_with_only_prereleases_has_no_page(
    session: Session, add_package: AddPackage
) -> None:
    add_package("@ana/unfinished", "0.1.0-beta.1")
    add_package("@web/app", dependencies=[{"name": "@ana/unfinished", "version": ">=0.1.0-beta.1"}])

    package = get_package(session, namespace="@web", name="app")

    assert package is not None
    assert package.dependencies == [
        PackageDependency(name="@ana/unfinished", range=">=0.1.0-beta.1", has_page=False)
    ]
