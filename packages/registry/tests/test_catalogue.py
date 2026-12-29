"""Rules of the catalogue list (docs/specs/browse-packages.md)."""

from collections.abc import Callable

import pytest
from sqlalchemy.orm import Session

from htec_ai_registry.services.catalogue import PackageSummary, list_packages

AddPackage = Callable[..., None]


def test_shows_content_of_latest_version(session: Session, add_package: AddPackage) -> None:
    name = "@embedded/cpp-code-review"
    add_package(name, "1.9.0", description="Old", tags=["old"], targets=["claude"])
    add_package(name, "1.10.0", description="Current", tags=["cpp"], targets=["codex"])
    add_package(name, "2.0.0-beta.1", description="Beta", tags=["beta"], targets=["claude"])

    result = list_packages(session)

    assert result.items == [
        PackageSummary(
            name="@embedded/cpp-code-review",
            type="skill",
            description="Current",
            tags=["cpp"],
            targets=["codex"],
            latest_version="1.10.0",
        )
    ]
    assert result.total == 1


def test_leaves_out_package_with_only_prereleases(
    session: Session, add_package: AddPackage
) -> None:
    add_package("@ana/unfinished", "0.1.0-beta.1")
    add_package("@ana/git-helpers")

    result = list_packages(session)

    assert [item.name for item in result.items] == ["@ana/git-helpers"]
    assert result.total == 1


def test_orders_by_name_then_namespace(session: Session, add_package: AddPackage) -> None:
    add_package("@marko/git-helpers")
    add_package("@ana/release-notes")
    add_package("@web/accessibility-checker")
    add_package("@ana/git-helpers")

    result = list_packages(session)

    assert [item.name for item in result.items] == [
        "@web/accessibility-checker",
        "@ana/git-helpers",
        "@marko/git-helpers",
        "@ana/release-notes",
    ]


@pytest.mark.parametrize(
    ("page", "expected"),
    [
        (1, ["@ana/a", "@ana/b"]),
        (2, ["@ana/c", "@ana/d"]),
        (3, ["@ana/e"]),
        (4, []),  # past the end
    ],
)
def test_returns_one_page_with_total_of_all(
    session: Session, add_package: AddPackage, page: int, expected: list[str]
) -> None:
    for letter in "ecadb":
        add_package(f"@ana/{letter}")

    result = list_packages(session, page=page, per_page=2)

    assert [item.name for item in result.items] == expected
    assert result.total == 5


def test_empty_registry_has_no_packages(session: Session) -> None:
    result = list_packages(session)

    assert result.items == []
    assert result.total == 0
