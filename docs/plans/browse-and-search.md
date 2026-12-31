# Plan: browse and search the catalogue

The first real feature: a visitor can explore the package catalogue in the portal and through the API. The content is
seeded by hand, because publishing comes later.

**Done when:** you can find any seeded package by name or tag and open its detail page.

## How to use this file

1. Find the first PR in the progress table that isn't `merged`, then its first unticked task.
2. Read the spec, ADRs and domain-model rules listed under "Read first".
3. Follow "How each PR runs".
4. In the same PR as the work, tick the boxes, and update the progress table and the "Next task" line in `CLAUDE.md`.

ADRs and approved specs win if they disagree with this file. If a task turns out to be wrong, change it here and say why
in the PR.

## Progress

| PR | Branch | What | Status | GitHub PR |
|---|---|---|---|---|
| 0 | `docs/browse-specs` | This plan, two specs, ADR-0006 | merged | #4 |
| 1 | `feat/manifest-model` | Manifest validation | merged | #5 |
| 2 | `feat/registry-models` | Database tables and migrations | merged | #6 |
| 3a | `feat/local-storage` | Local storage and version service | merged | #7 |
| 3b | `feat/seed-packages` | Seed command and first packages | merged | #8 |
| 4a | `feat/list-packages-api` | Catalogue list in the API | merged | #9 |
| 4b | `feat/list-packages-portal` | Catalogue list in the portal | merged | #10 |
| 5a | `feat/more-seed-packages` | The other seven seed packages | merged | #11 |
| 5b | `feat/search-packages-api` | Search and filters in the API | merged | #12 |
| 5c | `feat/search-packages-portal` | Search box, tabs, tag links, htmx | merged | #13 |
| 6a | `feat/package-detail-api` | Package detail in the API | merged | #14 |
| 6b | `feat/package-detail-portal` | Detail page, links from the cards, 404 page | merged | #15 |
| 6c | `feat/database-down-page` | Answers when the database or server is down | merged | #16 |
| 7a | `feat/read-readme` | README from the archive, as plain text | in progress | |
| 7b | `feat/render-readme` | README as safe HTML | todo | |
| 7c | `docs/finish-browse` | Final check, close the milestone | todo | |

Status is `todo`, `in progress` or `merged`. A PR can't record its own merge, so the next PR sets it to `merged`.

PRs run in this order, one at a time. PRs 1 to 3 show nothing in the browser: that is the cost of a real schema and real
archives. PR 4a is the first demo, and PR 4b the first page.

## Scope

**In:** tables and migrations, about 10 seeded packages, read API (list, pages, search, filters, detail), portal
(catalogue, tabs, detail page with README), empty, loading and error states.

**Out:** login, publishing, the git storage repo, the download endpoint, version history, CLI commands, a Docker image
of the app. Put new ideas here instead of adding them to a PR.

**Later: better search.** Look at search again once real packages are published, in its own PR, because it changes R4 and
R6 of the spec:

1. Ranking: matches in the name first, then in tags, then in the description.
2. At about 10,000 packages, or when a search takes over 200 ms: a `tsvector` column on `versions`, filled when a version
   is published, with a GIN index. It matches from the start of a word, so `ai` no longer finds "maintain", but `sql` no
   longer finds "postgresql". `c++` needs special handling, because PostgreSQL reads it as `c`.

Measured on 2026-12-29 with made-up packages, for the total and one page: searching one word takes about 65 ms with 10,000
packages and about 1 s with 100,000. Every word adds time: with 10,000 packages, 3 words take about 140 ms and 50 words
about 2 s. The 100 characters allow 50 words and searching needs no login, so before there are thousands of packages,
consider a limit on the number of words. That changes the spec.

**Later: a page for unexpected errors.** A bug in our code gives a plain "Internal Server Error" (status 500) without
details, and with htmx a click then does nothing. The specs don't cover this case.

**Later: several tags at once.** Clicking a second tag adds it instead of replacing the first (`?tag=cpp&tag=git`), and a
package must have all of them. In its own PR, once packages have enough tags to make it useful. It changes the inputs and
R5 of the spec. Links with one tag keep working.

