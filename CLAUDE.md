# HTEC AI Engineering Hub

An internal "npm for AI engineering resources": a **registry API + web portal** for publishing and browsing
versioned packages (skills, agents, workflows, templates), and a **CLI `htec-ai`** that installs them where the
target AI tool expects them (for example `.claude/skills/`) through per-tool **adapters**.

- Full plan (source of truth for scope and milestones M0–M7): `docs/HTEC-AI-Engineering-Hub-Intern-Plan.pdf`
  (local only, gitignored until the mentor approves publishing it).
- ADRs live in `docs/adr/` and are written with the `htec-adr` skill (`.claude/skills/htec-adr/SKILL.md`).
  Reserved: 0001 tech stack, 0002 manifest schema, 0003 host-agnostic storage. 0004 repo layout; 0005 is auth; 0006 is the API URL layout.
- **ADR files are the source of truth for decisions.** This file only points to them; don't copy decision details here.
  Discussion notes (reasons, review points) live in `docs/notes/`; the AI mistakes log is `docs/ai-mistakes-log.md`.
  Both are **private and gitignored**: never link to them from ADRs, design docs or other pushed files.

## Current status (last updated 2026-12-30; keep this section short)
- **Done: M0 (setup & design).** The uv workspace, tooling, CI, ADRs, ERD and project skills are merged into `main`; CI
  is green, and the `protect-main` ruleset requires a PR.
- **Now: M1 (registry read path: browse & search).** We follow
  [`docs/plans/browse-and-search.md`](docs/plans/browse-and-search.md). Read it before working on this feature: it has
  the progress table, tasks, decisions and known traps.
- **Next task:** review and merge PR 6a (package detail in the API), branch `feat/package-detail-api`. Then PR 6b (detail
  page) and PR 6c (database or server down). Their commits are listed in the plan.
- **Mentor review** of the ADRs and ERD is pending. The mentor lets Boris merge before it, so it doesn't block M1. The
  ADRs stay `proposed` and the ERD a draft until then.
- **ADR-0001** tech stack: `proposed`
- **ADR-0002** manifest schema: `proposed`
- **ADR-0003** storage: `proposed`
- **ADR-0004** repo layout: `proposed`
- **ADR-0006** API under `/api/v1`: `proposed` (0005, auth, isn't written yet)
- **Domain model / ERD:** draft, `docs/design/domain-model.md`
- **Skills and agents:** drafts of `spec-feature`, `testing`, `review-pr` and the `code-reviewer` agent done (see "Ways of
  working"); not used on a real feature yet.

### Next steps
1. **M1:** continue with the next task in the plan file.
2. **Mentor review, when he has time**, of the ADRs and the ERD. Ask the mentor: CLI/portal publishing vs PRs to a
   package repo; PyPI vs TestPyPI and package names (provisional: `htec-ai`, `htec-ai-manifest`, `htec-ai-registry`);
   does HTEC have an internal Python index? May the plan PDF be public (gitignored until then)? Are six type tabs fine
   instead of the plan's four? Is an LGPL-3.0 database driver (`psycopg`) OK?
3. **After M1:** ADR-0005 (auth), then the publishing spec. Keep Opus for risky code (publishing, auth, archives).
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
- Each milestone has a plan in `docs/plans/`. Every PR updates its progress table and the "Next task" line above.
- Before an ADR, spec or skill states how a tool behaves, run a small example or check the exact sentence in its docs.
  Try new rules on a real file from the repo.
- Skills and agents: start with the fewest steps, review rounds and tools that work. Don't repeat what `make ci` checks.
- Short-lived feature branches off `main`; small PRs (< ~400 lines); commits use Conventional Commits: `feat|fix|docs|style|refactor|test|chore`, optional scope.
- **Small commits: one idea each**, together with its tests; lint and tests pass at every commit. One idea matters more
  than the line count: about 150 changed lines is a guideline, not a limit, so a commit may go over it. Don't cut one
  idea in two to hit the number. If the subject line needs "and", it's probably two commits.
- Before coding a PR, list its commits in the plan. If they add up to more than ~400 lines, split the PR first. Stop after
  each commit until the author has committed it.
- Definition of Done: acceptance criteria met, tests pass, lint and type checks clean, no secrets, inputs validated, docs updated.
- Review feedback is grouped as `[blocking]`, `[should-fix]`, `[nit]`, `[praise]`, each with its consequence.
