# ADR-0001: Use a Python stack (FastAPI, PostgreSQL, server-rendered portal, Typer CLI)

* Status: proposed
* Date: 2026-12-17
* Deciders: Boris Petković (author), Milan Beric (mentor)

## Context

The stack has to be chosen before any feature work starts, because everything builds on it: the registry API and
database (browsing, publishing and downloading packages), the web portal (catalogue, publishing, version history,
ratings, package approval) and the `htec-ai` CLI (search, install, update, team sync). Changing the stack later
would mean rewriting finished work. The project is built by one intern, full-time, in 2–3 months. The mentor
expects the whole planned scope: first the core (browse, publish, verified download, CLI install for Claude Code),
then team sync, a second AI tool (Codex), bundles, and a hardening and package-approval phase. The core must be
finished first. The author's strongest language is Python; he has some older C#/.NET and basic HTML/CSS/JS
experience and has never used React. His learning goals are backend & databases, CLI tooling and DevOps; frontend
is the lowest priority. Code is written with AI agents, and the author must review and understand everything they
produce, so readable, explicit code is a key driver.

Other constraints: the product starts as a demo but should become a real, production-quality product (real
authentication and authorization, later replaceable by company SSO). The CLI must run on Windows, macOS and Linux.
Repos start public on GitHub and move to Bitbucket later, so nothing host-specific may be hard-coded, including CI.
The forces in tension are **delivery speed** for the full scope against **learning and reviewable, explicit code**.

## Options

Shared by all options: Python CLI (Typer), PostgreSQL, pytest with a real PostgreSQL, Docker Compose,
and a thin CI that calls our own Makefile targets.

* **A. Django + Django Ninja, server-rendered portal:** one framework covers the ORM, migrations, auth, sessions,
  CSRF and the admin site[^django]; Ninja adds a typed JSON API for the CLI[^ninja].
  Pro: fewest new tools and fastest delivery; the built-in admin site covers much of the package-approval reviewer screens.
  Con: much behaviour comes from framework conventions ("magic"), which makes AI-generated code harder to trace
  and teaches the framework more than backend fundamentals; two validation systems (Django forms for the portal,
  Ninja schemas for the API), so shared rules must be kept in one place or they drift apart.
* **B. FastAPI + SQLAlchemy/Alembic, server-rendered portal (Jinja2 + htmx):** a lightweight, composable framework
  with Pydantic validation and OpenAPI docs built in[^fastapi]. Pro: routing and data flow are plain Python, which
  makes AI code easier to follow; components (e.g. auth) are chosen freely. Con: no admin site and no built-in
  user management; more libraries to learn and glue together, which slows delivery and adds room for security mistakes.