**Later: faster READMEs, before others can publish.** Every page view renders the README again. A normal one of 200 KB
takes about 0.6 s, and the slowest hostile one we tried 3.7 s (2026-12-30). Keep the HTML in memory per version, because
versions never change, or lower the size limit, which changes the spec. Publishing also sets the final limit for the
unpacked size; the 10 MB of PR 7a is a first value.

**Later: check the README when publishing.** Refuse a version whose README is over 200 KB or isn't UTF-8, and tell the
author why. Otherwise it shows "README unavailable" forever, because published versions can't change. Put this in the
publishing spec.

**Later: a `Content-Security-Policy` header.** The browser itself then refuses scripts and images from other sites: a third
layer after PR 7b. It isn't in the original scope, so ask the mentor.

## Decisions

Chosen by the author on 2026-12-24:

| Topic | Choice | Why this was preferred |
|---|---|---|
| URLs | JSON at `/api/v1/packages/@ns/name`, web pages at `/packages/@ns/name` | No clash between page and API, and a later API version can run next to the first for older CLIs. Recorded in ADR-0006 |
| Search | Name, description and tags; every word must be contained; ignores upper/lower case | Predictable, and finds partial words |
| Tabs | All, plus one for each of the six package types | Every type can be browsed |
| Pages | Page numbers, 20 per page, total count in the response | Simple, linkable, works without JavaScript |

Libraries (versions and docs checked 2026-12-24):

| Need | Use | Notes |
|---|---|---|
| Semantic versions | `semver` 3.2 (BSD-3-Clause) | `semantic-version` was rejected: no release since 2022 |
| PostgreSQL driver | `psycopg[binary]` 3.3 (LGPL-3.0) | Has Python 3.15 wheels for Linux and Windows |
| README to HTML | `markdown-it-py` 4.4, then `nh3` 0.3 (MIT) | The markdown-it-py docs say its default settings aren't safe for user content, so `nh3` cleans the HTML with an allowlist |
| Web server | `uvicorn` 0.58 (BSD-3-Clause) | Runs the app; checked 2026-12-28 |
| Settings | `pydantic-settings` 2.16 (MIT) | Reads environment variables, so hosts and URLs stay out of the code |
| Database | SQLAlchemy 2.1, Alembic 1.20, `postgres:19.0` image | From ADR-0001 |
| Database tests | `testcontainers` 4.16 (Apache-2.0) | From ADR-0001 |
| Portal | Jinja2 3.1, Bootstrap 5.3.9, htmx 2.0.11 | From ADR-0001. The CSS and JS files are copied into the repo, so pages load nothing from other sites |

**Sync, not async:** routes are normal `def` functions with sync SQLAlchemy. FastAPI runs them in a threadpool, and the
code is easier to read.

## How each PR runs

1. The author creates the branch: `git checkout main && git pull && git checkout -b <branch>`.
2. Use the `testing` skill. Rules get failing tests first, then one pause while the author checks the test table, then
   the code. Routes, templates and seed content are tested afterwards, in the same PR.
3. Try it by hand ("Try it" below), then run `make ci`.
4. Commit after each step, not once at the end (see "Small commits" in `CLAUDE.md`). The author commits: AI assistants
   never run `git add`, `git commit` or `git push` here.
5. Use the `review-pr` skill. The author chooses which findings to fix.
6. Open the PR, wait for green CI, and merge with a merge commit.

Keep each PR under about 400 changed lines, not counting `uv.lock` and `static/vendor/`. If PR 2 or 3 goes over, split
it: settings and Compose from the models, or storage from the seed command.

## Shared shapes (draft until the specs are approved)

Later PRs build on these, so change them here first.

Code layout in `packages/registry/src/htec_ai_registry/`:

| Path | Holds | Added in |
|---|---|---|
| `config.py` | Settings from the environment | PR 2 |
| `db.py`, `models.py`, `migrations/` | Engine and sessions, tables, Alembic migrations | PR 2 |
| `storage.py` | `Storage` interface and `LocalStorage` | PR 3a |
| `services/` | Business logic as plain functions; no HTTP and no HTML | PR 3a |
| `seed.py` | The seed command | PR 3b |
| `dependencies.py` | What routes ask FastAPI for, e.g. a database session or a checked page number | PR 4a |
| `api/` | JSON routes under `/api/v1` | PR 4a |
| `portal/` | Page routes, `templates/`, `static/` | PR 4b |

