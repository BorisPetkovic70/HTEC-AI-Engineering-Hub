"""The catalogue page (docs/specs/browse-packages.md)."""

import re
from collections.abc import Callable
from html import unescape

import pytest
from fastapi.testclient import TestClient

AddPackage = Callable[..., None]


def link(page: str, text: str) -> str | None:
    """The address of the link with this text, or None if the page doesn't have it."""
    match = re.search(rf'href="([^"]*)">{text}</a>', page)
    return unescape(match[1]) if match else None


@pytest.mark.usefixtures("seed_packages")
def test_page_shows_the_same_packages_as_the_api(client: TestClient) -> None:
    names = [item["name"] for item in client.get("/api/v1/packages").json()["items"]]

    page = client.get("/")

    assert page.status_code == 200
    assert len(names) == 10
    assert re.findall(r"@[a-z]+/[a-z-]+", page.text) == names


def test_card_shows_content_of_the_package(client: TestClient, add_package: AddPackage) -> None:
    add_package(
        "@web/pr-description",
        "1.2.0",
        type="template",
        description="Describe a pull request",
        tags=["documentation"],
        targets=["codex"],
    )

    page = client.get("/").text

    for text in ("template", "1.2.0", "Describe a pull request", "documentation", "codex"):
        assert text in page


def test_html_in_a_description_is_shown_as_text(
    client: TestClient, add_package: AddPackage
) -> None:
    add_package("@ana/sneaky", description="<script>alert(1)</script>")

    page = client.get("/").text

    assert "<script>" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page


def test_empty_catalogue_shows_message(client: TestClient) -> None:
    page = client.get("/")

    assert page.status_code == 200
    assert "No packages found" in page.text


def test_stylesheet_of_the_page_can_be_loaded(client: TestClient) -> None:
    addresses = re.findall(r'<link rel="stylesheet" href="([^"]+)"', client.get("/").text)

    assert addresses
    for address in addresses:
        response = client.get(address)
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/css")


@pytest.mark.usefixtures("seed_packages")
def test_next_links_lead_through_all_packages(client: TestClient) -> None:
    names = []
    address: str | None = "/?per_page=1"
    while address:
        page = client.get(address).text
        names += re.findall(r"@[a-z]+/[a-z-]+", page)
        address = link(page, "Next")

    # One package per page also shows that the links keep per_page.
    assert names == [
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


@pytest.mark.usefixtures("seed_packages")
def test_previous_link_leads_back(client: TestClient) -> None:
    first, second = (client.get(f"/?per_page=2&page={number}").text for number in (1, 2))

    assert link(first, "Previous") is None
    address = link(second, "Previous")
    assert address is not None
    assert client.get(address).text == first


@pytest.mark.usefixtures("seed_packages")
def test_last_page_has_no_next_link(client: TestClient) -> None:
    page = client.get("/?per_page=1&page=10").text

    assert "Page 10 of 10" in page
    assert link(page, "Next") is None


@pytest.mark.usefixtures("seed_packages")
def test_single_page_has_no_page_links(client: TestClient) -> None:
    page = client.get("/").text

    assert link(page, "Previous") is None
    assert link(page, "Next") is None


@pytest.mark.usefixtures("seed_packages")
def test_page_past_the_end_links_to_the_first(client: TestClient) -> None:
    page = client.get("/?per_page=2&page=99").text

    assert "No packages found" in page
    address = link(page, "Go to the first page")
    assert address is not None
    assert "@embedded/cpp-code-review" in client.get(address).text


def test_empty_catalogue_has_no_link_to_the_first_page(client: TestClient) -> None:
    assert link(client.get("/").text, "Go to the first page") is None


@pytest.mark.parametrize(
    ("query", "refused"),
    [
        ("page=0", "page"),
        ("page=10001", "page"),
        ("per_page=101", "per_page"),
        ("page=0&per_page=101", "page, per_page"),
    ],
)
def test_invalid_input_shows_error_page(client: TestClient, query: str, refused: str) -> None:
    response = client.get(f"/?{query}")

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("text/html")
    assert f"isn&#39;t allowed for: {refused}." in response.text
    assert link(response.text, "Go to all packages") == "/"
