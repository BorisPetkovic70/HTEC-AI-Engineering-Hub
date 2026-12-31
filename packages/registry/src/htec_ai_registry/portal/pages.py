"""Page routes of the portal."""

import logging
import math
from datetime import UTC
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from htec_ai_manifest import PackageType
from htec_ai_registry.dependencies import (
    PageParam,
    PerPageParam,
    SearchParam,
    SessionDep,
    StorageDep,
    TagParam,
    TypeParam,
)
from htec_ai_registry.services import catalogue
from htec_ai_registry.services.readme import ReadmeError, read_readme

logger = logging.getLogger(__name__)

FOLDER = Path(__file__).parent
STATIC_FOLDER = FOLDER / "static"
# In .html templates, Jinja shows every value as plain text, so package content can't add HTML.
templates = Jinja2Templates(FOLDER / "templates")

# The tabs, in the order they are shown. None is the tab for every type.
TABS: dict[PackageType | None, str] = {
    None: "All",
    "skill": "Skills",
    "agent": "Agents",
    "workflow": "Workflows",
    "template": "Templates",
    "mcp-config": "MCP configs",
    "prompt": "Prompts",
}

# Pages aren't part of the API, so they stay out of its documentation.
router = APIRouter(include_in_schema=False)


@router.get("/")
def show_catalogue(
    request: Request,
    session: SessionDep,
    q: SearchParam = None,
    type: TypeParam = None,
    tag: TagParam = None,
    page: PageParam = catalogue.FIRST_PAGE,
    per_page: PerPageParam = catalogue.DEFAULT_PER_PAGE,
) -> HTMLResponse:
    """Show one page of the packages that match every given filter."""
    result = catalogue.list_packages(session, q=q, type=type, tag=tag, page=page, per_page=per_page)

    def link_with(**changes: str | int | None) -> str:
        """Link to this address with other values. None removes a value, and all others stay."""
        url = request.url.remove_query_params(list(changes))
        new = {name: value for name, value in changes.items() if value is not None}
        return f"?{url.include_query_params(**new).query}"

    context = {
        "result": result,
        "q": q,
        "type": type,
        "tag": tag,
        "tabs": TABS,
        "page": page,
        "last_page": math.ceil(result.total / per_page),
        "link_with": link_with,
    }
    return templates.TemplateResponse(request, "catalogue.html", context)


@router.get("/packages/{namespace}/{name}")
def show_package(
    request: Request, session: SessionDep, storage: StorageDep, namespace: str, name: str
) -> HTMLResponse:
    """Show the latest stable version of one package. The namespace includes its `@`."""
    package = catalogue.get_package(session, namespace=namespace, name=name)
    if package is None:
        raise HTTPException(404)
    try:
        readme = read_readme(storage, package.storage_key)
    except ReadmeError as error:
        # The rest of the page still works. The reason is only for our own log.
        logger.warning("README of %s unavailable: %s", package.name, error)
        readme = None
    context = {
        "package": package,
        # The database can use any time zone, so choose one for the date.
        "published_on": package.published_at.astimezone(UTC).date(),
        "readme": readme,
    }
    return templates.TemplateResponse(request, "package.html", context)


def show_invalid_input(request: Request, error: RequestValidationError) -> HTMLResponse:
    """Show which inputs in the address were refused."""
    # The last part of `loc` is the name of the input, e.g. ("query", "page").
    names = ", ".join(sorted({str(detail["loc"][-1]) for detail in error.errors()}))
    context = {
        "title": "This address doesn't work",
        "message": f"It contains a value that isn't allowed for: {names}.",
    }
    return templates.TemplateResponse(request, "error.html", context, status_code=422)


def show_not_found(request: Request) -> HTMLResponse:
    """Show that there is nothing at this address."""
    context = {"title": "Page not found", "message": "There is nothing at this address."}
    return templates.TemplateResponse(request, "error.html", context, status_code=404)


def show_unavailable(request: Request) -> HTMLResponse:
    """Show that the registry doesn't work at the moment."""
    context = {"title": "The registry isn't available", "message": "Please try again later."}
    return templates.TemplateResponse(request, "error.html", context, status_code=503)
