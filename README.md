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

To create the local database (on port 5433):

```sh
cp .env.example .env   # once: settings for local development
make db                # start PostgreSQL in Docker
make migrate           # create or update the tables
```

`docker compose stop` stops the database and keeps its data.

CI only calls `make ci`; all logic lives in the [`Makefile`](Makefile), so CI can move to another host by rewriting
one short pipeline file.

## Rules for contributions

- Public-safe content only: no proprietary information, internal URLs, secrets or client data. Synthetic data only.
- No hard-coded hosts: repository and index URLs belong in configuration (checked by `make check-hosts`).
- Small PRs (under ~400 lines) from short-lived branches; commit messages start with `feat:`, `fix:`, `docs:`,
  `test:` or `chore:`.