`create_app()` in `app.py` stays the only entry point and keeps `/health`. The API and the portal call the same service
functions, for example:

```text
list_packages(session, *, q=None, type=None, tag=None, page=1, per_page=20)
get_package(session, *, namespace, name)
```

List response:

```json
{
  "items": [
    {
      "name": "@embedded/cpp-code-review",
      "type": "skill",
      "description": "C++ code review workflow",
      "tags": ["cpp", "code-review"],
      "targets": ["claude", "codex"],
      "latest_version": "1.10.0"
    }
  ],
  "total": 10,
  "page": 1,
  "per_page": 20
}
```

Detail response, with the fields of a list item and three more (names approved on 2026-12-30):

```json
{
  "name": "@embedded/cpp-code-review",
  "type": "skill",
  "description": "C++ code review workflow",
  "tags": ["cpp", "code-review"],
  "targets": ["claude", "codex"],
  "latest_version": "1.10.0",
  "published_at": "2026-12-30T09:03:57Z",
  "author": {"handle": "marko", "display_name": "Marko"},
  "dependencies": [{"name": "@embedded/cpp-coding-guidelines", "range": ">=1.0.0, <2.0.0"}]
}
```

It's `range` and not `version` as in the manifest, because `version` would look like one exact version.

The seed packages are listed in [`docs/specs/browse-packages.md`](../specs/browse-packages.md). Load a package after the
ones it depends on, because a dependency must already exist.

## Tasks

### PR 0: specs and decisions (no code)

- [x] Save this plan and point `CLAUDE.md` to it.
- [x] `docs/specs/browse-packages.md` with the `spec-feature` skill (approved 2026-12-24). Its PR list is PRs 1 to 5.
- [x] `docs/specs/view-package.md` with the `spec-feature` skill (approved 2026-12-24). Its PR list is PRs 6 and 7.
- [x] ADR-0006 with the `htec-adr` skill: the API lives under `/api/v1`. It's hard to change once CLIs are installed and
  affects several parts, so it needs an ADR and not a line in a spec. The author gives the reasons.
- [x] ADR-0003 (still `proposed`): change the download path to `/api/v1/packages/...`.
- [x] ADR-0001 (still `proposed`): add the driver, semver and README libraries to the stack table.

The answers to the open questions are in the specs, under "Rules" and "Small decisions".

**Done when:** the author has approved both specs.
**Commit:** `docs: Add specs for browsing and viewing packages`

### PR 1: manifest validation (`feat/manifest-model`)

**Read first:** ADR-0002 (field table, "Checked by").

- [x] Add `semver` to `packages/manifest`.
- [x] `Manifest` and `Dependency` Pydantic models that refuse unknown fields and enforce every rule in the field table.
- [x] `parse_manifest(text)`, using a stricter `yaml.SafeLoader`: `yaml.safe_load` keeps the last of two duplicate keys,
  and aliases let a tiny file block the server. YAML that isn't a mapping gives a clear error.
- [x] Dependency range check: split on commas, then check each comparator.

**Tests first:** each item in ADR-0002's "Checked by" list, except the archive ones, which belong to publishing. Use the
"Invalid manifests" pattern in the `testing` skill: change one field of a valid manifest and check which field was
refused.

**Try it:** parse the example manifest from ADR-0002, then break one field and read the error.
**Done when:** the example is accepted, and each broken variant is refused with the right field named.
**Commit:** `feat(manifest): Add manifest v1 validation`

### PR 2: database tables and migrations (`feat/registry-models`)

**Read first:** the entity diagram and "Rules the diagram can't show" in the domain model; section 9 of the `testing`
skill.

- [x] `compose.yaml` with `postgres:19.0`, on host port 5433.
- [x] `config.py`, `.env.example`, and `!.env.example` in `.gitignore`.
- [x] `db.py` and `models.py`: `users`, `groups`, `memberships`, `packages`, `versions`, `dependencies`. Name every
  constraint. `CHECK` rules limit `groups.kind` and `packages.type` to the known values.
- [x] Alembic with the first migration. Read it line by line, because autogenerate doesn't detect everything.
- [x] `packages/registry/tests/conftest.py`: one PostgreSQL container per test run, tables created by the migrations,
  rollback after each test.
