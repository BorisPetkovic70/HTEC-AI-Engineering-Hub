"""The catalogue page (docs/specs/browse-packages.md)."""

import json
import re
from collections.abc import Callable
from html import unescape
from typing import get_args

import pytest
from fastapi.testclient import TestClient

from htec_ai_manifest import PackageType

AddPackage = Callable[..., None]


def link(page: str, text: str) -> str | None:
    """The address of the link with this text, or None if the page doesn't have it."""
    match = re.search(rf'href="([^"]*)">{text}</a>', page)
    return unescape(match[1]) if match else None


def card_names(page: str) -> list[str]:
    """The package names in the card titles, in the order of the page. Finds linked titles too."""
    return re.findall(r"<h2[^>]*>(?:<a[^>]*>)?(@[^<]+)<", page)


def search_form(page: str) -> dict[str, str]:
    """The names and values that the browser sends when a visitor presses Search."""
    form = re.search(r'<form[^>]*role="search".*?</form>', page, re.DOTALL)
    assert form is not None
    inputs = re.findall(r'<input[^>]* name="([^"]*)" value="([^"]*)"', form[0])
    return {unescape(name): unescape(value) for name, value in inputs}


@pytest.mark.usefixtures("seed_packages")
def test_page_shows_the_same_packages_as_the_api(client: TestClient) -> None:
    names = [item["name"] for item in client.get("/api/v1/packages").json()["items"]]

    page = client.get("/")

    assert page.status_code == 200
    assert len(names) == 10
    assert card_names(page.text) == names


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

    # With its tag, because the word is also in the address of the "Templates" tab.
    assert ">template</span>" in page
    for text in ("1.2.0", "Describe a pull request", "documentation", "codex"):
        assert text in page


@pytest.mark.usefixtures("seed_packages")
def test_every_card_opens_the_page_of_its_package(client: TestClient) -> None:
    page = client.get("/").text

    names = card_names(page)
    assert len(names) == 10
    for name in names:
        # Without hx-boost="false", a click changes the address but keeps showing the catalogue.
        assert f'<a href="/packages/{name}" hx-boost="false">{name}</a>' in page
        assert f"{name}</h1>" in client.get(f"/packages/{name}").text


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
        names += card_names(page)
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
        ("q=" + "a" * 101, "q"),
        ("q=a%00b", "q"),
        ("type=banana", "type"),
        ("tag=a%00b", "tag"),
    ],
)
def test_invalid_input_shows_error_page(client: TestClient, query: str, refused: str) -> None:
    response = client.get(f"/?{query}")

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("text/html")
    assert f"isn&#39;t allowed for: {refused}." in response.text
    assert link(response.text, "Go to all packages") == "/"


def test_unknown_address_shows_error_page(client: TestClient) -> None:
    response = client.get("/missing")

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("text/html")
    assert "Page not found" in response.text
    assert link(response.text, "Go to all packages") == "/"


@pytest.mark.usefixtures("seed_packages")
def test_search_shows_only_matches(client: TestClient) -> None:
    page = client.get("/?q=cpp+review").text

    assert card_names(page) == ["@embedded/cpp-code-review"]


@pytest.mark.usefixtures("seed_packages")
def test_search_without_matches_shows_message(client: TestClient) -> None:
    page = client.get("/?q=zzz")

    assert page.status_code == 200
    assert "No packages found" in page.text


def test_search_form_keeps_everything_except_the_page(client: TestClient) -> None:
    page = client.get("/?q=git&per_page=2&page=2").text

    assert search_form(page) == {"q": "git", "per_page": "2"}


def test_html_in_the_address_is_shown_as_text(client: TestClient) -> None:
    text = '"><script>alert(1)</script>'

    page = client.get("/", params={"q": text, "tag": text, "other": text}).text

    assert "<script>" not in page
    assert search_form(page) == {"q": text, "tag": text, "other": text}


@pytest.mark.usefixtures("seed_packages")
def test_page_links_keep_the_search_text(client: TestClient) -> None:
    address = link(client.get("/?q=cpp&per_page=1").text, "Next")

    assert address is not None
    page = client.get(address).text
    assert card_names(page) == ["@embedded/cpp-coding-guidelines"]


def active_tab(page: str) -> str:
    """The label of the tab that is marked as the current one."""
    tabs = re.findall(r'aria-current="page"[^>]*>([^<]*)</a>', page)
    assert len(tabs) == 1
    return str(tabs[0])


