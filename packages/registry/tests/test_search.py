"""Search rules of the catalogue (docs/specs/browse-packages.md)."""

from collections.abc import Callable

import pytest
from sqlalchemy.orm import Session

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
def test_total_counts_only_matches(session: Session) -> None:
    result = list_packages(session, q="cpp", per_page=1)

    assert [item.name for item in result.items] == ["@embedded/cpp-code-review"]
    assert result.total == 2
