"""Entry point of the `htec-ai` command."""

from importlib.metadata import version as package_version

import typer

app = typer.Typer(help="Install AI engineering resources from the HTEC AI Engineering Hub.")


@app.callback()
def main() -> None:
    """HTEC AI Engineering Hub CLI."""


@app.command()
def version() -> None:
    """Print the installed htec-ai version."""
    typer.echo(package_version("htec-ai"))