- [x] Makefile: `db` and `migrate` targets; add `psycopg` and `alembic` to the `check-cli-deps` pattern.
- [x] README: how to start the database, and that `make test` now needs Docker.

**Tests:** a duplicate handle, namespace, package in one group, and version of one package are each refused; the same
package name in two groups is accepted; a dependency on a missing package, an unknown group kind and an unknown package
type are refused; a duplicate membership and a duplicate dependency of one version are refused; an invalid database URL
doesn't show its password; migrations run up and down; models and migrations match.

**Try it:** `make db migrate`, then list the tables with `psql` inside the container.
**Done when:** the tables exist locally, and CI passes with a real PostgreSQL.
**Commit:** `feat(registry): Add database models and first migration`

### PR 3a: local storage and version service (`feat/local-storage`)

PR 3 was split, because together the parts would be far over 400 lines.

**Read first:** ADR-0003 (the `Storage` interface and storage key); "Latest version", "Type is fixed" and "Dependencies
must exist" in the domain model.

- [x] ADR-0002 (still `proposed`): the archive always contains `manifest.yaml`, which `files` needn't list.
- [x] `HTEC_AI_STORAGE_DIR` setting, required: a silent default could put archives in a folder that gets wiped.
- [x] `storage.py`: the interface with `put`, `get` and `exists`, and `LocalStorage`. Needed now because the domain model
  says the README is read from the stored archive.
- [x] `services/publishing.py`: `build_archive` validates a package folder and builds the `.tar.gz`; `add_version` computes
  the SHA-256, inserts the rows, updates `latest_version_id`, stores the archive and commits, in that order. Publishing
  will add permissions, the lock and git later; don't build those now.

**Tests first:** `put` on an existing key fails and leaves the bytes unchanged; a key can't point outside the storage
folder; 1.10.0 is newer than 1.9.0; a pre-release is never the latest; the stored checksum equals the one `hashlib` gives
for the stored file; a refused or failed version leaves no row; after a failed commit, the same bytes can be added again
and different bytes are refused; the same folder always gives the same archive bytes.

**Try it:** nothing to see yet; the tests are the check. PR 3b uses this code.
**Done when:** a version can be added to the database and the storage folder in one call.
**Commit:** `feat(registry): Add storage and version service`

### PR 3b: seed command (`feat/seed-packages`)

**Read first:** "Seed packages" in `docs/specs/browse-packages.md`; AC9 in `docs/specs/view-package.md`.

- [x] The first three seed packages, in `packages/registry/seed/<namespace>/<name>/<version>/`. Outside `src/`, so they
  aren't part of the wheel.
- [x] `seed.py` and `make seed`: synthetic users, groups and memberships, then the package folders.
- [x] A version that is already there with the same content is skipped. Changed content or a missing archive is refused
  with a message that says how to reset.
- [x] README: the seed command.

**Tests:** seeding twice adds nothing; changed content of an existing version is refused.

**Try it:** run `make seed` twice, then look at the rows and the storage folder.
**Done when:** there are three packages after both runs, and the archives are on disk.
**Commit:** `feat(registry): Add seed command and packages`

### PR 4a: catalogue list in the API (`feat/list-packages-api`)

PR 4 was split, because together the parts would be over 400 lines.

**Read first:** `docs/specs/browse-packages.md`, ADR-0006.

One commit per box:

- [x] `docs: Split catalogue list into small commits`: this plan, and the commit rule in `CLAUDE.md`.
- [x] `feat(registry): Add list_packages service`: `services/catalogue.py`, one page of results and the total count.
- [x] `feat(registry): Connect the app to the database`: one session per request, `uvicorn`, and `make dev` on port 8001.
  `/health` keeps working without a database.
- [x] `feat(registry): Add package list endpoint`: `GET /api/v1/packages` with `page` and `per_page` (at most 100), and
  how to start the app in the README.

**Tests first (service):** AC2 to AC6: the latest version is shown and not the pre-release; a package with only
pre-releases is neither listed nor counted; the order is fixed; page 2 continues where page 1 stopped; the total counts all
results; a page past the end is empty.
**Tests after (endpoint):** AC1 with the first three seed packages; the response fields; AC7 without `type`; an empty value
counts as not given.

