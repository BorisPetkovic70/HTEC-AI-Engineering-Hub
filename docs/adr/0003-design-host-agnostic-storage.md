# ADR-0003: Store published package archives behind a storage interface, in a git storage repo first

* Status: proposed
* Date: 2026-12-21
* Deciders: Boris Petković (author), Milan Beric (mentor)

## Context

Every published version must be downloadable forever as exactly the bytes that were published: versions are
immutable, and the CLI verifies the SHA-256 checksum the registry computed at publish
([ADR-0002](0002-define-manifest-schema.md), [domain model](../design/domain-model.md)). The packages are a file tree "stored in Git", hosted public on GitHub first and on internal Bitbucket later, behind a
small Git-host interface so the move is a config swap. The early phase should need no extra infrastructure.

Users publish only through the `htec-ai` CLI or the portal, and permissions come from the registry's own groups and
memberships. Authors may still develop packages in their own team repos, with pull requests and CI, before they
publish.

## Options

**Shared by all options:** the registry computes the checksum at publish and stores it in the database; no host
URL appears in code or manifests (hosts and credentials live in configuration); authors can keep package sources in
their own repos.

* **A. Git-driven:** packages live as loose files in a package repo; authors change them
  by pull request; a version is a git tag; the registry indexes tags through a Git-host API and the CLI downloads
  the host's generated archive. Pro: review comes from the git host.
  Con: GitHub does not guarantee that generated archives stay byte-identical[^gh-archive], so a valid version can
  fail its checksum later; tags can be moved; whoever can merge is decided by the git host, bypassing the
  registry's groups; GitHub and Bitbucket need separate API code; private Bitbucket would need a git credential on
  every user's machine.
* **B. Archives in a git storage repo that only the registry writes to, behind a `Storage` interface:** the CLI or
  portal uploads the archive to the registry server, which validates it, commits that exact file into its local
  clone of the storage repo and pushes it to the git host. The git repo is the only storage: the local clone is the
  working copy git needs in order to push, and downloads are served from it. Users never access the storage repo.
  Pro: exact bytes forever (git stores file contents unchanged); one permission system; still "packages in git"
  with no extra infrastructure; the backend uses plain `git pull`/`git push`, so moving hosts is a URL and
  credential change. Con: the server needs a git write credential; publishes must take turns (one shared branch).
* **C. Registry-owned archives in a folder or object storage only:** same interface as B, no git. Pro: simplest,
  and object storage needs no locking. Con:  the server folder needs its own
  backups, and object storage is new infrastructure.

## Decision

Chosen option: **B**. Each version is stored as one `.tar.gz` archive at `<namespace>/<package>/<version>.tar.gz`
(this path is `versions.storage_key`), and existing files are never changed or deleted. Reasons:

1. **Archives keep the original bytes and checksum**: the archive is zipped once at publish and
   never regenerated, so the checksum always matches unless the file was corrupted or tampered with.
2. **Git storage repo first, behind an interface**: it needs no new infrastructure, and every push copies the
   archives off-site with full history, so there are no backups to build (unlike a plain server folder), while the `Storage` interface keeps a folder or object
   storage one class away. A local-folder implementation is used for development and tests. The interface has
   three methods: `put(key, bytes)`, which refuses a key that already exists, so a published archive is never
   overwritten; `get(key)`; and `exists(key)`. More are added only when a feature needs them (e.g. listing keys for
   a cleanup job). The database already knows the versions, and plain `git pull`/`git push` work the same on every host, so no per-host
   code is needed for now.

Details decided with it:

* **Downloads go through the registry API** (`GET /api/v1/packages/{namespace}/{name}/{version}/archive`, see
  [ADR-0006](0006-version-api-under-api-v1.md)), never straight from the git host, because the task is to be host-agnostic: and calling GitHub or Bitbucket directly would mean a
  different way of calling each host. It also keeps the git credential on the server. The server keeps a local clone
  of the storage repo and serves downloads from it, so a download never calls the git host.
* **Archive format `.tar.gz`**, unpacked with Python's `tarfile` and `filter="data"`, for its built-in safety
  checks when extracting. The filter refuses special files and anything that would land outside the target folder; it
  is the default since Python 3.14[^tarfile] but is written explicitly so reviewers see it. It is not enough on its
  own: it accepts links that stay inside the folder, and it changes some names instead of refusing them (`/evil.txt`
  becomes `evil.txt`, `a/../b.txt` becomes `b.txt`). So the registry checks every archive entry before unpacking: only
  regular files, no absolute paths, no `..`. Upload size and unpacked size are limited; the values are set when
  publishing is built.
