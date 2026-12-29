"""The package list in the API (docs/specs/browse-packages.md)."""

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
