# Security checks

For the `code-reviewer` agent, when a change touches one of these areas. Read only the sections that fit the diff.

Start with one question: **who controls this value, and what could they do with it?** In this project, everything
inside a package is untrusted, even when its author is a logged-in colleague.

Ruff's security rules already catch common patterns (unsafe YAML loading, `shell=True`, SQL built from strings).
Look for what they can't: missing checks, checks in the wrong place, and checks that can be avoided.

## Permissions

- Every action that changes something checks that the logged-in user is a member of **this package's** group. "Is
  logged in" or "is in some group" isn't enough.
- The check runs on the server for the API and the portal alike. A hidden button isn't a check.
- IDs and names from the request are looked up and then checked, so changing an ID in a URL gives no access.
- The author comes from the login session, never from the manifest or a form field.
- Creating team or project namespaces needs an admin.
- Portal forms that change data are protected against CSRF (another site submitting a form with the user's cookie).
- Login, sessions and tokens follow ADR-0005. If it doesn't exist yet, code that makes those choices is a
  `[blocking]` finding.

## Uploads and manifests

- The size limit applies while reading, before the whole upload is in memory. The request's own size header can lie.
- The manifest is validated by the shared model before any value from it is used in a path, query or command.
- `name` and `version` in the manifest match the package and version being published.
- The archive holds exactly the files listed in the manifest, plus `manifest.yaml`.

## Archives

- Unpacking uses `tarfile` with `filter="data"`, written explicitly (ADR-0003).
- **Links need their own check.** The filter refuses links that point outside the folder but accepts links inside
  it, while ADR-0002 allows no symlinks at all.
- **So do absolute paths and `..`.** The filter turns `/evil.txt` into `evil.txt`, and simplifies `a/../b.txt` to
  `b.txt`, instead of refusing them. The file stays inside the folder, but under a name that wasn't checked.
- The unpacked size is limited, and also the number of files. A tiny archive can unpack to gigabytes, so checking the
  compressed size isn't enough.
- Limits are checked before or during unpacking, not after the files are on disk.
- A refused archive leaves no files behind.

## Publishing and storage

- A published version never changes: only status columns are updated, and `put` refuses an existing key.
- The steps keep ADR-0003's order: insert the row, push, commit. A failure at any step leaves no row without a file.
- The lock is transaction-level (`pg_advisory_xact_lock`), and waiting for it has a timeout.
- The registry computes the checksum from the bytes it received, not from a value the client sent.

## Commands and paths

- Git runs with a list of arguments, only with validated values, and a value can't be read as an option (a name that
  starts with `-`).
- Paths built from input are resolved first, then checked to be inside the allowed folder. Comparing text prefixes
  isn't enough: `/data/pkg-evil` starts with `/data/pkg`.
- The server never fetches a URL that a user supplied.

## Showing package content

- Names, descriptions and tags go through Jinja's autoescaping. Check every `|safe` and `Markup(...)`.
- A README turned into HTML is cleaned afterwards with an allowlist of tags and attributes. Raw HTML, `javascript:`
  links and `hx-*` attributes must not survive: htmx would act on them.
- CLI output from packages can't contain terminal control characters.

## Installing (CLI)

- The checksum is compared before unpacking, and a mismatch installs nothing.
- Files land only inside the target folder that the adapter chose.
- Existing files the user changed aren't overwritten without asking.
- Installing never runs anything from the package.
- A failed install leaves the previous version working.

## Secrets and errors

- No credentials in code, tests, logs, URLs or error messages. Git errors can include the remote URL with its token.
- Users get a clear message without stack traces, SQL, server paths or storage keys.
- When a check itself fails (database down, timeout), the action is refused, not allowed.
- The repo is public: no internal URLs, client names or real personal data, also not in tests and seed data.

## Dependencies

- A new package is needed, and the name is spelled like the well-known project's (typosquatting: a malicious package
  with a similar name).
- `lock.diff` changes only what the PR explains.
- No package source other than the configured index appears in the lock file.