@pytest.mark.usefixtures("seed_packages")
@pytest.mark.parametrize(
    ("label", "package_type"),
    [
        ("Skills", "skill"),
        ("Agents", "agent"),
        ("Workflows", "workflow"),
        ("Templates", "template"),
        ("MCP configs", "mcp-config"),
        ("Prompts", "prompt"),
    ],
)
def test_tab_shows_the_packages_of_its_type(
    client: TestClient, label: str, package_type: str
) -> None:
    items = client.get("/api/v1/packages", params={"type": package_type}).json()["items"]
    address = link(client.get("/").text, label)
    assert address is not None

    page = client.get(address).text

    assert items
    assert card_names(page) == [item["name"] for item in items]
    assert active_tab(page) == label


def test_every_package_type_has_a_tab(client: TestClient) -> None:
    page = client.get("/").text

    # A new type in the manifest needs a tab too, otherwise nobody can browse it.
    for package_type in get_args(PackageType):
        assert f'href="?type={package_type}"' in page


def test_all_tab_removes_the_type(client: TestClient) -> None:
    page = client.get("/?type=skill&q=git").text

    assert link(page, "All") == "?q=git"
    assert active_tab(client.get("/?q=git").text) == "All"


def test_tab_keeps_everything_except_the_page_number(client: TestClient) -> None:
    page = client.get("/?q=git&per_page=2&page=2").text

    # No page number, so the tab starts at page 1.
    assert link(page, "Skills") == "?q=git&per_page=2&type=skill"


def test_search_form_keeps_the_type(client: TestClient) -> None:
    page = client.get("/?type=skill").text

    assert search_form(page) == {"q": "", "type": "skill"}


@pytest.mark.usefixtures("seed_packages")
def test_tag_on_a_card_shows_the_packages_with_that_tag(client: TestClient) -> None:
    address = link(client.get("/").text, "code-review")
    assert address is not None

    page = client.get(address).text

    assert card_names(page) == [
        "@embedded/cpp-code-review",
        "@platform/security-reviewer",
    ]


@pytest.mark.usefixtures("seed_packages")
def test_tag_link_keeps_everything_except_the_page_number(client: TestClient) -> None:
    page = client.get("/?q=git&type=skill&per_page=1&page=2").text

    assert link(page, "git") == "?q=git&type=skill&per_page=1&tag=git"


@pytest.mark.usefixtures("seed_packages")
def test_tag_link_replaces_the_active_tag(client: TestClient) -> None:
    page = client.get("/?tag=git").text

    assert link(page, "documentation") == "?tag=documentation"


def test_active_tag_can_be_removed(client: TestClient) -> None:
    # Nothing matches here, which is when a visitor needs this link most.
    page = client.get("/?q=git&tag=missing&page=2").text

    assert "missing</span>" in page
    assert link(page, "Remove tag") == "?q=git"


def test_page_without_active_tag_has_nothing_to_remove(client: TestClient) -> None:
    assert link(client.get("/").text, "Remove tag") is None


def test_search_form_keeps_the_tag(client: TestClient) -> None:
    page = client.get("/?tag=git").text

    assert search_form(page) == {"q": "", "tag": "git"}


def test_scripts_of_the_page_can_be_loaded(client: TestClient) -> None:
    addresses = re.findall(r'<script src="([^"]+)"', client.get("/").text)

    assert addresses == ["/static/vendor/htmx/htmx.min.js", "/static/portal.js"]
    for address in addresses:
        response = client.get(address)
        assert response.status_code == 200
        assert "javascript" in response.headers["content-type"]


@pytest.mark.usefixtures("seed_packages")
def test_search_box_tabs_and_results_are_replaced_together(client: TestClient) -> None:
    page = client.get("/").text

    # Everything from the opening tag of the replaced part to the end of the page content.
    before, replaced = page.split('<div id="catalogue"')
    assert 'hx-boost="true" hx-target="#catalogue" hx-select="#catalogue"' in replaced
    for part in ('role="search"', 'class="nav nav-tabs', "@ana/git-helpers"):
        assert part not in before
        assert part in replaced


def test_loading_indicator_exists_outside_the_replaced_part(client: TestClient) -> None:
    before, replaced = client.get("/").text.split('<div id="catalogue"')

    assert 'hx-indicator="#loading"' in replaced
    assert 'id="loading"' in before


@pytest.mark.parametrize(("status", "shown"), [("422", True), ("503", True), ("500", False)])
def test_htmx_shows_only_our_own_error_pages(client: TestClient, status: str, shown: bool) -> None:
    settings = re.search(r"name=\"htmx-config\" content='([^']*)'", client.get("/").text)
    assert settings is not None

    # Like htmx, take the first rule that matches.
    rules = json.loads(settings[1])["responseHandling"]
    rule = next(rule for rule in rules if re.search(rule["code"], status))

    # A 500 has no page of ours, so showing it would leave the visitor with an empty page.
    assert rule["swap"] is shown
    if shown:
        assert rule["target"] == rule["select"] == "main"
