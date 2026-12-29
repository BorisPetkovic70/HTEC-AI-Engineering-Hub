# Spec: Browse and search packages

* Status: approved
* Date: 2026-12-24
* Builds on: [ADR-0001](../adr/0001-choose-tech-stack.md) (proposed), [ADR-0002](../adr/0002-define-manifest-schema.md)
  (proposed), [ADR-0003](../adr/0003-design-host-agnostic-storage.md) (proposed),
  [ADR-0006](../adr/0006-version-api-under-api-v1.md) (proposed), [domain model](../design/domain-model.md) (draft)

## What and why

Anyone can see which packages exist, and narrow the list by keyword, type and tag, in the portal and through the API.
Today this knowledge is spread over people and repos, so engineers don't know what they could reuse. Until publishing
exists, the catalogue holds synthetic packages loaded by a seed command.

## Inputs

The portal's home page `/` and `GET /api/v1/packages` accept the same inputs. An empty value counts as not given.

| Input | Required | Allowed values |
|---|---|---|
| `q` | no | Search text, at most 100 characters, without null characters |
| `type` | no | One of the six package types in ADR-0002 |
| `tag` | no | One tag, without null characters |
| `page` | no, default 1 | Whole number from 1 to 10,000 |
| `per_page` | no, default 20 | Whole number from 1 to 100 |

## Rules

* R1: Browsing needs no login.
* R2: Only packages with a latest version are listed. Which version is the latest is defined in the domain model: the
  highest by semver, never a pre-release.
* R3: Description, tags and targets are those of the latest version.
* R4: Every word of the search text must appear somewhere in the full name (with namespace), the description or a tag. Part
  of a word is enough, and upper/lower case doesn't matter. All characters are searched as plain text.
* R5: Keyword, type and tag combine: a package must match all of them. A tag matches only as a whole.
* R6: The order is fixed: by name, then by namespace. The total counts every match, not only the current page.
* R7: The API and the portal give the same packages for the same inputs.
* R8: Package content and search text are untrusted, and are always shown as plain text.
* R9: The portal works without JavaScript. With it, filtering replaces the search box, tabs and
  results together, without reloading the whole page.

## Error cases

Nothing is saved by this feature, so "what must not change" doesn't apply.

| Situation | API | Portal |
|---|---|---|
| Input outside the allowed values (unknown type, page 0, search text too long) | 422, naming the input | Error page with status 422 and a link to the catalogue |
| Nothing matches, or a tag that doesn't exist | 200, empty list, total 0 | "No packages found" |
| Page past the end | 200, empty list, correct total | "No packages found" and a link to the first page |

## Acceptance criteria

They use the seed packages listed at the end.

**List**
* AC1: With all ten seed packages, `GET /api/v1/packages` without logging in returns `total` 10, and
  `@web/accessibility-checker` is first.
* AC2: `@embedded/cpp-code-review` is listed with latest version `1.10.0`, although `1.9.0` and `2.0.0-beta.1` exist too.
* AC3: A package whose only version is `0.1.0-beta.1` isn't listed and isn't counted.
* AC4: `?per_page=2&page=2` returns the third and fourth package of the full list, and the total of all packages.
* AC5: `@ana/git-helpers` comes directly before `@marko/git-helpers`.
* AC6: `?page=99` returns an empty list and the correct total.
* AC7: `?page=0`, `?page=10001`, `?per_page=101` and `?type=banana` each give 422 in the API and the error page in the
  portal.
* AC8: A description containing `<script>` is shown as text on the page and doesn't run.

**Search and filter**
* AC9: Searching `cpp` lists `@embedded/cpp-code-review` and `@embedded/cpp-coding-guidelines`, and nothing else. `CPP`
  gives the same result.
* AC10: Searching `cpp review` lists only `@embedded/cpp-code-review`.
* AC11: Searching `embedded` lists every package in `@embedded`.
* AC12: Searching `%` or `_` finds nothing, because no seed package contains these characters.
* AC13: `?type=skill&tag=git` lists the two `git-helpers` packages and not `@platform/release-checklist`, which has the tag
  but is a workflow.
