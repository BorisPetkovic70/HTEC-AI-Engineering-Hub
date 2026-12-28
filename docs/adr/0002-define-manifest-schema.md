# ADR-0002: Define a strict, versioned manifest schema (v1) with namespaced package names

* Status: proposed
* Date: 2026-12-17
* Deciders: Boris Petković (author), Milan Beric (mentor)

## Context

Every package carries a `manifest.yaml`. It is a contract between three parties: the author who writes it, the
registry that validates it when a package is published, and the CLI that reads it when a package is installed.
Once packages are published, changing the rules can break them, and package names in particular are permanent:
users install by name, and other packages depend on it. A *namespace* is the `@embedded` prefix of a package name
(npm calls it a "scope"; this project uses "scope" only for where an install applies: one project or all projects).
The project plan gives an example manifest (name, version, type, author, description, targets, dependencies,
files) but no rules: which fields are required, which values are valid, or what happens to unknown fields.
The example also omits `tags`, although packages are meant to have them and the portal must let users filter by tag.

Constraints: manifests and uploads are untrusted input; a published version must never change; hosts and URLs
belong in configuration, not in manifests, so the move from GitHub to Bitbucket needs no manifest changes; the
manifest describes *what* a package is and leaves *where it installs* to the tool-specific adapters (Claude Code,
Codex); the repo and its content start public, so names must be public-safe. The portal's catalogue has tabs for
Skills, Agents, Workflows and Templates, so those types must exist from the first release. Validation is written
with Pydantic ([ADR-0001](0001-choose-tech-stack.md)), so the same model can be used by the registry and the CLI.
Many groups at HTEC (teams and projects) will publish packages, and individual users will share personal skills, so
two publishers wanting the same package name is realistic. The force in tension is **short, simple names with less
access-control work** against **names that never clash between publishers**.

## Options

**Shared by both options** (agreed independently of the naming question):

* Strict validation: unknown fields are rejected, so typos (`dependancies`) are caught at publish time.
* A `schema_version` field, so the format can grow in a controlled way.
* The same field rules (see the table under Decision): semantic versions, safe file paths, `README.md` required,
  all six package types valid, comparator version ranges for dependencies.
* Ownership is decided by the registry (who published the package while logged in), not by the manifest.
* Only the fields the first release needs; later features add fields through a new schema version.

**The difference is how packages are named:**

* **A. Flat names**, e.g. `cpp-code-review`.
  Pro: short to type and simple to validate; ownership is per user, so login and publishing need no concept of
  groups; folder names on disk can match package names directly.
  Con: names are first come, first served across the whole company. Once two groups want the same name, one must pick
  another name forever. Adding namespaces later would leave a permanent mix of flat and namespaced names, as npm has.
* **B. Required namespaces**, either a group namespace (team or project), e.g. `@embedded/cpp-code-review`, or a personal
  namespace (one per user), e.g. `@boris/git-helpers`.
  Pro: every group and every user has its own namespace from day one, so names never clash between publishers;
  ownership of a group namespace follows the group, so colleagues can publish to their team's packages.
  Con: the registry must manage namespaces, group membership and an admin role, which is more access-control work;
  longer names in commands; `/` cannot appear in a folder name, so namespaced names need a mapping to folders on disk,
  and the same package name in two namespaces could collide when installed.

## Decision

Chosen option: **B (required namespaces, group or personal)**, because package names are permanent and different
groups at HTEC (teams, and also projects) will want the same names, and users need their own namespace to share
personal skills without name clashes. Each publisher gets its own namespace from the start instead of
retrofitting it later.

The shared rules were chosen for these reasons:

1. **Strict validation + `schema_version`:** typos are caught at publish instead of silently doing nothing; new
   fields are added later by increasing `schema_version`.
