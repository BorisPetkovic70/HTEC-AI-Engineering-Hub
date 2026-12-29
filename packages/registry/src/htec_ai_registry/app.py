"""FastAPI application factory."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from htec_ai_registry.api import packages
from htec_ai_registry.config import Settings
from htec_ai_registry.db import make_engine
from htec_ai_registry.portal import pages


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Create the database engine when the server starts, and close its connections at the end."""
    # A missing setting stops the server here, and not at the first request.
    engine = make_engine(str(Settings().database_url))
    app.state.engine = engine
    yield
    engine.dispose()


def create_app() -> FastAPI:
    """Build the registry application."""
    app = FastAPI(title="HTEC AI Engineering Hub registry", lifespan=_lifespan)
    app.include_router(packages.router)
    app.include_router(pages.router)
    app.mount("/static", StaticFiles(directory=pages.STATIC_FOLDER))

    @app.get("/health")
    def health() -> dict[str, str]:
        """Report that the server is running."""
        return {"status": "ok"}

    return app