**Try it:** `make dev`, then `curl "http://localhost:8001/api/v1/packages?per_page=2&page=2"`.
**Done when:** the API returns the seeded packages page by page.

### PR 4b: catalogue list in the portal (`feat/list-packages-portal`)

**Read first:** `docs/specs/browse-packages.md`.

One commit per box:

- [x] `chore(registry): Add Bootstrap CSS`: in `static/vendor/`, with its version and licence noted. Exclude only that
  folder in `make check-hosts`.
- [x] `feat(registry): Show packages on the home page`: base layout, a card per package with a type badge, and the message
  for an empty catalogue.
- [x] `feat(registry): Add page links`: also a link to the first page when the page is past the end.
- [x] `feat(registry): Add portal error page`: invalid input gives a page with status 422 and a link to the catalogue. The
  API keeps its JSON errors.
- [x] `docs: Finish the catalogue list`: check that a built wheel contains the templates and static files.

**Tests:** the page and the API show the same packages; a description containing HTML is shown as text (AC8); an empty
catalogue shows its message; the page links; AC7 in the portal, without `type`.

**Try it:** `make dev`, open the home page, then add `?per_page=2&page=2`, `?page=99` and `?page=0`.
**Done when:** the browser and the API show the same seeded packages.

### PR 5a: the other seed packages (`feat/more-seed-packages`)

PR 5 was split, because together the parts would be over 400 lines. The seed packages come first, because the search
criteria assume all ten.

**Read first:** "Seed packages" in `docs/specs/browse-packages.md`.

One commit per box:

- [x] `docs: Split search into three PRs`: this plan, and two changes in the spec: a null character in `tag` gives 422,
  and what is replaced without a reload.
- [x] `feat(registry): Add the other seed packages`: seven packages, and the teams `platform` and `web`. Update the tests
  that expect three packages.

**Tests:** AC1 with all ten packages; AC5.

**Try it:** run `make seed` twice, then open the home page.
**Done when:** the browser and the API show all ten packages, and the second run adds nothing.

### PR 5b: search in the API (`feat/search-packages-api`)

**Read first:** R4 to R6 in `docs/specs/browse-packages.md`.

One commit per box:

- [x] `feat(registry): Search packages by text`: `q` in the service. Every word must appear in the full name, the
  description or a tag.
- [x] `feat(registry): Add package filters`: `type` and `tag` in the service.
- [x] `feat(registry): Add search inputs to the API`: checked inputs in `dependencies.py`, used by the endpoint.

**Tests first (service):** AC9 to AC14: finds by name, description and tag; ignores upper/lower case; `%` and `_` are
searched as plain text; filters combine; a tag matches only as a whole.
**Tests after (endpoint):** the API side of AC7 for `type` and of AC15; a null character in `tag`; an empty value counts
as not given.

**Try it:** `curl "http://localhost:8001/api/v1/packages?q=cpp&type=skill"`.
**Done when:** the API finds every seeded package by name and by tag.

### PR 5c: search in the portal (`feat/search-packages-portal`)

**Read first:** R7 to R9 in `docs/specs/browse-packages.md`.

One commit per box:

- [x] `feat(registry): Add search box`: a plain form that searches on Enter or the button, not while typing. It keeps the
  other filters and goes back to page 1.
- [x] `feat(registry): Add package type tabs`: All and the six types. A tab keeps the other filters and goes back to
  page 1.
- [x] `feat(registry): Add tag links`: a tag on a card filters by it, and the active tag can be removed.
- [x] `chore(registry): Add htmx`: in `static/vendor/`, with its version and licence noted. Moved here from PR 4, which
  doesn't use it.
- [x] `feat(registry): Update results without reload`: htmx attributes and settings, and the loading indicator. The server
  always sends the whole page and htmx takes its part, so there are no extra routes.

**Tests:** AC7 for `type`, and AC15 to AC18, in the portal; every manifest type has a tab; search text containing HTML is
shown as text; the page and the API show the same packages for the same filters.

**Try it:** search `cpp`, click a tag, change tabs, press Back, then repeat with JavaScript turned off (AC19). Slow down the
network in the browser's developer tools to see the loading indicator (AC20).
**Done when:** every seeded package can be found by name and by tag in the browser.

