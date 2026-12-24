# Spec: View a package

* Status: approved
* Date: 2026-12-24
* Builds on: [Browse and search packages](browse-packages.md), [ADR-0002](../adr/0002-define-manifest-schema.md)
  (proposed), [ADR-0003](../adr/0003-design-host-agnostic-storage.md) (proposed),
  [ADR-0006](../adr/0006-version-api-under-api-v1.md) (proposed), [domain model](../design/domain-model.md) (draft)

## What and why

Anyone can open a package from the catalogue and read what it does, which AI tools it supports, what it depends on and how
to use it. This is how an engineer decides whether a package is worth installing.

## Inputs

The page `/packages/{namespace}/{name}` and `GET /api/v1/packages/{namespace}/{name}`.

| Input | Required | Allowed values |
|---|---|---|
| `namespace` | yes | With the `@`, e.g. `@embedded` |
| `name` | yes | E.g. `cpp-code-review` |

## Rules

* R1: Viewing needs no login.
* R2: Everything shown belongs to the latest version, as defined in the domain model. A package without one can't be
  viewed.
* R3: The API and the page show the full name, type, description, targets, tags, latest version, publish date, author, and
  dependencies with their version ranges. Only the page shows the README.
* R4: The author is shown by display name and handle. The email address is never shown.
* R5: The README comes from the stored archive of the latest version.
* R6: A README is untrusted. Headings, lists, tables, code, emphasis and links are formatted; any HTML in it is shown as
  text. Nothing in a README can run code or make the visitor's browser contact another site by itself.
* R7: Only links to `http` and `https` addresses can be clicked. Other links, including links to files in the package, are
  shown as plain text.
* R8: Images are replaced by their description text.
* R9: A problem with the README never hides the rest of the page.
* R10: Error messages contain no technical details, such as SQL, server paths, storage keys or stack traces.

## Error cases

Nothing is saved by this feature, so "what must not change" doesn't apply.

| Situation | API | Portal |
|---|---|---|
| Unknown package, or a name that breaks the naming rules | 404 with a short message | Error page with status 404 and a link to the catalogue |
| Package with only pre-releases | Same as unknown | Same as unknown |
| Database can't be reached (also in the catalogue) | 503, "try again later" | Error page with status 503, "try again later" |
| Archive or README is missing, damaged, not valid UTF-8, or the README is over 200 KB | Not affected | "README unavailable"; the rest of the page is shown |

## Acceptance criteria

They use the seed packages of the [browse spec](browse-packages.md). Packages with a hostile or broken README exist only in
tests.

**Details**
* AC1: Clicking `@embedded/cpp-code-review` in the catalogue opens `/packages/@embedded/cpp-code-review`, without logging
  in.
* AC2: That page and the API show version `1.10.0`, not `2.0.0-beta.1`, and its type, description, targets, tags, publish
  date and author.
* AC3: Both show the dependency `@embedded/cpp-coding-guidelines` with the range `>=1.0.0, <2.0.0`. On the page it links
  to that package.
* AC4: `@ana/git-helpers` shows version `1.0.0` and `@marko/git-helpers` shows `0.2.0`.
* AC5: The author's display name and handle are visible, and the email address is in neither the page nor the API response.
* AC6: A dependency that has only pre-releases is shown without a link, because its page would be a 404.

**Errors**
* AC7: `@embedded/missing`, `embedded/cpp-code-review` (no `@`), a name with a null character, and a package with only
  `0.1.0-beta.1` each give 404, in the API and the portal.
* AC8: With the database stopped, the catalogue, the detail page and their API addresses each give 503 and "try again
  later", with no technical details.

**README**
* AC9: The page for `@embedded/cpp-code-review` shows the README of `1.10.0`, not the one of `2.0.0-beta.1`, with its
  heading, list and code block formatted.
* AC10: `<script>alert(1)</script>` in a README is visible as text and doesn't run.
* AC11: `<a hx-get="/x" onclick="y()">z</a>` in a README is visible as text and creates no link.
* AC12: `[a](https://docs.example/a)` can be clicked. `[b](javascript:alert(1))` and
  `[memory safety](references/memory-safety.md)` can't.
* AC13: `![Example review](https://pictures.example/review.png)` shows the text "Example review", and the page contains no
  image from that address.
* AC14: A missing archive, an archive without a README, a damaged archive, a README that isn't valid UTF-8, and a README
  of 201 KB each show "README unavailable", with the other details still visible.

## Small decisions

| Question | Answer | Why |
|---|---|---|
| Images from other sites | Only the description text | Loading them tells that site who is reading, and they can change after publishing |
| Links to files in the package | Plain text | There are no pages for single files yet, so they would lead to a 404 |
| README in the API response | No | Nothing needs it yet. Adding a field later doesn't break the API (ADR-0006) |
| README size limit | 200 KB | Far above a normal README, and keeps the page fast |

## Out of scope

* A list of all versions, and viewing a chosen version: comes with publishing.
* Pages for single files, and images stored inside the package: a later feature, because the pages need their own rules for
  untrusted content.
* Links to a section of the same README (`#usage`): a later improvement, if READMEs get long. Headings then need addresses
  that can't clash with the ones our own page uses.
* An install command on the page: comes with the CLI's install command.

## PRs

### 6. Show package details
* Covers: AC1 to AC8
* Done when: every catalogue card opens the right page, and a stopped database gives a readable error page
* Needs: PR 5 of the browse spec
* Docs: none
* Size: 400

### 7. Show the README
* Covers: AC9 to AC14
* Done when: every seed package shows its README, and the hostile test READMEs do nothing
* Needs: PR 6
* Docs: the `testing` skill (link to the real fixtures and examples)
* Size: 300
