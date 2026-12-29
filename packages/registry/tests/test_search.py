"""Search and filter rules of the catalogue (docs/specs/browse-packages.md)."""

from collections.abc import Callable

import pytest
from sqlalchemy.orm import Session

from htec_ai_manifest import PackageType
from htec_ai_registry.services.catalogue import list_packages

AddPackage = Callable[..., None]


@pytest.mark.usefixtures("seed_packages")
@pytest.mark.parametrize(
    ("q", "expected"),
    [
        ("cpp", ["@embedded/cpp-code-review", "@embedded/cpp-coding-guidelines"]),
        ("CPP", ["@embedded/cpp-code-review", "@embedded/cpp-coding-guidelines"]),
        ("embedded", ["@embedded/cpp-code-review", "@embedded/cpp-coding-guidelines"]),
        ("@web/pr", ["@web/pr-description"]),  # namespace and name together
        ("everyday", ["@ana/git-helpers"]),  # only in the description
        ("learning", ["@ana/explain-code"]),  # only in a tag
        ("asks", ["@ana/explain-code"]),  # "Asks" in the description
        ("cpp review", ["@embedded/cpp-code-review"]),
        ("review cpp", ["@embedded/cpp-code-review"]),
        ("severity", []),  # only in the description of the beta
        ("%", []),
        ("_", []),
    ],
)
def test_search_finds_packages_with_every_word(
    session: Session, q: str, expected: list[str]
) -> None:
    result = list_packages(session, q=q)

    assert [item.name for item in result.items] == expected


@pytest.mark.parametrize(
    ("q", "similar"),
    [("100%", "Checks 100 files"), ("snake_case", "Checks snake-case names")],
)
def test_search_treats_wildcards_as_plain_text(
    session: Session, add_package: AddPackage, q: str, similar: str
) -> None:
    add_package("@ana/exact", description=f"Checks {q} names")
    add_package("@ana/similar", description=similar)

    result = list_packages(session, q=q)

    assert [item.name for item in result.items] == ["@ana/exact"]


@pytest.mark.usefixtures("seed_packages")
def test_search_with_only_spaces_lists_every_package(session: Session) -> None:
    result = list_packages(session, q="  ")

    assert result.total == 10


@pytest.mark.usefixtures("seed_packages")
def test_total_counts_only_matches(session: Session) -> None:
    result = list_packages(session, q="cpp", per_page=1)

    assert [item.name for item in result.items] == ["@embedded/cpp-code-review"]
    assert result.total == 2


@pytest.mark.usefixtures("seed_packages")
def test_type_shows_only_packages_of_that_type(session: Session) -> None:
    result = list_packages(session, type="agent")

    assert [item.name for item in result.items] == [
        "@web/accessibility-checker",
        "@platform/security-reviewer",
    ]


@pytest.mark.usefixtures("seed_packages")
@pytest.mark.parametrize(
    ("tag", "expected"),
    [
        ("code-review", ["@embedded/cpp-code-review", "@platform/security-reviewer"]),
        ("code", []),
    ],
)
def test_tag_matches_only_as_a_whole(session: Session, tag: str, expected: list[str]) -> None:
    result = list_packages(session, tag=tag)

    assert [item.name for item in result.items] == expected


@pytest.mark.usefixtures("seed_packages")
@pytest.mark.parametrize(
    ("q", "type", "tag", "expected"),
    [
        # Leaving out either filter would give more packages.
        (None, "skill", "git", ["@ana/git-helpers", "@marko/git-helpers"]),
        ("code", "agent", None, ["@platform/security-reviewer"]),
        ("web", None, "git", ["@web/pr-description"]),
    ],
)
def test_filters_combine(
    session: Session,
    q: str | None,
    type: PackageType | None,
    tag: str | None,
    expected: list[str],
) -> None:
    result = list_packages(session, q=q, type=type, tag=tag)

    assert [item.name for item in result.items] == expected
