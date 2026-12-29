"""Rules of the catalogue list (docs/specs/browse-packages.md)."""

from collections.abc import Callable
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from htec_ai_manifest import Manifest
from htec_ai_registry.models import Group, User
from htec_ai_registry.services.catalogue import PackageSummary, list_packages
from htec_ai_registry.services.publishing import add_version
from htec_ai_registry.storage import LocalStorage

AddPackage = Callable[..., None]


@pytest.fixture
def add_package(session: Session, tmp_path: Path) -> AddPackage:
    """Add a version through the real service, which also sets the latest version."""
    storage = LocalStorage(tmp_path / "storage")
    author = User(handle="ana", display_name="Ana", email="ana@example.com")
    session.add(author)
    session.flush()

    def add(name: str, version: str = "1.0.0", **fields: object) -> None:
        namespace = name.removeprefix("@").split("/")[0]
        if session.scalar(select(Group).where(Group.name == namespace)) is None:
            session.add(Group(name=namespace, kind="team"))
            session.flush()
        manifest = Manifest.model_validate(
            {
                "schema_version": 1,
                "name": name,
                "version": version,
                "type": "skill",
                "description": "Synthetic package",
                "targets": ["claude"],
                "files": ["README.md"],
            }
            | fields
        )
        add_version(session, storage, manifest=manifest, archive=b"archive", author=author)

    return add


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
