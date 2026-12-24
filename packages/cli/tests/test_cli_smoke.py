from importlib.metadata import version

from typer.testing import CliRunner

from htec_ai.main import app


def test_version_prints_installed_version() -> None:
    result = CliRunner().invoke(app, ["version"])

    assert result.exit_code == 0
    assert result.stdout.strip() == version("htec-ai")
