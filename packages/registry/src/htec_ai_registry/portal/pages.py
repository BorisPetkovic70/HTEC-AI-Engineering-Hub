"""Page routes of the portal."""

from pathlib import Path

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from htec_ai_registry.dependencies import SessionDep
from htec_ai_registry.services import catalogue

FOLDER = Path(__file__).parent
STATIC_FOLDER = FOLDER / "static"
# In .html templates, Jinja shows every value as plain text, so package content can't add HTML.
templates = Jinja2Templates(FOLDER / "templates")

# Pages aren't part of the API, so they stay out of its documentation.
router = APIRouter(include_in_schema=False)


@router.get("/")
def show_catalogue(request: Request, session: SessionDep) -> HTMLResponse:
    """Show the packages in the registry."""
    result = catalogue.list_packages(session)
    return templates.TemplateResponse(request, "catalogue.html", {"result": result})