2. **Ownership and authorship come from the registry, not the manifest:** the owner is the group that owns the
   namespace, and each version's author is the user who was logged in when publishing; a YAML field could be faked
   by anyone, so the manifest has no `author` field (the plan's example has one).
3. **First-release fields only:** bundles, permission declarations, executable hooks and a `license` field are
   added later through a schema version bump, once we understand what they need.
4. **All six types are valid:** the portal needs the Workflows and Templates tabs. Whether a type can be
   *installed* is the adapter's decision, not the schema's.

**Schema v1:**

```yaml
schema_version: 1
name: "@embedded/cpp-code-review"
version: 1.3.0
type: skill
description: C++ code review workflow
tags: [cpp, code-review]
targets: [claude, codex]
dependencies:
  - name: "@embedded/cpp-coding-guidelines"
    version: ">=1.0.0, <2.0.0"
files: [README.md, SKILL.md, references/memory-safety.md]
```

| Field | Required | Rules |
|---|---|---|
| *(whole file)* | — | Parsed with PyYAML's `SafeLoader` or a stricter subclass only[^pyyaml]; duplicate keys, YAML aliases and merge keys (`<<`) rejected; unknown fields rejected (Pydantic `extra='forbid'`)[^pydantic-config] |
| `schema_version` | yes | Must be `1` |
| `name` | yes | `@namespace/name`; namespace always required; group namespaces are created by an admin and owned by a group; every user gets one personal namespace named after their handle; both parts: lowercase letters, digits, single hyphens (e.g. `cpp-code-review`); namespace ≤ 32, name ≤ 64 characters (initial limits); namespace names must be public-safe (no client or confidential project names) |
| `version` | yes | Semantic Versioning 2.0.0[^semver]; pre-release allowed (`1.0.0-beta.1`); build metadata (`+…`) forbidden |
| `type` | yes | One of `skill`, `agent`, `workflow`, `template`, `mcp-config`, `prompt` |
| `description` | yes | ≤ 300 characters; not blank; no null character |
| `tags` | no | ≤ 10; same characters as name parts; no duplicates |
| `targets` | yes | At least one of `claude`, `codex`; no duplicates; the list grows when adapters are added |
| `dependencies` | no | List of `{name, version}`; `name` must include a namespace; `version` is a comparator range, e.g. `>=1.0.0, <2.0.0`, where every part needs an operator (`==1.0.0`, not `1.0.0`); no package twice, and not the package itself |
| `files` | yes | Relative paths only: no `..`, no absolute paths, no symlinks, no duplicates; `/` between folders, no `\`, no `.` or empty parts, no drive letters, no control characters; must include `README.md`; `CHANGELOG.md` optional; the uploaded archive must contain exactly these files plus `manifest.yaml`, which needn't be listed (no more, no fewer), otherwise publishing is rejected |

Deliberately **not** in the manifest: repository URLs (hosts live in configuration), checksums (computed by the
registry when a version is published), the author (recorded by the registry from the logged-in user), and install
paths (decided by adapters).

Build metadata is forbidden because semver says it "MUST be ignored when determining version precedence"[^semver]:
`1.0.0+a` and `1.0.0+b` would count as the same version with possibly different content, which breaks immutability.

## Consequences

* **Easier / Improved:**
  * One Pydantic model validates manifests in both the registry and the CLI, so both always apply the same rules.
  * Typos, unsafe paths and malformed versions are rejected at publish, before they reach any user's machine.
  * Names never clash between publishers; the format can grow through `schema_version`.
* **Harder / Trade-offs:**
  * Login and publishing need namespaces, group membership, an admin step to create group namespaces and a personal namespace
    created automatically for each user, which is more access-control work than per-user ownership.
  * Two packages with the same name in different namespaces (e.g. `@embedded/cpp-code-review` and `@web/cpp-code-review`)
    could collide when installed into the same folder, and `/` cannot appear in a folder name. The adapter must
    define the folder naming and refuse collisions.
  * All six types can be published, but the CLI's first release installs only some of them for Claude Code. It must
    refuse other types with a clear message (e.g. "`template` packages can't be installed for target `claude` yet"),
    never guess.
  * Every new field needs a `schema_version` bump. New fields are added as optional, so existing manifests stay
    valid and published versions never change; only breaking changes (new required fields, renames, changed meaning)
    would need a migration plan.
  * The registry and CLI must keep validating every schema version still in use. An older CLI that meets a newer
    `schema_version` must stop with a clear "please upgrade htec-ai" message, not guess.
  * The length limits are initial guesses; changing them later is a schema change.
* **Follow-ups:**
  * ADR-0003 (host-agnostic storage): how namespaced names map to storage paths and repos.
  * ADR-0005 (authentication): namespaces, group membership and the admin role; how personal handles are chosen; what
    happens to a personal namespace's packages when its owner leaves (admin transfer to a team, or forks).
  * Adapter ADR: which types install per AI tool, the folder naming for namespaced names, collision handling (a main
    case, not a rare one: personal namespaces make same-named packages like `@boris/git-helpers` and `@ana/git-helpers` common).
  * Later schema versions: bundles (installing a curated set of packages with one command), permission declarations
    and executable hooks (part of the package safety and approval work), `license`.
  * Package lifecycle: deleting, deprecating (with `replaced_by` and hiding from search), renaming and yanking
    packages and versions, and how the CLI tells users about updates and yanked versions.
* **Checked by:**
  * Unit tests with invalid manifests: unknown field, `..` in a path, absolute path, build metadata, name without a namespace,
    dependency without a namespace, duplicate key, YAML alias, YAML merge key, missing `README.md`, an archive with a file not listed in `files` (other than `manifest.yaml`) or missing a listed one.
  * A unit test with a YAML tag that would run Python code in an unsafe loader: it must be rejected.
  * Ruff's flake8-bandit ("S") security rules in CI, including S506 `unsafe-yaml-load`, which flags unsafe `yaml.load`
    calls[^ruff]. It doesn't check our own loader class, so the unit test above is what protects that.

[^semver]: https://semver.org/ (Semantic Versioning 2.0.0; rules 2, 3, 9, 10; checked 2026-12-17)
[^pyyaml]: https://pyyaml.org/wiki/PyYAMLDocumentation ("It is not safe to call yaml.load with any data received from an untrusted source"; checked 2026-12-17)
[^pydantic-config]: https://pydantic.dev/docs/validation/latest/api/pydantic/config/ (`extra='forbid'`; checked 2026-12-17)
[^ruff]: https://docs.astral.sh/ruff/rules/unsafe-yaml-load/ (S506, derived from flake8-bandit; checked 2026-12-17)
