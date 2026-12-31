"""Starting the app and connecting it to the database and the storage."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, literal, select

from htec_ai_registry.app import create_app
from htec_ai_registry.dependencies import SessionDep, StorageDep
from htec_ai_registry.storage import LocalStorage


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


def test_route_can_read_the_configured_storage(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    folder = tmp_path / "archives"
    LocalStorage(folder).put("ana/git-helpers/1.0.0.tar.gz", b"archive")
    monkeypatch.setenv("HTEC_AI_STORAGE_DIR", str(folder))
    monkeypatch.setenv("HTEC_AI_DATABASE_URL", "postgresql+psycopg://u:p@localhost:1/db")
    app = create_app()

    @app.get("/probe")
    def probe(storage: StorageDep) -> str:
        return storage.get("ana/git-helpers/1.0.0.tar.gz").decode()

    with TestClient(app) as client:
        response = client.get("/probe")

    assert response.json() == "archive"


def test_health_works_while_database_is_down(monkeypatch: pytest.MonkeyPatch) -> None:
    # Nothing listens on port 1.
    monkeypatch.setenv("HTEC_AI_DATABASE_URL", "postgresql+psycopg://u:p@localhost:1/db")

    with TestClient(create_app()) as client:
        response = client.get("/health")

    assert response.status_code == 200


@pytest.mark.parametrize(
    "path",
    ["/", "/packages/@ana/git-helpers", "/api/v1/packages", "/api/v1/packages/@ana/git-helpers"],
)
def test_stopped_database_gives_503_without_details(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, path: str
) -> None:
    url = "postgresql+psycopg://db-user:db-password@localhost:1/db-name"
    monkeypatch.setenv("HTEC_AI_DATABASE_URL", url)

    with TestClient(create_app()) as client:
        response = client.get(path)

    assert response.status_code == 503
    assert "try again later" in response.text
    is_json = response.headers["content-type"] == "application/json"
    assert is_json == path.startswith("/api/")
    for detail in ("db-", "localhost", "127.0.0.1", "connection", "psycopg", "SELECT", "Traceback"):
        assert detail not in response.text
    # We need the reason ourselves, but never the password.
    assert f"Database error on {path}: OperationalError: connection failed" in caplog.text
    assert "db-password" not in caplog.text


def test_no_free_connection_gives_503(monkeypatch: pytest.MonkeyPatch, database_url: str) -> None:
    monkeypatch.setenv("HTEC_AI_DATABASE_URL", database_url)
    app = create_app()

    with TestClient(app, raise_server_exceptions=False) as client:
        # Only one connection, and the test itself keeps it. This happens when a database hangs.
        app.state.engine.dispose()
        app.state.engine = create_engine(
            database_url, pool_size=1, max_overflow=0, pool_timeout=0.01
        )
        with app.state.engine.connect():
            response = client.get("/")
        app.state.engine.dispose()

    assert response.status_code == 503
    assert "try again later" in response.text


@pytest.mark.parametrize("setting", ["database_url", "storage_dir"])
def test_does_not_start_without_setting(monkeypatch: pytest.MonkeyPatch, setting: str) -> None:
    monkeypatch.setenv("HTEC_AI_DATABASE_URL", "postgresql+psycopg://u:p@localhost:1/db")
    monkeypatch.delenv(f"HTEC_AI_{setting.upper()}")

    with pytest.raises(ValidationError, match=setting), TestClient(create_app()):
        pass
