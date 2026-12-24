---
name: spec-feature
description: Turn one feature of the HTEC AI Engineering Hub (registry, portal, htec-ai CLI) into a short spec with rules, error cases and acceptance criteria, split into small PRs. Use before building a feature that has no approved spec in docs/specs/, e.g. "write a spec for X", "spec the search feature", "let's plan publishing", "what are the acceptance criteria for X?", "split this feature into PRs", "I want to start on X". Not for bug fixes, refactoring or restyling (no new behaviour), and not for architecture decisions (use htec-adr).
---

# Feature spec

Turn one feature into a short spec in `docs/specs/` that the author approves before any code exists. This skill writes
only the spec. Tests and code come afterwards, with the testing skill.

## 1. Does it need a spec?

Ask: will someone be able to do something new, or will a rule change?

- **No** (bug fix, refactoring, restyling, dependency update, docs): say so in one sentence and skip the spec. Bug
  fixes go straight to the testing skill.
- **Yes:** write one. A small feature gets a small spec, with one line per section.
- **Yes, but it's several features:** if parts could be released and used separately, list them in build order and let
  the author pick one. Each part gets its own spec.
- **It already has a spec:** if the status is `draft` or `approved`, update that file. If it's `done`, write a new
  short spec that links to the old one and covers only the change, including what must stay the same.

## 2. Read, then sort the open questions

Read the ADRs the feature touches (also their "Checked by" and "Follow-ups" lists), `docs/design/domain-model.md`,
related specs and the existing code. If the project plan is available locally, use it to understand the scope.

Then sort each open question:

| Kind | Example | What to do |
|---|---|---|
| Already decided | Archive format | Link to the ADR |
| Easy to change later, affects one part | Page size, sort order, a message | Ask the author, and record the answer in the spec |
| Hard to change later, or affects several parts | How users log in | Stop: it needs an ADR |

If it's unclear which of the last two applies, use section 1 of the `htec-adr` skill, or ask the author.

**When an ADR is missing,** name the decision, explain which part of the feature it blocks, and suggest `htec-adr`.
Don't pick an answer inside the spec: nobody would look for it there, and it would skip the mentor's review. If part of
the feature doesn't depend on that decision, offer to spec that part now.

An ADR that is still `proposed` can be used. Write "(proposed)" next to its link, so it's clear the spec may change.

## 3. Ask before writing

Send one message with your assumptions and the questions that would change the spec, each with a recommended answer.
Wait for the reply. A wrong guess costs one sentence now and a rewritten PR later.

## 4. Write the spec

Save it as `docs/specs/<verb-object>.md`, e.g. `docs/specs/publish-version.md`, using this template:

```markdown
# Spec: [Feature]

* Status: draft
* Date: [YYYY-MM-DD]
* Builds on: [links to ADRs, the domain model and earlier specs]

## What and why
[Two or three sentences: who can do what, and why they need it.]

## Inputs
| Input | Required | Allowed values |
|---|---|---|

## Rules
[What must always be true. Link to an ADR rule instead of copying it.]

## Error cases
| Situation | What the user sees | What must not change |
|---|---|---|

## Acceptance criteria
* AC1: [One concrete example with real values and one visible result.]

## Small decisions
| Question | Answer | Why |
|---|---|---|

## Out of scope
* [What]: [why not now, or where it will be handled]

## PRs
### 1. [Title]
* Covers: AC1, AC2
* Done when: [something you can run, open or show]
* Needs: [an earlier PR, or "nothing"]
* Docs: [files to update, e.g. README for a new command, or "none"]
* Size: [estimated changed lines]
```

**Rules and criteria are different things.** A rule is always true ("a published version never changes"). A criterion
is one example that proves it ("publishing `@ana/git-helpers` 1.0.0 a second time is refused, and downloading 1.0.0
still returns the first bytes"). Every rule and error case needs at least one criterion.

**Make criteria checkable.** Two people should agree on whether it passed.
- Unclear: "Search works well."
- Checkable: "Searching `cpp` lists `@embedded/cpp-code-review` and doesn't list `@ana/git-helpers`."

**Look for error cases** by going through this list, and keep the ones that apply:
- invalid, missing or very large input
- something that doesn't exist, or an empty result
- not logged in, or logged in as someone without permission
- the same action done twice, or by two people at once
- a failure halfway through, when the feature saves something
- content from a package shown or unpacked: it's untrusted, even when its author is logged in

**Include the ADR's "Checked by" tests** that belong to this feature as criteria.

**Specs are public.** Use synthetic data and no real hosts. Don't link to the project plan or to private notes, and
name features instead of milestone codes, because readers may never see the plan.

## 5. Split it into PRs

- **Slice by behaviour, not by layer.** "List packages, in the API and on the page" can be shown to someone. "All
  database models" can't, and mistakes in it stay hidden until something uses it.
- **Exception:** a small foundation PR (tables, a shared model) is fine if the next PR uses it. It may cover no
  criterion. Then "Covers" names the ADR or domain-model rules it enforces, so the testing skill still has something to
  test.
- **Under about 400 changed lines, tests included.** Tests are often half of that. Lock files don't count.
- **An "and" in the title** often means it's two PRs.
- **Each PR leaves `main` working**, and the riskiest part comes as early as its dependencies allow.
- **"Done when" is specific to the PR.** The Definition of Done in `CLAUDE.md` applies to every PR, so don't repeat it.

## 6. Check, get approval, hand over

1. Check that every rule and error case has a criterion, every criterion is covered by a PR, and no open question is
   left.
2. Show the author the acceptance criteria, small decisions and PR list, and ask for approval. Stop there. This is the
   only review of the spec, so don't start building in the same turn.
3. After approval, set the status to `approved` and hand over one PR at a time:
   "Next: use the testing skill on PR 1 of `docs/specs/<name>.md`, covering AC1 to AC3."

## 7. While building, and after

- If the behaviour has to change, update the spec and get the author's OK before changing the code.
- Put new ideas under "Out of scope", so the feature doesn't grow while it's being built.
- The last PR sets the status to `done`. After that the spec is a record and isn't edited: the code and tests show how
  the feature works now.

## General habits

- Aim for one or two pages. If it's much longer, the feature is probably several features.
- Prefer an example with real values to a description.
- Say what you don't know instead of filling the gap.
- Describe what the user gets, not how the code will do it. Class and function names belong in the PR.

## Sources

Ideas adapted from the MIT-licensed [agent-skills](https://github.com/addyosmani/agent-skills) (Addy Osmani):
stating assumptions, checkable criteria, deferred ideas and change specs (`spec-driven-development`); slicing by
behaviour and task size checks (`planning-and-task-breakdown`).