### PR 6a: package detail in the API (`feat/package-detail-api`)

PR 6 was split, because together the parts would be far over 400 lines.

**Read first:** `docs/specs/view-package.md`, ADR-0006.

One commit per box:

- [x] `docs: Split package detail into three PRs`: this plan, and the "Next task" line in `CLAUDE.md`.
- [x] `feat(registry): Find a package by name`: `get_package` in the catalogue service, with the latest version and its
  author. It gives `None` for an unknown package, one with only pre-releases, or a name that breaks the naming rules. Export
  the manifest's `PackageName` rule and use it for that check.
- [x] `feat(registry): Read package dependencies`: one more query, in a fixed order. It marks dependencies that have only
  pre-releases, because they have no page to link to.
- [x] `feat(registry): Add package detail endpoint`: `GET /api/v1/packages/{namespace}/{name}`, and 404 in JSON. The mark
  for pre-releases stays out of the response: adding a field later is safe, removing one isn't.

**Tests first (service):** AC2 to AC4 and AC7: shows the latest version and not the pre-release; `@ana/git-helpers` and
`@marko/git-helpers` aren't mixed up; dependencies with their ranges; each kind of bad name gives `None`.
**Tests after (endpoint):** the exact response fields; AC5, no email address; 404 for an unknown package and for a null
character.

**Try it:** `curl http://localhost:8001/api/v1/packages/@embedded/cpp-code-review`, then the same without the `@`.
**Done when:** the API returns the details of every seeded package.

### PR 6b: package detail in the portal (`feat/package-detail-portal`)

**Read first:** `docs/specs/view-package.md`.

One commit per box:

- [x] `test(registry): Read card names in one place`: a test helper that reads only the title of each card. Once cards have
  links, every name is on the page twice, which breaks 11 tests.
- [x] `feat(registry): Add page for unknown addresses`: every 404 in the portal gives the error page with a link to the
  catalogue. The API keeps its JSON errors.
- [x] `feat(registry): Add package detail page`: `/packages/{namespace}/{name}` with description, type, targets, tags,
  latest version, author and publish date (in UTC). Tags link to the catalogue.
- [x] `feat(registry): Show package dependencies`: each with its range and a link to its page. No link if it has only
  pre-releases.
- [x] `feat(registry): Link cards to the detail page`: with `hx-boost="false"`, see "Known traps".

**Tests:** AC1 to AC7 in the portal; a description containing HTML is shown as text; the API still answers an unknown
address with JSON.

**Try it:** click every catalogue card and the dependency of `@embedded/cpp-code-review`, then open
`/packages/@embedded/missing`.
**Done when:** every card opens the right detail page.

### PR 6c: database or server down (`feat/database-down-page`)

**Read first:** "Error cases" and AC8 in `docs/specs/view-package.md`.

One commit per box:

- [x] `feat(registry): Answer 503 without a database`: "try again later" as JSON in the API and as a page in the portal. The
  real error goes only to the server log. Stop waiting for a connection after 5 seconds, and let htmx show the 503 page.
- [x] `feat(registry): Handle an unreachable server`: a click does nothing when the server can't be reached. There is no
  answer then, so `responseHandling` in `base.html` can't help. A small `portal.js` opens the address normally on
  `htmx:sendError`, so the browser shows its own error.

**Tests:** AC8 for all four addresses, with no SQL, path, user name or password in the answer; `base.html` has the rule for
503; `portal.js` can be loaded.

**Try it:** `docker compose stop`, then reload a page and click a tab. Start the database again: the app recovers without a
restart. Then stop the app and click a tab.
**Done when:** a stopped database gives a readable error page, and no click does nothing when the server is gone.

### PR 7a: read the README (`feat/read-readme`)

PR 7 was split, because together the parts would be far over 400 lines. Plain text comes first: Jinja escapes it, so it's
safe without any cleaning. This review is then only about broken archives, and the one of PR 7b only about hostile HTML.

**Read first:** R5, R9, R10 and AC14 in `docs/specs/view-package.md`; "Archives" in
`.claude/skills/review-pr/references/security.md`.

One commit per box:

