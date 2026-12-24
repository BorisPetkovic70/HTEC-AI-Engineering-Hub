"""FastAPI application factory."""

from fastapi import FastAPI


def create_app() -> FastAPI:
    """Build the registry application."""
    app = FastAPI(title="HTEC AI Engineering Hub registry")

    @app.get("/health")
    def health() -> dict[str, str]:
        """Report that the server is running."""
        return {"status": "ok"}

    return app
