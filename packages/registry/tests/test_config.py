import pytest
from pydantic import ValidationError

from htec_ai_registry.config import Settings


def test_invalid_database_url_error_hides_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTEC_AI_DATABASE_URL", "mysql://htec:s3cret@db/htec")

    with pytest.raises(ValidationError) as error:
        Settings()

    assert "database_url" in str(error.value)
    assert "s3cret" not in str(error.value)