- [x] `docs: Split README into three PRs`: this plan, and the "Next task" line in `CLAUDE.md`.
- [x] `feat(registry): Read the README from an archive`: `read_readme` in `services/readme.py`, in memory and without
  unpacking to disk. At most 10 MB unpacked and 200,000 bytes of README. Only a regular file counts, because a link could
  point to another file. Every problem becomes one `ReadmeError`.
- [x] `feat(registry): Connect the app to the storage`: `StorageDep` in `dependencies.py`, like the database session.
- [x] `feat(registry): Show the README as plain text`: "README unavailable" if it can't be read, with the reason only in
  our log. `get_package` also gives the storage key, from the same query as the version, but the API doesn't send it.

**Tests first (service):** the text is returned, also with a BOM; 200,000 bytes work and 200,001 don't; refused are a
missing or damaged archive, one without a README, a README that isn't UTF-8 or is a link, and a small archive that unpacks
to over 10 MB.
**Tests after (page):** the README is that of the latest version; AC14 with the other details still visible; the storage
key is in neither the page nor the API; HTML in a README is shown as text.

**Try it:** `make dev` and open every seeded package. Move one archive out of `.local/storage`, reload, and move it back.
**Done when:** every seeded package shows its README text, and a missing archive hides nothing else.

### PR 7b: format the README (`feat/render-readme`)

The riskiest PR: a README is untrusted content shown in a visitor's browser. Two layers protect against it: the Markdown
library shows HTML in a README as text, and `nh3` then removes everything that isn't in an allowlist.

**Read first:** R6 to R8 and AC9 to AC13 in `docs/specs/view-package.md`; "Showing package content" in
`.claude/skills/review-pr/references/security.md`.

One commit per box:

- [ ] `feat(registry): Turn Markdown into safe HTML`: `render` and `clean` in `portal/markdown.py`. markdown-it-py with
  `html=False` and tables, then `nh3.clean` with `url_schemes` and `url_relative="deny"`, so only `http` and `https` links
  can be clicked. Add `nh3` to `make check-cli-deps`, but not `markdown-it-py`: the CLI already gets it through `typer`.
- [ ] `feat(registry): Replace README images with text`: a render rule that gives the escaped description.
- [ ] `feat(registry): Show the formatted README`: `| safe` in `package.html`, with the reason in a comment, and CSS for
  headings and tables.

**Tests first:** AC10 to AC13; headings, lists, tables, code blocks and emphasis are formatted; `clean` alone removes
scripts, images, forms, `onclick`, `hx-*`, `data-hx-*`, `class`, `id` and `title`.
**Tests after (page):** AC9; one hostile README through the whole page. Remove each layer once: a test must fail.

**Try it:** open each seeded package, then a test package with a hostile README. The Network tab of the browser shows no
request to another site.
**Done when:** AC9 to AC14 pass.

### PR 7c: finish browse and search (`docs/finish-browse`)

Separate, because the final check needs PR 7b on `main`. Run that check first; a bug found there gets its own `fix/` PR.

One commit per box:

- [ ] `docs(testing): Link to the real tests`: in the `testing` skill, replace the illustrative examples that now exist. The
  CLI install example and the git storage under "Not built yet" stay.
- [ ] `docs: Finish browse and search`: set both specs to `done`, and update the status in `CLAUDE.md` and `README.md`.

**Done when:** the final check below passes.

## Known traps

- **Empty values:** FastAPI answers 422 to `?page=`, but the spec says an empty value counts as not given. `PageParam` and
  `PerPageParam` in `dependencies.py` handle it; new inputs need the same.
- **Limits on optional inputs:** a length limit directly on `str | None` gives a server error for `?q=`, because the empty
  value has become `None`. Put the limit on the inner `str`.
- **htmx and error pages:** by default htmx ignores a response with status 4xx or 5xx, so the visitor sees nothing happen.
  Its `responseHandling` setting must show our error page.
- **htmx and 5xx answers (PR 6c):** add a rule for `503` only, not `5..`. An unexpected 500 has no page of ours, so htmx
  would find no `main` in it and empty the page. Tried in Chrome on 2026-12-30.
- **Namespace without `@` (PR 6a):** `removeprefix("@")` also accepts a namespace that has none, so
  `embedded/cpp-code-review` would be found instead of giving 404. Check the whole name first. This also stops null
  characters, which PostgreSQL refuses with an error.
