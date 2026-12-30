"""The page of one package (docs/specs/view-package.md)."""

from collections.abc import Callable
from datetime import UTC, datetime
from html import unescape

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text, update
from sqlalchemy.orm import Session

from htec_ai_registry.models import Version

AddPackage = Callable[..., None]


@pytest.mark.usefixtures("seed_packages")
def test_page_shows_details_of_the_latest_version(client: TestClient) -> None:
    response = client.get("/packages/@embedded/cpp-code-review")

    assert response.status_code == 200
    page = response.text
    for part in (
        "@embedded/cpp-code-review</h1>",
        ">skill</span>",
        ">1.10.0</span>",
        '<p class="text-break">C++ code review workflow</p>',
        "<dd>claude, codex</dd>",
        "<dd>Marko (marko)</dd>",
    ):
        assert part in page
    assert "beta" not in page


@pytest.mark.usefixtures("seed_packages")
def test_page_does_not_show_the_email_address(client: TestClient) -> None:
    page = client.get("/packages/@embedded/cpp-code-review").text

    assert "example.com" not in page


@pytest.mark.usefixtures("seed_packages")
def test_same_package_as_json_and_as_page(client: TestClient) -> None:
    path = "packages/@marko/git-helpers"

    api, page = client.get(f"/api/v1/{path}"), client.get(f"/{path}")

    # One address each, so neither has to guess what the client wants (ADR-0006).
    assert api.headers["content-type"] == "application/json"
    assert page.headers["content-type"].startswith("text/html")
    assert api.json()["latest_version"] == "0.2.0"
    assert ">0.2.0</span>" in page.text


def test_publish_date_is_in_utc(
    client: TestClient, session: Session, add_package: AddPackage
) -> None:
    add_package("@ana/git-helpers")
    session.execute(update(Version).values(published_at=datetime(2026, 6, 30, 23, 30, tzinfo=UTC)))
    # For this database it is already the first of July.
    session.execute(text("SET LOCAL TIME ZONE 'Europe/Belgrade'"))

    page = client.get("/packages/@ana/git-helpers").text

    assert "<dd>2026-06-30</dd>" in page


@pytest.mark.usefixtures("seed_packages")
def test_tag_links_to_the_catalogue(client: TestClient) -> None:
    page = client.get("/packages/@embedded/cpp-code-review").text

    assert 'href="/?tag=cpp">cpp</a>' in page
    assert 'href="/?tag=code-review">code-review</a>' in page


@pytest.mark.usefixtures("seed_packages")
def test_dependency_links_to_its_page(client: TestClient) -> None:
    page = unescape(client.get("/packages/@embedded/cpp-code-review").text)

    address = "/packages/@embedded/cpp-coding-guidelines"
    assert f'href="{address}">@embedded/cpp-coding-guidelines</a>' in page
    assert "<code>>=1.0.0, <2.0.0</code>" in page
    assert client.get(address).status_code == 200


def test_dependency_with_only_prereleases_has_no_link(
    client: TestClient, add_package: AddPackage
) -> None:
    add_package("@ana/unfinished", "0.1.0-beta.1")
    add_package("@web/app", dependencies=[{"name": "@ana/unfinished", "version": ">=0.1.0-beta.1"}])

    page = client.get("/packages/@web/app").text

    assert "@ana/unfinished</span>" in page
    assert "/packages/@ana/unfinished" not in page


def test_package_without_dependencies_has_no_heading_for_them(
    client: TestClient, add_package: AddPackage
) -> None:
    add_package("@ana/git-helpers")

    assert "Needs" not in client.get("/packages/@ana/git-helpers").text


def test_html_in_a_description_is_shown_as_text(
    client: TestClient, add_package: AddPackage
) -> None:
    add_package("@ana/sneaky", description="<script>alert(1)</script>")

    page = client.get("/packages/@ana/sneaky").text

    assert "<script>alert" not in page
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in page


@pytest.mark.parametrize(
    "path",
    [
        "@embedded/missing",
        "embedded/cpp-code-review",
        "@embedded/cpp%00code",
        "@ana/unfinished",  # only a pre-release
    ],
)
def test_unknown_package_shows_error_page(
    client: TestClient, add_package: AddPackage, path: str
) -> None:
    add_package("@embedded/cpp-code-review")
    add_package("@ana/unfinished", "0.1.0-beta.1")

    response = client.get(f"/packages/{path}")

    assert response.status_code == 404
    assert "Page not found" in response.text
