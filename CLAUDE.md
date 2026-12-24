# HTEC AI Engineering Hub

An internal "npm for AI engineering resources": a **registry API + web portal** for publishing and browsing
versioned packages (skills, agents, workflows, templates), and a **CLI `htec-ai`** that installs them where the
target AI tool expects them (for example `.claude/skills/`) through per-tool **adapters**.

- Full plan (source of truth for scope and milestones M0–M7): `docs/HTEC-AI-Engineering-Hub-Intern-Plan.pdf`
  (local only, gitignored until the mentor approves publishing it).
- ADRs live in `docs/adr/` and are written with the `htec-adr` skill (`.claude/skills/htec-adr/SKILL.md`).
  Reserved: 0001 tech stack, 0002 manifest schema, 0003 host-agnostic storage. 0004 repo layout; 0005 is auth.
- **ADR files are the source of truth for decisions.** This file only points to them; don't copy decision details here.
  Discussion notes (reasons, review points) live in `docs/notes/`; the AI mistakes log is `docs/ai-mistakes-log.md`.
  Both are **private and gitignored**: never link to them from ADRs, design docs or other pushed files.

## Current status (last updated 2026-12-24; keep this section short)
- **Milestone:** M0 (setup & design), nearly done. Merged into `main`: `chore/repo-setup` (uv workspace, tooling, thin
  CI); CI is green on GitHub. Still to merge, in this order: `docs/design-adr` (ADRs, ERD, CLAUDE.md), then
  `docs/custom-skills` (project skills, `code-reviewer` agent), which is built on it.
- **Mentor review:** the mentor is busy and lets Boris merge without waiting for his review. The ADRs stay `proposed`
  and the ERD a draft until he has reviewed them; this doesn't block M1.
- **ADR-0001** tech stack: `proposed`
- **ADR-0002** manifest schema: `proposed`
- **ADR-0003** storage: `proposed`
- **ADR-0004** repo layout: `proposed`
- **Domain model / ERD:** draft, `docs/design/domain-model.md`
- **Skills and agents:** drafts of `spec-feature`, `testing`, `review-pr` and the `code-reviewer` agent done (see "Ways of
  working"); not used on a real feature yet.

### Next steps
1. **Finish M0:** merge the two docs PRs above with a merge commit (not squash, because the branches are stacked), then
   protect `main` (require a PR and a passing `ci` check).
2. **Mentor review, when he has time** (after merging) of ADR-0001–0004 and the ERD. Ask the mentor: CLI/portal
   publishing vs PRs to a package repo; PyPI vs TestPyPI and package names (provisional: `htec-ai`,
   `htec-ai-manifest`, `htec-ai-registry`); does HTEC have an internal Python index? May the plan PDF be public
   (gitignored until then)?
3. **Next milestone (M1, read path):** choose a semver library (check docs first), SQLAlchemy models + Alembic
   migration from the ERD, seed ~10 synthetic packages, list/search/filter/detail APIs, portal pages.
   The manifest Pydantic model (ADR-0002) is its own PR.
   On the first low-risk PR (e.g. list/search), try writing the spec with Opus and the code with Sonnet, and note the
   model, cost, review findings and fix rounds. Keep Opus for risky code (publishing, auth, archives).
4. **Before the first publish** (of our CLI and manifest wheels):
   - give `htec-ai-manifest` a version range in the CLI and registry dependencies (inside the workspace there is
     none; a published wheel would accept any version);
   - add a `CHANGELOG.md` to `packages/cli` and `packages/manifest`, since people install these;
   - write a real `packages/cli/README.md` (install, first commands): it becomes the page on the package index, where
     its relative links don't work.
5. Follow-up ADRs: ADR-0005 auth (own accounts vs IdP/OIDC, namespaces and membership, CSRF); an adapter ADR
   (install support per type, folder naming for namespaced names, collisions); a package-lifecycle ADR (delete,
   deprecate + `replaced_by`/hidden, yank, update notices).
- Second specialized agent, still to choose: `security-auditor` (once publishing exists) or `fact-checker` (checks ADRs
  and docs against official documentation).
- Other TODOs: check whether Bitbucket renders Markdown footnotes and Mermaid; ask the mentor whether HTEC has a
  list of approved open-source licences. Pico CSS is unmaintained, so don't use it.

## Project guardrails (from the plan; apply always)
- **Public-safe:** the repo is public on GitHub first. No proprietary information, internal URLs, secrets or client data. Synthetic data only.
- **Host-agnostic:** never hard-code `github.com`. Hosts and URLs go in config, so moving to Bitbucket is a config swap.
  The same idea applies to CI: keep it "thin" (`make lint` / `make test`, with the logic in the Makefile).
- **Tool-agnostic seam:** shared CLI/registry logic stays separate from tool-specific adapters (Claude Code, Codex).
- **Security invariants:** manifests and uploads are untrusted; verify checksums; published versions are immutable.
- **Service layer:** business logic goes in plain functions, not in views or templates, so the portal can be swapped later.

## Ways of working (from the plan, plus our skills)
- Building a feature: `spec-feature` (spec and PR list) → `testing` (one PR at a time) → `review-pr` (starts the
  read-only `code-reviewer` agent; the author chooses what to fix) → open the PR.
- Before an ADR, spec or skill states how a tool behaves, run a small example or check the exact sentence in its docs.
  Try new rules on a real file from the repo.
- Skills and agents: start with the fewest steps, review rounds and tools that work. Don't repeat what `make ci` checks.
- Short-lived feature branches off `main`; small PRs (< ~400 lines); commits use Conventional Commits: `feat|fix|docs|style|refactor|test|chore`, optional scope.
- Definition of Done: acceptance criteria met, tests pass, lint and type checks clean, no secrets, inputs validated, docs updated.
- Review feedback is grouped as `[blocking]`, `[should-fix]`, `[nit]`, `[praise]`, each with its consequence.