* AC14: `?tag=code` finds nothing, although the tag `code-review` exists.
* AC15: Search text of 101 characters, or a null character in the search text or the tag, gives 422 in the API and the
  error page in the portal.
* AC16: Searching `zzz` shows "No packages found".

**Portal**
* AC17: The page has a tab "All" and one for each of the six types. "All" shows every type, each with its type visible.
* AC18: With `git` in the search box, clicking the "Skills" tab keeps the search text and starts at page 1.
* AC19: With JavaScript turned off, search, tabs, tags and page links still work.
* AC20: On a slow connection, a loading indicator is visible while results are being fetched (checked by hand).

**Seed command**
* AC21: Running it twice leaves the same packages, versions and archives as running it once.

## Small decisions

| Question | Answer | Why |
|---|---|---|
| Several search words | All must match, in any order | `cpp review` should find `cpp-code-review` |
| Package with only pre-releases | Not listed | Visitors see stable packages. Its author can still share the exact version |
| Bad value in a portal link | Error page, not ignored | Ignoring it would look as if the filter worked |
| Tabs | All, and one per type | Every type can be browsed |
| Page style | Page numbers, 20 per page | Simple, can be linked, works without JavaScript |
| Highest page number | 10,000 | Prevents a server error from absurdly large numbers |

## Out of scope

* The detail page, and what is shown when the database is down: the spec for viewing a package.
* Publishing, and showing pre-releases to people who ask for them: the publishing and CLI specs.
* Filtering by target tool, several tags at once, choosing the order, ranking by relevance: not needed for ten packages.

## PRs

### 1. Validate manifests
* Covers: ADR-0002's field rules and its "Checked by" list, except the archive checks
* Done when: ADR-0002's example is accepted, and each broken variant is refused with the right field named
* Needs: nothing
* Docs: none
* Size: 350

### 2. Add the database tables
* Covers: the domain model's tables and unique rules
* Done when: one command creates the tables in a local PostgreSQL, and CI tests against a real one
* Needs: nothing
* Docs: README (starting the database, Docker needed for tests), `.env.example`
* Size: 400

### 3. Load the seed packages
* Covers: AC21; "Latest version" in the domain model; `put` and checksum tests from ADR-0003
* Done when: running the seed command twice gives three packages, with their archives on disk
* Needs: PRs 1 and 2
* Docs: README (seed command)
* Size: 400

### 4. List packages in the API and portal
* Covers: AC2 to AC8, except `?type=banana`; AC1 with the first three seed packages
* Done when: the browser and the API show the same seed packages, page by page
* Needs: PR 3
* Docs: README (starting the app)
* Size: 400, without the copied CSS and JavaScript files

### 5. Search and filter packages
* Covers: AC1 with all ten, AC7 for `type`, AC9 to AC20
* Done when: every seed package can be found by name and by tag
* Needs: PR 4
* Docs: none
* Size: 400

## Seed packages

All synthetic. PR 3 adds the first three, PR 5 the rest. No seed package other than the two C++ ones may contain `cpp`, and
the guidelines may not contain `review`, because AC9 and AC10 depend on it.

| Package | Type | Tags | Versions |
|---|---|---|---|
| `@embedded/cpp-coding-guidelines` | skill | cpp, guidelines | 1.0.0 |
| `@embedded/cpp-code-review` | skill | cpp, code-review | 1.9.0, 1.10.0, 2.0.0-beta.1 |
| `@ana/git-helpers` | skill | git | 1.0.0 |
| `@marko/git-helpers` | skill | git | 0.2.0 |
| `@platform/security-reviewer` | agent | security, code-review | 1.0.0 |
| `@web/accessibility-checker` | agent | accessibility, frontend | 1.1.0 |
| `@platform/release-checklist` | workflow | release, git | 1.0.0 |
| `@web/pr-description` | template | git, documentation | 1.0.0 |
| `@platform/postgres-tools` | mcp-config | database, postgresql | 0.1.0 |
| `@ana/explain-code` | prompt | learning | 1.0.0 |

`@embedded/cpp-code-review` depends on `@embedded/cpp-coding-guidelines` `>=1.0.0, <2.0.0`.
