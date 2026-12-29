# HTEC AI Engineering Hub

An internal "npm for AI engineering resources": a registry and web portal for publishing and browsing versioned
packages (skills, agents, workflows, templates), and a CLI, `htec-ai`, that installs them where each AI tool expects
them (for example `.claude/skills/` for Claude Code).

Status: early setup. Design decisions are in [`docs/adr/`](docs/adr/), the domain model in
[`docs/design/domain-model.md`](docs/design/domain-model.md).

## Repository layout

A [uv workspace](docs/adr/0004-structure-repo-as-uv-workspace.md) with three packages:

| Folder | Package | What it is |
|---|---|---|
| `packages/manifest` | `htec-ai-manifest` | The manifest model, shared by the registry and the CLI |
| `packages/registry` | `htec-ai-registry` | Registry API and web portal (FastAPI), deployed as a Docker image |
| `packages/cli` | `htec-ai` | The `htec-ai` command-line tool |

## Development

Requirements: [uv](https://docs.astral.sh/uv/), `make` and Docker with Compose. uv installs the pinned Python version
itself.

```sh
make install   # create the virtual environment with all packages and dev tools
make fmt       # format code
make lint      # Ruff (lint + format check) and mypy
make test      # pytest (needs Docker: the tests start their own PostgreSQL)
make audit     # check dependencies for known vulnerabilities (pip-audit)
make ci        # everything CI runs
```

To create the local database (on port 5433) and fill it with example packages:

```sh
cp .env.example .env   # once: settings for local development
make db                # start PostgreSQL in Docker
make migrate           # create or update the tables
make seed              # add the example packages; safe to run again
```

To start the app on port 8001, with the database running:

```sh
make dev
```

Then open `http://localhost:8001` to see the packages. The app keeps running until you press Ctrl+C. Try the API in a
second terminal:

```sh
curl "http://localhost:8001/api/v1/packages?per_page=2&page=2"
```

The app restarts when the code changes. The API documentation is at `http://localhost:8001/docs`.

After pulling, compare your `.env` with `.env.example`: a new setting may be missing.

`docker compose stop` stops the database and keeps its data. The package archives are in `.local/storage`.

A published version never changes, so `make seed` refuses an example package whose files were edited. Add a new version
folder in `packages/registry/seed/`, or start again with an empty registry. This deletes all local registry data:

```sh
docker compose down -v
rm -r .local/storage
make db migrate seed
```

CI only calls `make ci`; all logic lives in the [`Makefile`](Makefile), so CI can move to another host by rewriting
one short pipeline file.

## Rules for contributions

- Public-safe content only: no proprietary information, internal URLs, secrets or client data. Synthetic data only.
- No hard-coded hosts: repository and index URLs belong in configuration (checked by `make check-hosts`).
- Small PRs (under ~400 lines) from short-lived branches; commit messages start with `feat:`, `fix:`, `docs:`,
  `test:` or `chore:`.