* **Publishes take turns with a PostgreSQL advisory lock**: a transaction-level lock (`pg_advisory_xact_lock`),
  which PostgreSQL releases automatically when the transaction commits or rolls back; a session-level lock would stay
  held after a rollback[^pg-lock]. Validation and hashing happen first; the lock is held only for these steps:
  1. start a database transaction and insert the `versions` row (not yet committed), which catches duplicates and
     other database errors before git is touched;
  2. pull, then commit and push the archive; if this fails, roll back the transaction, leaving no row and no file;
  3. commit the transaction.

  Git and PostgreSQL cannot share one transaction, so if step 3 fails after a successful push (rare), an
  unreferenced file is left behind. It is harmless (nothing points to it), and a row never points at a missing
  file. If the same version is then published again and its file already exists without a row: the same bytes
  (same checksum) skip the push and only insert the row; different bytes are refused with a clear error and need an
  admin cleanup. Git commands run off FastAPI's event loop, and both the lock wait and git have timeouts ("server
  busy, try again" instead of hanging).

## Consequences

* **Easier / Improved:**
  * Downloads are byte-exact; the CLI and its users are unaffected by moving GitHub → Bitbucket or to another storage.
  * One permission system: only the registry writes to storage, after checking groups and memberships.
  * Tests run against the local-folder storage, without GitHub.
* **Harder / Trade-offs:**
  * The storage repo starts public on GitHub, so every published package, personal ones included, is public. This
    follows the public-safe rule but should be said in the portal's publish form.
  * The server holds a git write credential (in configuration, never in code); a leak would let someone add or alter
    files in the storage repo. Mitigations: the CLI's checksum check catches changed bytes; the credential works for
    the storage repo only (on GitHub a deploy key with write access[^gh-deploy-key]; on Bitbucket the host's
    single-repository equivalent, chosen when moving); the storage branch is protected so its history cannot be
    rewritten and it cannot be deleted (on GitHub, protected branches block both by default[^gh-protect]), so old
    archives stay recoverable from history.
  * Every download passes through our server. Fine for small text packages; downloads only read, so they need no
    lock or queue. If load grows: more worker processes first; then caching (download responses marked
    `Cache-Control: immutable` with a long lifetime, which is safe because a published archive never changes, plus a
    cache in front of the server); then several servers behind a load balancer (the point to move storage to object
    storage).
  * Publishes are serialised. A user waits a few seconds only if someone else is publishing at the same moment.
  * Unreferenced files from failed publishes can accumulate (rare; a cleanup job can remove them later).
  * The git repo grows with every version. Packages are small, so this is not expected to matter.
* **When to change this decision:**
  * Many publishes at the same moment → switch the `Storage` class to object storage (no shared branch, so no lock);
    the API, CLI and portal do not change.
  * Publish-time checks become slow (e.g. security scans) → move publishing to a background job queue. The publish
    response carries a version status from the start (`published`, later `pending_approval`), so `queued` can be
    added without redesigning the CLI and portal.
* **Follow-ups:**
  * Whether publishing to team namespaces must come from a reviewed repo (e.g. only CI may publish), as part of the
    package-approval work.
  * Upload and unpacked size limits; cleanup of unreferenced files.
* **Checked by:**
  * Tests with malicious archives: `..` paths, absolute paths, links (pointing inside or outside the
    folder), an oversized archive.
  * A test that two simultaneous publishes (different packages) both succeed.
  * A test that a publish waiting too long for the lock fails with "server busy" (whether PostgreSQL's
    `lock_timeout` applies to advisory locks is not stated in its docs, so the test decides the mechanism).
  * Repository settings, checked by hand when the storage repo is created: the deploy key is the only write
    credential, and branch protection is on.
  * A test that a downloaded archive's SHA-256 equals the stored checksum.
  * A test that `put` on an existing key fails and leaves the stored archive unchanged.
  * CI fails if `github.com` appears outside configuration.

[^gh-archive]: https://docs.github.com/en/repositories/working-with-files/using-files/downloading-source-code-archives , https://github.blog/changelog/2023-01-30-git-archive-checksums-may-change/ (checked 2026-12-21)
[^tarfile]: https://docs.python.org/3.15/library/tarfile.html#extraction-filters (default filter changed to `data` in 3.14; checked 2026-12-24)
[^pg-lock]: https://www.postgresql.org/docs/current/explicit-locking.html#ADVISORY-LOCKS (PostgreSQL 19; checked 2026-12-22)
[^gh-deploy-key]: https://docs.github.com/en/authentication/connecting-to-github-with-ssh/managing-deploy-keys ("an SSH key that grants access to a single repository", write access optional; checked 2026-12-22)
[^gh-protect]: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches (checked 2026-12-22)
