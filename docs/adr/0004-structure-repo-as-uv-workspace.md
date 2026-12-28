# ADR-0004: Structure the repo as a uv workspace and publish the CLI to a configurable package index

* Status: proposed
* Date: 2026-12-22
* Deciders: Boris Petković (author), Milan Beric (mentor)

## Context

The repo holds three parts with different consumers. The **manifest model** is the Pydantic model from
[ADR-0002](0002-define-manifest-schema.md), used by both other parts so they always apply the same rules. The
**registry** (API and portal, with FastAPI, SQLAlchemy and a PostgreSQL driver, [ADR-0001](0001-choose-tech-stack.md))
runs on a server as a Docker image built from the repo. The **CLI** (`htec-ai`) is installed by engineers on their
own laptops with `uv tool install`. Laptops must not receive the server's dependencies, and the CLI must reuse the
same manifest model. Because the registry's image is built from the repo, it gets the manifest model directly. The
CLI is installed without the repo, so it must get the manifest model from somewhere it can be downloaded. Everything
is public for now; the repos move to internal hosting later, so nothing host-specific may be hard-coded.

## Options

**Shared by both options:** one repo; code for the three parts in separate folders; one Python version; the CLI on
a laptop installs no server dependencies; CI calls `make` targets.

* **A. One Python package with an optional `[server]` extra:** an extra is a named group of optional dependencies,
  installed only when asked for (`htec-hub[server]`). Pro: one `pyproject.toml`, one thing to build; the CLI can be
  installed straight from a git URL. Con: the boundary is only a convention (a test must stop the CLI from importing
  registry code); the CLI's installed package also contains the unused server code.
* **B. A uv workspace with three packages** (`packages/manifest`, `packages/registry`, `packages/cli`): a workspace
  is several packages in one repo sharing one lockfile[^uv-ws]. Pro: each package declares its own dependencies, so
  the boundaries are enforced by the packaging itself; the structure matches the two separate deliverables (server
  image, CLI). Con: the CLI depends on the sibling `manifest` package, and installing one workspace member from a git
  URL is not documented to resolve its sibling[^uv-tools], so the CLI and the manifest package must be published to a
  package index.

## Decision

Chosen option: **B (uv workspace)**, because the server and the CLI are separate deliverables with different
consumers and dependencies. Separate packages are the standard structure for that, and the boundaries are enforced
rather than remembered.

Details decided with it:

* **Distribution:** CI builds wheels (built, installable Python packages) for `manifest` and `cli` and publishes
  them to a public package index. Everything in the repo is public, so a public index is acceptable for now.
* **The index is configuration:** the publish URL and token live only in CI configuration and secrets (`uv publish`
  takes the target from an index's `publish-url` and the token from `UV_PUBLISH_TOKEN`[^uv-publish]); users set the
  index in their uv configuration. Moving to an internal index changes configuration, not code.
* The registry is not published: its Docker image is built from the workspace.

## Consequences

* **Easier / Improved:**
  * Laptops get only the CLI and the manifest package; the boundary between CLI and registry can't be crossed by an
    accidental import, because the CLI doesn't depend on the registry.
  * The registry image and the CLI can be released on their own schedules.
* **Harder / Trade-offs:**
  * Publishing is extra work: a CI step, an index account and a token, and the published names are permanent.
  * A change to the manifest model needs two releases in order: first the `manifest` package, then a `cli` release
    that requires the new version. CI should publish both from one tagged commit, so they can't get out of step.
  * Going private later needs an internal index (the company's own, a static page of wheels on an internal server,
    or an index endpoint served by the registry) and a credential on every laptop (uv reads index credentials from
    environment variables, netrc or a keyring[^uv-index]); users change their index configuration once.
  * The internal index must take priority over public ones, so nobody can upload a same-named package to a public
    index and get it installed instead ("dependency confusion"). By default uv "will stop at the first index on
    which a given package is available"[^uv-index].
* **Follow-ups:**
  * Which public index (PyPI, or TestPyPI while the project is a demo) and the package names; to agree with the mentor.
  * Whether the company already has an internal Python package index.
  * Before relying on it: test that `uv tool install` reads the index from the user's uv configuration.
* **Checked by:**
  * `make check-cli-deps` (run in CI) fails if the CLI's locked dependency tree (`uv tree --package htec-ai`)
    contains the registry or a server package (FastAPI, Starlette, SQLAlchemy, Alembic, psycopg).
  * `make check-hosts` (run in CI) fails if a git host or package index host appears in package code.

[^uv-ws]: https://docs.astral.sh/uv/concepts/projects/workspaces/ ("the workspace shares a single lockfile"; checked 2026-12-22, uv 0.14)
[^uv-tools]: https://docs.astral.sh/uv/concepts/tools/ , https://docs.astral.sh/uv/guides/tools/ (no documented subdirectory or workspace-sibling install; checked 2026-12-22)
[^uv-publish]: https://docs.astral.sh/uv/guides/package/#publishing-your-package (checked 2026-12-22)
[^uv-index]: https://docs.astral.sh/uv/concepts/indexes/ (checked 2026-12-22)
