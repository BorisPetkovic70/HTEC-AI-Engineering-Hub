---
name: "htec-adr"
description: "Create, review, or supersede Architecture Decision Records (ADRs) for the HTEC AI Engineering Hub in /docs/adr using a lean Nygard + Options format (Context, Options, Decision, Consequences). Use when documenting non-trivial technical decisions (e.g., tech stack, manifest schema, host-agnostic storage, adapter design, versioning, auth, or security), deciding whether a decision needs an ADR, or superseding an existing ADR."
---

# HTEC AI Engineering Hub — ADR Skill

Create short, high-signal Architecture Decision Records (ADRs) in `/docs/adr` following the project's **Context → Options → Decision → Consequences** format.

## 1. Decide whether it needs an ADR

**Write one when the decision:**

- will leave future developers asking "why was it done this way?"
- affects system structure, external interfaces, security, or more than one part of the system (portal, registry API, storage, CLI, adapters)
- is costly or risky to reverse
- involved real trade-offs between options

Typical cases here: tech stack, manifest schema, host-agnostic package storage, adapter architecture, versioning/immutability, authentication.

**Skip it when the decision:**

- is tiny, self-contained, and low-risk
- is already covered by a linter, a standard, the project plan, or an existing ADR
- is temporary: a workaround, proof of concept, or experiment

If it is unclear, ask what the decision is and who will need to understand the "why" later. If no ADR is needed, say so and stop.

## 2. What makes a good ADR

- **Rationale:** it explains the reasons, not just the outcome: the context, the pros and cons of each option, and cost against benefit.
- **Specific:** one ADR, one decision. If a draft keeps growing, it is probably several decisions. Split them into separate ADRs and link them.
- **Timestamped:** the record has a date, and so does any fact that can go stale, such as prices, limits, tool versions, or scaling numbers.
- **Immutable:** once accepted, the original content is not rewritten. See section 8.

## 3. Gather the input first

Read the existing ADRs and any code the decision touches. Then ask the author only for what is missing: the problem, the realistic options, their preference and why, and anything the mentor has already decided.

The reasoning must be the author's, because they have to defend it in review. Do not invent options that were "considered", reasons, or mentor approval. If the author has no preference yet, compare the options and let them choose. Mark gaps with `TODO:`.

Check claims about tools (versions, licences, limits) against official documentation, and link the source.

## 4. File location and naming

- **Directory:** `/docs/adr/`
- **Filename:** `NNNN-imperative-kebab-case-title.md`
- **Numbering:** find the highest existing 4-digit prefix and add 1. Never reuse a number.
- **Reserved by the project plan:** `0001-choose-tech-stack.md`, `0002-define-manifest-schema.md`, `0003-design-host-agnostic-storage.md`. Every other ADR starts at 0004 or later, even if these are not written yet.

## 5. Project guardrails

Check every ADR against these before finalizing. The first applies always, the others where relevant. If an option breaks one, say so in its cons.

- **Public-safe only:** the repo starts public on GitHub. Never include proprietary information, internal URLs, credentials, or client data.
- **Host-agnostic:** decisions touching package storage or repos must not hard-code `github.com`, so that moving to internal Bitbucket is a config swap, not a rewrite.
- **Tool-agnostic seam:** keep shared logic (CLI/registry) separate from tool-specific logic (Claude Code / Codex adapters).
- **Security and invariants:** account for untrusted manifests/uploads, checksum integrity, and immutable published versions.
- **Realistic scope:** the core (browse, publish, download, CLI install) must be deliverable by an intern within the 2–3 month project.

## 6. ADR template

Copy this skeleton, fill in the brackets, and keep it concise:

```md
# ADR-NNNN: [Short title of solved problem and solution]

* Status: proposed
* Date: [YYYY-MM-DD]
* Deciders: [e.g., Boris Petković, Mentor]

## Context

[The situation, the key constraints and drivers, and the specific problem being solved.]

## Options

* **[Option 1]:** [Brief description + key pros/cons]
* **[Option 2]:** [Brief description + key pros/cons]
* **[Option 3]:** [Brief description + key pros/cons]

## Decision

Chosen option: **[Option 1]**, because [clear, direct justification tied to the constraints in Context].

## Consequences

* **Easier / Improved:** [What this unlocks or simplifies]
* **Harder / Trade-offs:** [New complexity, limitations, or costs we accept]
* **Follow-ups:** [ADRs or work this now requires, or "None"]
* **Checked by:** [Optional: the test, CI check, or review question that shows we still follow this]
```

## 7. Writing each section

### Context

- Explain the actual situation and priorities, not just the technical problem. "We needed a database" is not enough: say which feature needs it and what limits the choice. Name the feature, not a milestone code (e.g. M4): readers may never see the plan.
- Name the forces in tension, for example quick MVP delivery against long-term portability.
- Include the team's skills and available time when they affect the decision. "The author already knows Python" is a valid driver.
- Keep it to one short paragraph, two at most.

### Options

- List two or three realistic options, including the simplest one.
- Give every option at least one real advantage and one real drawback.
- Tie pros and cons to this project's needs (MVP scope, maintainability, portability), not generic textbook points.

### Decision

- State the chosen option plainly, without hedging.
- Justify it with the constraints already in Context. If a new reason appears here, add it to Context too.

### Consequences

- Cover what becomes easier **and** what becomes harder. An ADR with no downside is incomplete.
- Name any follow-on ADRs. One large choice often triggers several smaller ones.
- Where the decision can be checked automatically, say how. Example: "We stay host-agnostic" can be checked by a CI step that fails if `github.com` appears outside config.
- If the author wants to compare the decision with what actually happened, note a review date, such as one month later.

## 8. Status, changes, and superseding

Status is one of `proposed`, `accepted`, `rejected`, `deprecated`, or `superseded by [ADR-NNNN](NNNN-file-name.md)`.

- New ADRs start as `proposed` and can be edited freely during review.
- Change the status to `accepted` only when the author says the mentor has approved it.
- Never silently rewrite an accepted ADR. If new facts appear but the decision stands, add a dated note at the end.

When the decision itself changes:

1. Create a new ADR with the next free number.
2. At the top of its Context, write `Supersedes [ADR-XXXX](XXXX-file-name.md)`.
3. When the new ADR is accepted, change only the old ADR's Status, to `superseded by [ADR-NNNN](NNNN-file-name.md)`.

## 9. Check before review

- Is the problem clear to someone who wasn't in the discussion?
- Were the alternatives really considered, and are the trade-offs stated?
- Does the decision follow from the Context?
- Does it pass the guardrails in section 5?
- Are all `TODO:` markers resolved, or listed for the author?
- After shortening or rewording: are all conditions, numbers and doubts still there? "Usually works" must not become "works".

When asked to review an ADR, use the same questions and group the feedback as `[blocking]`, `[should-fix]`, `[nit]`, and `[praise]`, explaining the consequence of each point.

## 10. Git and PR workflow

- Create ADRs on a short-lived feature branch and open a small PR for mentor review.
- Use a conventional commit message: `docs(adr): add ADR-NNNN short-title`.
- Link to other ADRs and repo files with relative paths, so the links survive the move to Bitbucket.