- **A database that hangs (PR 6c):** a stopped database refuses at once, but `psycopg` waits up to 130 seconds for one that
  doesn't answer. Set `connect_timeout`. It covers only new connections: if the database freezes while the app has an open
  one, requests still hang (tried with `docker pause` on 2026-12-30). The spec asks only for a stopped database.
- **htmx loading indicator:** htmx itself adds the CSS that hides the indicator, so without JavaScript it would always be
  visible. Use our own CSS.
- **htmx and the detail page (PR 6b):** links from the cards need `hx-boost="false"`. Otherwise htmx looks for the catalogue
  on the detail page, where it doesn't exist.
- **Ports:** 5432 and 8000 are often taken by other local projects, so we use 5433 for the database and 8001 for the app.
- **`make check-hosts` and Bootstrap:** the licence comment in Bootstrap's CSS contains a git host, so CI fails unless
  `static/vendor/` is excluded.
- **`.env.example`:** `.gitignore` ignores `.env.*`, so the example file stays out of git unless it is allowed explicitly.
- **Circular foreign key:** `packages.latest_version_id` points at `versions`, and `versions.package_id` points back. The
  first one needs `use_alter=True` and a name, so that it is added after both tables exist. Autogenerate leaves this key
  out of the migration without an error, so it is written by hand. `alembic check` does notice it.
- **`CHECK` rules and primary keys:** autogenerate and `alembic check` don't notice when one changes. A new package type needs a
  hand-written migration; `test_accepts_every_manifest_type` fails until it exists.
- **`semver` ranges:** `Version.match()` takes one comparator, so `>=1.0.0, <2.0.0` must be split first.
- **Version order:** sort with `semver`, never as text: as text, `1.9.0` comes after `1.10.0`.
- **Archive bytes:** gzip stores the current time, so building an archive twice gives two checksums. Set the time to 0.
  The default compression level differs between Python versions too, so set it to 9.
- **Search text:** `%` and `_` are wildcards in SQL `LIKE`, so escape them.
- **Errors from damaged archives (PR 7a):** `gzip` and `tarfile` raise at least nine kinds, also `RecursionError`. Tried
  with about 400,000 damaged archives on 2026-12-30. Catch `Exception` around the reading, not a list.
- **BOM in a README (PR 7a):** some Windows editors write this invisible marker at the start, and then the first heading
  isn't recognised. Decode with `utf-8-sig`, which drops it.
- **`nh3` and `title` (PR 7b):** it keeps `title` attributes unless the allowed attributes contain `"*": set()`.
- **Two layers hide each other (PR 7b):** the Markdown library already stops hostile HTML, so tests stay green without `nh3`.
  Test `clean` directly too.
- **Seed content:** `make check-hosts` also scans the seed packages, so they can't mention a git host.

## Not checked yet

- That testcontainers works in the CI runner. PR 2's CI run will show it.

## Open questions for the mentor

- Is a tab for each of the six package types fine? The original scope lists four: skills, agents, workflows, templates.
- Is a driver under LGPL-3.0 (`psycopg`) acceptable, and is there a list of approved licences?
- For information: htmx arrives with search (PR 5c) and not with the catalogue list, because nothing uses it before that.
- Review of the domain model. If it changes after PR 2, we add a migration; there is no real data to lose.

## Final check

From a fresh clone of `main`, with Docker running. The clone needs its own database: `compose.yaml` has a fixed project
name, so it would share the one of your usual folder, and `make seed` would miss the archives. Run `docker compose stop` in
your usual folder, then `export COMPOSE_PROJECT_NAME=htec-check` in the terminal of the clone (not tried yet).

1. `cp .env.example .env`, then `make install db migrate seed dev`, and open `http://localhost:8001`.
2. Find each seeded package by name, then by tag, and open its detail page with README.
3. Click all seven tabs, search `zzz`, and open `/packages/@embedded/missing`.
4. Stop the database and reload: a clear error page.
5. Turn JavaScript off: search, tabs and page links still work.
6. `curl "http://localhost:8001/api/v1/packages?q=cpp&type=skill"` returns the same packages as the page.
7. `make ci` passes locally and in CI.
