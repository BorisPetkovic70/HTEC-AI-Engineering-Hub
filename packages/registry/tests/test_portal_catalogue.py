"""The catalogue page (docs/specs/browse-packages.md)."""

import re
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

AddPackage = Callable[..., None]


@pytest.mark.usefixtures("seed_packages")
def test_page_shows_the_same_packages_as_the_api(client: TestClient) -> None:
    names = [item["name"] for item in client.get("/api/v1/packages").json()["items"]]

    page = client.get("/")

    assert page.status_code == 200
    assert len(names) == 3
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
    links = re.findall(r'<link rel="stylesheet" href="([^"]+)"', client.get("/").text)

    assert links
    for link in links:
        response = client.get(link)
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/css")
