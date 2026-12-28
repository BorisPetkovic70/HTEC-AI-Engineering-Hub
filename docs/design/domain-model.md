# Domain model and entity diagram (draft)

Status: draft, 2026-12-21, for mentor review. Decisions come from [ADR-0002](../adr/0002-define-manifest-schema.md)
and the ERD session; reasons are in the table at the end. Authentication columns (password vs company login) are
left out until ADR-0005. Where package archives are stored is decided in ADR-0003.

Table names are plural (`users`, `groups`) because `user` and `group` are reserved words in SQL.

## Core (detailed)

```mermaid
erDiagram
    users ||--o{ memberships : "is member via"
    groups ||--o{ memberships : "has members via"
    groups ||--o{ packages : "owns (namespace)"
    packages ||--o{ versions : "has"
    users ||--o{ versions : "authored (logged-in publisher)"
    versions ||--o{ dependencies : "declares"
    packages ||--o{ dependencies : "is needed by"
    packages |o--o| versions : "latest_version_id (cache)"

    users {
        int id PK
        text handle UK "also the personal namespace name"
        text display_name
        text email "synthetic data only"
        bool is_admin "creates team/project namespaces"
        timestamp created_at
    }
    groups {
        int id PK
        text name UK "the namespace, e.g. embedded or ana"
        text kind "team | project | personal"
        timestamp created_at
    }
    memberships {
        int user_id PK, FK
        int group_id PK, FK
    }
    packages {
        int id PK
        int group_id FK "owner = namespace"
        text name "unique together with group_id"
        text type "fixed for the package's lifetime"
        int latest_version_id FK "highest non-pre-release version, set in Python"
        timestamp created_at
    }
    versions {
        int id PK
        int package_id FK
        text version "semver; unique together with package_id"
        int schema_version
        text description
        text_array targets "e.g. claude, codex"
        text_array tags
        jsonb manifest "copy of manifest.yaml, written once"
        text checksum "SHA-256 of the archive, computed by the registry"
        int size_bytes
        text storage_key "format decided in ADR-0003"
        int author_id FK "logged-in user who published"
        timestamp published_at
    }
    dependencies {
        int id PK
        int version_id FK "the version that needs it"
        int package_id FK "the package it needs (must exist)"
        text range "e.g. >=1.0.0, <2.0.0"
    }
```

### Rules the diagram can't show

* **Immutability:** a `versions` row's content columns are never updated after insert. Only status columns (later:
  `yanked`, `approval_status`, `download_count`) may change.
* **One namespace list:** `groups.name` is unique, and a personal group is created at sign-up with the user's handle
  as its name, so a handle can never equal a team or project namespace.
* **A personal group** has `kind = personal` and exactly one member. All permission checks use one rule: is the
  logged-in user a member of the package's group?
* **Known values only:** the database refuses a `groups.kind` or `packages.type` that isn't in the list of allowed
  values (`CHECK` constraints). The types are those of the manifest, so a new type also needs a migration.
* **Type is fixed:** publishing a version whose manifest `type` differs from `packages.type` is rejected.
* **One range per dependency:** a version names each package it needs at most once (unique `version_id` +
  `package_id`).
* **Dependencies must exist:** publishing is rejected if a dependency names a package that doesn't exist.
* **Latest version:** the highest version by semver, excluding pre-releases (and later yanked versions), computed in
  Python at publish and saved in `latest_version_id`. The portal reads description, tags and targets through it.
* **Author:** `author_id` comes from the login session, never from the manifest (which has no `author` field).

## Later features (sketched only)

| Feature | Likely shape |
|---|---|
| Ratings and comments | `ratings(user_id, package_id, stars)`, `comments(user_id, package_id, text, created_at)` |
| Bundles | `bundles(id, group_id, name)` + `bundle_items(bundle_id, package_id, range)` |
| Package approval | `versions.approval_status` (+ who approved, when) |
| Download count | `versions.download_count`, or a `downloads` event table if per-day numbers are needed |
| Lifecycle | `packages.hidden`, `packages.replaced_by_package_id` (FK to `packages`), `versions.yanked` |

Not in the database: lock files and the installed-package metadata file (they live on the user's machine), and
the README (the portal reads it from the stored archive).

## Decisions and reasons

| Decision | Reason |
|---|---|
| Core in detail, later features sketched | Detail where it's needed now; shows later features attach cleanly |
| Namespace merged into group | Each group has exactly one namespace, so one concept is enough (npm does the same) |
| Everything owned by a group (personal = one-member group) | "Only one permission check to get right" |
| `type` on packages, fixed | "If you want a different type, you publish a different package" |
| Sort versions in Python, cache `latest_version_id` | Semver rules tested in one place; simple catalogue query |
| No `files` table, no `readme` column | The archive holds the files; the portal reads the README from storage |
| Manifest copy as JSONB on versions | The CLI and registry read dependencies without downloading archives |
| `targets` and `tags` on versions | They can change between versions; the CLI needs the right targets for the exact version |
| `author_id` set by the registry; no `author` in the manifest | One trustworthy "who" instead of a fakeable text field |
| Tags and targets as arrays | Short lists with no data of their own |
| Dependencies are a foreign key to packages | Typos and missing dependencies are caught at publish |
