"""FastAPI application factory."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.exception_handlers import (
    http_exception_handler,
    request_validation_exception_handler,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import OperationalError
from sqlalchemy.exc import TimeoutError as NoFreeConnectionError
from starlette.exceptions import HTTPException

from htec_ai_registry.api import packages
from htec_ai_registry.config import Settings
from htec_ai_registry.db import make_engine
from htec_ai_registry.portal import pages
from htec_ai_registry.storage import LocalStorage

logger = logging.getLogger(__name__)


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Connect the app to its database and storage, and close the connections at the end."""
    # A missing setting stops the server here, and not at the first request.
    settings = Settings()
    engine = make_engine(str(settings.database_url))
    app.state.engine = engine
    app.state.storage = LocalStorage(settings.storage_dir)
    yield
    engine.dispose()


def _is_api(request: Request) -> bool:
    """Whether to answer with JSON for a program, and not with a page for a person."""
    return request.url.path.startswith("/api/")


def create_app() -> FastAPI:
    """Build the registry application."""
    app = FastAPI(title="HTEC AI Engineering Hub registry", lifespan=_lifespan)
    app.include_router(packages.router)
    app.include_router(pages.router)
    app.mount("/static", StaticFiles(directory=pages.STATIC_FOLDER))

    @app.exception_handler(RequestValidationError)
    async def refuse_input(request: Request, error: RequestValidationError) -> Response:
        """Answer invalid input with JSON in the API, and with a page in the portal."""
        if _is_api(request):
            return await request_validation_exception_handler(request, error)
        return pages.show_invalid_input(request, error)

    @app.exception_handler(404)
    async def not_found(request: Request, error: HTTPException) -> Response:
        """Answer an unknown address or package, also when no route matches."""
        if _is_api(request):
            return await http_exception_handler(request, error)
        return pages.show_not_found(request)

    @app.exception_handler(OperationalError)
    @app.exception_handler(NoFreeConnectionError)
    async def database_problem(
        request: Request, error: OperationalError | NoFreeConnectionError
    ) -> Response:
        """Ask to try again later: the database is down, too busy, or its disk is full, for example.

        The reason is only for our own log.
        """
        # The original error leaves out the SQL and its values, which can hold a visitor's search.
        reason = error.orig if isinstance(error, OperationalError) else error
        kind = type(reason).__name__
        logger.error("Database error on %s: %s: %s", request.url.path, kind, reason)
        if _is_api(request):
            return JSONResponse({"detail": "Registry not available, try again later"}, 503)
        return pages.show_unavailable(request)

    @app.get("/health")
    def health() -> dict[str, str]:
        """Report that the server is running."""
        return {"status": "ok"}

    return app
