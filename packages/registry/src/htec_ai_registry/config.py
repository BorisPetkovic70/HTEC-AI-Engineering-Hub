"""Settings, read from environment variables or a local `.env` file."""

from pathlib import Path

from pydantic import PostgresDsn
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Registry settings. Each one is an environment variable that starts with `HTEC_AI_`."""

    model_config = SettingsConfigDict(
        env_prefix="HTEC_AI_",
        env_file=".env",
        extra="ignore",
        env_ignore_empty=True,  # an empty value counts as missing
        # Settings hold passwords: an error must not print the value.
        hide_input_in_errors=True,
    )

    database_url: PostgresDsn
    # Folder for package archives. No default, so they never land in a folder that gets wiped.
    storage_dir: Path
