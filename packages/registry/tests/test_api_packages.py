"""Package routes of the API (docs/specs/browse-packages.md and view-package.md)."""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient

URL = "/api/v1/packages"

pytestmark = pytest.mark.usefixtures("seed_packages")


def test_lists_seed_packages_without_login(client: TestClient) -> None:
    response = client.get(URL)

    assert response.status_code == 200
    body = response.json()
    assert [item["name"] for item in body["items"]] == [
        "@web/accessibility-checker",
        "@embedded/cpp-code-review",
        "@embedded/cpp-coding-guidelines",
        "@ana/explain-code",
        "@ana/git-helpers",
        "@marko/git-helpers",
        "@platform/postgres-tools",
        "@web/pr-description",
        "@platform/release-checklist",
        "@platform/security-reviewer",
    ]
    assert (body["total"], body["page"], body["per_page"]) == (10, 1, 20)


def test_response_has_the_fields_that_clis_read(client: TestClient) -> None:
    body = client.get(URL, params={"per_page": 1}).json()

    # A renamed or removed field breaks installed CLIs and needs /api/v2 (ADR-0006).
    assert body == {
        "items": [
            {
                "name": "@web/accessibility-checker",
                "type": "agent",
                "description": "Finds accessibility problems in web pages",
                "tags": ["accessibility", "frontend"],
                "targets": ["claude", "codex"],
                "latest_version": "1.1.0",
            }
        ],
        "total": 10,
        "page": 1,
        "per_page": 1,
    }


def test_returns_the_requested_page(client: TestClient) -> None:
    body = client.get(URL, params={"page": 2, "per_page": 2}).json()

    assert [item["name"] for item in body["items"]] == [
        "@embedded/cpp-coding-guidelines",
        "@ana/explain-code",
    ]
    assert (body["total"], body["page"], body["per_page"]) == (10, 2, 2)


@pytest.mark.parametrize(
    ("name", "value", "total"), [("q", "cpp", 2), ("type", "workflow", 1), ("tag", "git", 4)]
)
def test_filters_the_list(client: TestClient, name: str, value: str, total: int) -> None:
    body = client.get(URL, params={name: value}).json()

    # The rules of each filter are tested in test_search.py.
    assert body["total"] == total


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("page", "0"),
        ("page", "10001"),
        ("page", "two"),
        ("per_page", "0"),
        ("per_page", "101"),
        ("q", "a" * 101),
        ("q", "a\0b"),
        ("type", "banana"),
        ("tag", "a\0b"),
    ],
)
def test_refuses_value_outside_the_limits(client: TestClient, name: str, value: str) -> None:
    response = client.get(URL, params={name: value})

    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["query", name]]


@pytest.mark.parametrize("params", [{"page": "10000"}, {"per_page": "100"}, {"q": "a" * 100}])
def test_accepts_the_highest_values(client: TestClient, params: dict[str, str]) -> None:
    assert client.get(URL, params=params).status_code == 200


def test_empty_value_counts_as_not_given(client: TestClient) -> None:
    response = client.get(f"{URL}?q=&type=&tag=&page=&per_page=")

    assert response.status_code == 200
    body = response.json()
    assert (body["total"], body["page"], body["per_page"]) == (10, 1, 20)


def test_detail_has_the_fields_that_clis_read(client: TestClient) -> None:
    response = client.get(f"{URL}/@embedded/cpp-code-review")

    assert response.status_code == 200
    body = response.json()
    # The time differs on every run. An offset is needed to know which moment it means.
    assert datetime.fromisoformat(body.pop("published_at")).tzinfo is not None
    # A renamed or removed field breaks installed CLIs and needs /api/v2 (ADR-0006).
    # Comparing the whole body also shows that the author's email address isn't in it.
    assert body == {
        "name": "@embedded/cpp-code-review",
        "type": "skill",
        "description": "C++ code review workflow",
        "tags": ["cpp", "code-review"],
        "targets": ["claude", "codex"],
        "latest_version": "1.10.0",
        "author": {"handle": "marko", "display_name": "Marko"},
        "dependencies": [{"name": "@embedded/cpp-coding-guidelines", "range": ">=1.0.0, <2.0.0"}],
    }


def test_every_listed_package_has_details(client: TestClient) -> None:
    items = client.get(URL).json()["items"]

    details = [client.get(f"{URL}/{item['name']}").json() for item in items]

    assert len(items) == 10
    # A detail has the fields of a list item and more, with the same values.
    assert [{field: detail[field] for field in items[0]} for detail in details] == items


@pytest.mark.parametrize(
    "path", ["@embedded/missing", "embedded/cpp-code-review", "@embedded/cpp%00code"]
)
def test_unknown_package_gives_404(client: TestClient, path: str) -> None:
    # The rules for names are tested in test_package_detail.py.
    response = client.get(f"{URL}/{path}")

    assert response.status_code == 404
    assert response.json() == {"detail": "Package not found"}


def test_unknown_api_address_gives_json(client: TestClient) -> None:
    response = client.get("/api/v1/missing")

    # The portal shows a page here, which a CLI couldn't read.
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}
