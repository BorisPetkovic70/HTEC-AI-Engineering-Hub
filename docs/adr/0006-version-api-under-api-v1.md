# ADR-0006: Serve the JSON API under `/api/v1`, separate from the portal pages

* Status: proposed
* Date: 2026-12-24
* Deciders: Boris Petković (author), Milan Beric (mentor)

## Context

One server delivers two things: portal pages for people, and JSON for the `htec-ai` CLI. Both need an address for the
same package, so the addresses can clash. The CLI is installed on engineers' laptops and updated whenever each of them
chooses, so several CLI versions will call the same server at the same time. If a response changes in a way an older CLI
can't read, that CLI breaks, and the server can't update it. The URLs are built into every installed CLI, which makes
them hard to change later. The force in tension is **short, simple URLs** against **being able to change the API without
breaking installed CLIs**.

Package names look like `@embedded/cpp-code-review` ([ADR-0002](0002-define-manifest-schema.md)), so a name fills two
parts of a URL path.

## Options

**Shared by all options:** one FastAPI application, and the same service functions behind the API and the portal.

* **A. API under `/api/v1`, pages without a prefix:** JSON at `/api/v1/packages/@embedded/cpp-code-review`, the page at
  `/packages/@embedded/cpp-code-review`. Pro: no clash; a `v2` can run next to `v1`, so older CLIs keep working. Con:
  longer API paths; two API versions have to be maintained while both are in use.
* **B. API at `/packages`, pages under another path** such as `/browse`. Pro: the shortest API paths. Con: people get the
  less obvious URLs, and there is no place for a second API version.
* **C. The same URL for both, chosen by the `Accept` header:** Pro: one address per package. Con: harder to test, debug
  and cache, because the same URL gives different answers; versions would need a header too.

## Decision

Chosen option: **A**, because installed CLIs can't all be updated at the same moment. With the version in the URL, older
CLIs keep working after the API changes, and if one is no longer compatible, we can tell its user to update.

Details decided with it:

* **What needs a new version:** removing or renaming a field, changing its meaning or type, or making an optional input
  required. Adding a new optional input or a new response field stays in `v1`, so the CLI must ignore fields it doesn't
  know.
* **Retiring a version:** its URLs then return an error that tells the user to update `htec-ai`, not a plain "not found".
* `/health` stays outside `/api/v1`, because it's for monitoring and not for the CLI.

## Consequences

* **Easier / Improved:**
  * The API can change without breaking installed CLIs.
  * Portal URLs are readable and can be shared, and can change without affecting the CLI.
* **Harder / Trade-offs:**
  * While two versions are in use, both need tests and fixes. We add a `v2` only for a breaking change.
  * It takes discipline to notice that a change is breaking. The tests of the API's response fields help with that.
* **Follow-ups:**
  * The CLI must show the server's "please update" message. This is part of building the CLI's registry commands.
* **Checked by:**
  * API tests call the full `/api/v1/...` path and check the response fields, so a renamed or removed field fails a test.
  * A test that the API and the portal page of the same package both answer, one with JSON and one with HTML.
