# All build logic lives here; CI only runs `make ci` (see README).
.PHONY: install fmt lint db migrate seed dev test audit check-hosts check-cli-deps ci

install:
	uv sync --all-packages --locked

fmt:
	uv run ruff format .
	uv run ruff check --fix .

lint:
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy

# Start the local PostgreSQL and wait until it accepts connections. Stop it with `docker compose stop`.
db:
	docker compose up -d --wait

# Needs the settings in .env.example, from .env or the environment.
migrate:
	uv run alembic -c packages/registry/alembic.ini upgrade head

# Add the synthetic packages to the local registry. Safe to run again.
seed:
	uv run python -m htec_ai_registry.seed packages/registry/seed

# Run the app on http://localhost:8001 and restart it when the code changes. Needs `make db migrate`.
dev:
	uv run uvicorn --factory htec_ai_registry.app:create_app --port 8001 --reload --reload-dir packages/registry/src

# Needs Docker: the tests start their own PostgreSQL.
test:
	uv run pytest

audit:
	# --skip-editable: our own workspace packages are not on PyPI
	uv run pip-audit --skip-editable

# Hosts and URLs belong in configuration, never in code (ADR-0003, ADR-0004).
# Docs are excluded: their footnotes link to official documentation. So is the folder with files
# copied from other projects: their licence comments contain hosts.
VENDOR = packages/registry/src/htec_ai_registry/portal/static/vendor/
check-hosts:
	@if grep -rn -E "github\.com|bitbucket\.org|pypi\.org" packages/ | grep -v "^$(VENDOR)"; then \
		echo "error: hard-coded host found in packages/ (move it to configuration)"; exit 1; \
	else echo "check-hosts: ok"; fi

# The CLI installed on laptops must not pull in server dependencies (ADR-0004).
check-cli-deps:
	@if uv tree --package htec-ai --frozen --no-dev | grep -i -E "htec-ai-registry|fastapi|starlette|uvicorn|jinja2|sqlalchemy|alembic|psycopg"; then \
		echo "error: the htec-ai CLI depends on server packages"; exit 1; \
	else echo "check-cli-deps: ok"; fi

ci: install lint test audit check-hosts check-cli-deps
