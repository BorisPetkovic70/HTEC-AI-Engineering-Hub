"""Starting the app and connecting it to the database."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import literal, select

from htec_ai_registry.app import create_app
from htec_ai_registry.dependencies import SessionDep


@pytest.fixture(autouse=True)
def settings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Settings for these tests, without the developer's own `.env`."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HTEC_AI_STORAGE_DIR", str(tmp_path))


def test_route_can_query_the_configured_database(
    monkeypatch: pytest.MonkeyPatch, database_url: str
) -> None:
    monkeypatch.setenv("HTEC_AI_DATABASE_URL", database_url)
    app = create_app()

    @app.get("/probe")
    def probe(session: SessionDep) -> int | None:
        return session.scalar(select(literal(42)))

    with TestClient(app) as client:
        response = client.get("/probe")

    assert response.json() == 42


def test_health_works_while_database_is_down(monkeypatch: pytest.MonkeyPatch) -> None:
    # Nothing listens on port 1.
    monkeypatch.setenv("HTEC_AI_DATABASE_URL", "postgresql+psycopg://u:p@localhost:1/db")

    with TestClient(create_app()) as client:
        response = client.get("/health")

    assert response.status_code == 200


def test_does_not_start_without_database_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HTEC_AI_DATABASE_URL", raising=False)

    with pytest.raises(ValidationError, match="database_url"), TestClient(create_app()):
        pass
