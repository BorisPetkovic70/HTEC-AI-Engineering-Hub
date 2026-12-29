"""The package list in the API (docs/specs/browse-packages.md)."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from htec_ai_registry.app import create_app
from htec_ai_registry.dependencies import get_session
from htec_ai_registry.seed import seed
from htec_ai_registry.storage import LocalStorage

SEED_FOLDER = Path(__file__).parents[1] / "seed"
URL = "/api/v1/packages"


@pytest.fixture
def client(session: Session, tmp_path: Path) -> Iterator[TestClient]:
    """The app with the seed packages, using the test's own session."""
    seed(session, LocalStorage(tmp_path), SEED_FOLDER)
    app = create_app()
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)


def test_lists_seed_packages_without_login(client: TestClient) -> None:
    response = client.get(URL)

    assert response.status_code == 200
    body = response.json()
    assert [item["name"] for item in body["items"]] == [
        "@embedded/cpp-code-review",
        "@embedded/cpp-coding-guidelines",
        "@ana/git-helpers",
    ]
    assert (body["total"], body["page"], body["per_page"]) == (3, 1, 20)


def test_response_has_the_fields_that_clis_read(client: TestClient) -> None:
    body = client.get(URL, params={"per_page": 1}).json()

    # A renamed or removed field breaks installed CLIs and needs /api/v2 (ADR-0006).
    assert body == {
        "items": [
            {
                "name": "@embedded/cpp-code-review",
                "type": "skill",
                "description": "C++ code review workflow",
                "tags": ["cpp", "code-review"],
                "targets": ["claude", "codex"],
                "latest_version": "1.10.0",
            }
        ],
        "total": 3,
        "page": 1,
        "per_page": 1,
    }


def test_returns_the_requested_page(client: TestClient) -> None:
    body = client.get(URL, params={"page": 2, "per_page": 2}).json()

    assert [item["name"] for item in body["items"]] == ["@ana/git-helpers"]
    assert (body["total"], body["page"], body["per_page"]) == (3, 2, 2)


@pytest.mark.parametrize(
    ("name", "value"),
    [("page", "0"), ("page", "10001"), ("page", "two"), ("per_page", "0"), ("per_page", "101")],
)
def test_refuses_value_outside_the_limits(client: TestClient, name: str, value: str) -> None:
    response = client.get(URL, params={name: value})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["query", name]]


@pytest.mark.parametrize("params", [{"page": "10000"}, {"per_page": "100"}])
def test_accepts_the_highest_values(client: TestClient, params: dict[str, str]) -> None:
    assert client.get(URL, params=params).status_code == 200


def test_empty_value_counts_as_not_given(client: TestClient) -> None:
    response = client.get(f"{URL}?page=&per_page=")

    assert response.status_code == 200
    assert (response.json()["page"], response.json()["per_page"]) == (1, 20)
