import pytest
from pydantic import ValidationError

from htec_ai_registry.config import Settings


def test_invalid_database_url_error_hides_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTEC_AI_DATABASE_URL", "mysql://htec:s3cret@db/htec")

    with pytest.raises(ValidationError) as error:
        Settings()

    assert "database_url" in str(error.value)
    assert "s3cret" not in str(error.value)


def test_empty_storage_dir_counts_as_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    # An empty path would mean the current folder.
    monkeypatch.setenv("HTEC_AI_DATABASE_URL", "postgresql+psycopg://htec:htec@db/htec")
    monkeypatch.setenv("HTEC_AI_STORAGE_DIR", "")

    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)

    assert [e["loc"] for e in error.value.errors()] == [("storage_dir",)]
