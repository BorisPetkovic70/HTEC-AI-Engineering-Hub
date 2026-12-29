"""Page routes of the portal."""

import math
from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from htec_ai_registry.dependencies import PageParam, PerPageParam, SearchParam, SessionDep
from htec_ai_registry.services import catalogue

FOLDER = Path(__file__).parent
STATIC_FOLDER = FOLDER / "static"
# In .html templates, Jinja shows every value as plain text, so package content can't add HTML.
templates = Jinja2Templates(FOLDER / "templates")

# Pages aren't part of the API, so they stay out of its documentation.
router = APIRouter(include_in_schema=False)


@router.get("/")
def show_catalogue(
    request: Request,
    session: SessionDep,
    q: SearchParam = None,
    page: PageParam = catalogue.FIRST_PAGE,
    per_page: PerPageParam = catalogue.DEFAULT_PER_PAGE,
) -> HTMLResponse:
    """Show one page of the packages that match the search text."""
    result = catalogue.list_packages(session, q=q, page=page, per_page=per_page)

    def link_to(number: int) -> str:
        # Only the page changes: everything else in the address stays, such as per_page.
        return f"?{request.url.include_query_params(page=number).query}"

    context = {
        "result": result,
        "q": q,
        "page": page,
        "last_page": math.ceil(result.total / per_page),
        "link_to": link_to,
    }
    return templates.TemplateResponse(request, "catalogue.html", context)


def show_invalid_input(request: Request, error: RequestValidationError) -> HTMLResponse:
    """Show which inputs in the address were refused."""
    # The last part of `loc` is the name of the input, e.g. ("query", "page").
    names = ", ".join(sorted({str(detail["loc"][-1]) for detail in error.errors()}))
    context = {
        "title": "This address doesn't work",
        "message": f"It contains a value that isn't allowed for: {names}.",
    }
    return templates.TemplateResponse(request, "error.html", context, status_code=422)