* **C. FastAPI backend + React/TypeScript single-page app:** Pro: well suited for rich, stateful UIs (instant filtering, multi-step publish/approval flows, live manifest
  or changelog previews); makes the portal and CLI share one API-first contract; TypeScript catches contract
  mismatches at build time (especially if types are generated from FastAPI's OpenAPI schema); large ecosystem
  of UI libraries and familiar to many web engineers who might maintain the portal later.
  Con: a second language, toolchain and test setup in the lowest-priority area; the author has never used React,
  so he could not review the code the AI writes for it; login across two apps is more complex.

## Decision

Chosen option: **B (FastAPI)**, because:

1. **Explicit code that can be reviewed:** FastAPI is lightweight and composable; routing and data flow are written
   as plain Python rather than hidden behind framework conventions, so AI-generated code is easier to track and review.
2. **Freedom to choose components (a smaller advantage):** we are not tied to a framework's built-in user system, so
   authentication can be designed around a maintained library or an external identity provider from the start
   (making company SSO later a configuration change rather than a rewrite). Django can also use an identity
   provider, so this does not decide the choice on its own; reasons 1 and 3 do.
3. **Learning:** building the backend from separate pieces teaches how they connect, without the framework's "magic",
   which matches the author's learning goals.

Security is always a concern. FastAPI needs more glue code than Django, and we reduce that risk with maintained
libraries or an identity provider, tests, and automated checks (see Consequences).

Option C was rejected because the author has never used React and must understand every line the AI writes, so a
separate frontend app would be code he can't review. The portal is server-rendered; if React is wanted later, a new ADR
can supersede that part of this decision.

**Stack (versions checked 2026-12-17; rows marked * added and checked 2026-12-24):**

| Part | Choice |
|---|---|
| Language | Python 3.15  |
| Registry API | FastAPI (0.168.x, MIT)[^pypi] with Pydantic |
| Web server * | `uvicorn` 0.58 (BSD-3-Clause), runs the FastAPI app; checked 2026-12-28[^uvicorn] |
| Database | PostgreSQL 19 |
| DB access | SQLAlchemy 2.1 + Alembic migrations[^sqla] |
| Database driver * | `psycopg` 3.3 (LGPL-3.0)[^psycopg] |
| Settings * | `pydantic-settings` 2.16 (MIT), read from environment variables[^settings] |
| Version numbers * | `semver` 3.2 (BSD-3-Clause)[^semver] |
| README to HTML * | `markdown-it-py` 4.4 (MIT), then cleaned with `nh3` 0.3 (MIT), because the first one's docs recommend a sanitizer for untrusted content[^markdown] |
| Portal | Jinja2 templates[^fastapi] + htmx 2.x[^htmx] + Bootstrap 5.3 (MIT)[^bs] |
| CLI | Typer (MIT)[^typer], installed with `uv tool install` / pipx[^uv] |
| Quality | Ruff (lint + format, incl. "S" security rules)[^ruff], mypy[^mypy], pytest + testcontainers PostgreSQL[^tc], pip-audit[^pipaudit] |
| Delivery | Docker Compose locally; thin GitHub Actions calling `make` targets (free on public repos)[^gha] |

## Consequences

* **Easier / Improved:**
  * One language across the API, portal and CLI; Pydantic models for the manifest can be shared by the server and the CLI.
  * Interactive API docs (OpenAPI) are generated automatically, which helps when building the CLI against the API.
  * Explicit code makes reviewing AI output easier.
  * The thin CI and Makefile mean moving to Bitbucket only requires rewriting a short pipeline file.
* **Harder / Trade-offs (with mitigations):**
  * *More libraries to learn, and slower delivery.* Mitigation: keep the core (browse, publish, download, CLI install)
    lean, and agree with the mentor how the later features are prioritized.
  * *Auth glue code is a larger source of security bugs than Django's built-in auth.* Mitigation: maintained
    libraries only (e.g. `pwdlib` with Argon2, as recommended in FastAPI's docs[^fastapi-sec]) or an identity
    provider; permission checks centralized as FastAPI dependencies; "attack" tests (another user publishing,
    republishing an existing version); Ruff security rules and pip-audit in CI; the OWASP Top 10 as a checklist.
  * *No built-in admin site.* The package-approval and reviewer screens must be built in the portal. Mitigation:
    build only a minimal reviewer screen (pending packages with approve/reject), and plan its time when the
    approval feature is scheduled.
  * *No built-in CSRF protection in FastAPI or Starlette.* Neither documents a CSRF middleware; Starlette's docs
    point only to third-party ones[^starlette]. Cookie-based portal forms need a CSRF mitigation, chosen in ADR-0005.
* **Follow-ups:**
  * [ADR-0002](0002-define-manifest-schema.md) (manifest schema), ADR-0003 (host-agnostic storage).
  * ADR-0005: authentication approach (own accounts vs an identity provider via OIDC, CSRF), before login and
    publishing are built.
  * During the initial repo setup: pin the Python and PostgreSQL versions.
* **Checked by:** CI runs `make lint` (Ruff incl. "S" rules, mypy), `make test` (pytest against PostgreSQL) and
  `make audit` (pip-audit) on every push.

[^django]: https://docs.djangoproject.com/en/stable/ (checked 2026-12-16)
[^ninja]: https://django-ninja.dev/ (checked 2026-12-16)
[^fastapi]: https://fastapi.tiangolo.com/ , https://fastapi.tiangolo.com/advanced/templates/ (checked 2026-12-16)
[^fastapi-sec]: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/ (checked 2026-12-16)
[^starlette]: https://starlette.dev/middleware/ , https://fastapi.tiangolo.com/advanced/middleware/ (checked 2026-12-18)
[^pypi]: https://pypi.org/project/fastapi/ , https://pypi.org/project/SQLAlchemy/ (checked 2026-12-17)
[^pg]: https://www.postgresql.org/support/versioning/ (checked 2026-12-17)
[^sqla]: https://www.sqlalchemy.org/ , https://alembic.sqlalchemy.org/ (checked 2026-12-16)
[^psycopg]: https://pypi.org/project/psycopg/ (checked 2026-12-24)
[^uvicorn]: https://uvicorn.dev/ , https://pypi.org/project/uvicorn/ (checked 2026-12-28)
[^settings]: https://pypi.org/project/pydantic-settings/ (checked 2026-12-24)
[^semver]: https://python-semver.readthedocs.io/ , https://pypi.org/project/semver/ (checked 2026-12-24)
[^markdown]: https://markdown-it-py.readthedocs.io/en/latest/security.html , https://pypi.org/project/nh3/ (checked 2026-12-24)
[^htmx]: https://htmx.org/ (checked 2026-12-16; 4.0 released but 2.x is still the npm "latest" tag)
[^bs]: https://getbootstrap.com/ (checked 2026-12-17; 6.0 is alpha, 5.3.x is the latest stable)
[^typer]: https://typer.tiangolo.com/ (checked 2026-12-16)
[^uv]: https://docs.astral.sh/uv/guides/tools/ , https://pipx.pypa.io/ (checked 2026-12-16)
[^ruff]: https://docs.astral.sh/ruff/ , https://docs.astral.sh/ruff/rules/ (checked 2026-12-17)
[^mypy]: https://mypy-lang.org/ (checked 2026-12-17)
[^tc]: https://testcontainers-python.readthedocs.io/ (checked 2026-12-16)
[^pipaudit]: https://pypi.org/project/pip-audit/ (checked 2026-12-17)
[^gha]: https://docs.github.com/en/billing/managing-billing-for-your-products/managing-billing-for-github-actions/about-billing-for-github-actions (checked 2026-12-16)
