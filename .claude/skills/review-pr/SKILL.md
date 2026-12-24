---
name: review-pr
description: Review a finished feature branch of the HTEC AI Engineering Hub before its PR is opened or merged. Prepares the diff and the spec, sends them to the read-only code-reviewer agent, checks its findings and lets the author choose what to fix. Use for "review this PR", "review my branch", "review PR 2 of the spec", "is this ready to merge?", "check my changes before I open the PR". Not for writing tests (use testing), docs-only branches, or explaining how code works.
---

# Review a PR

The `code-reviewer` agent starts with an empty context: it hasn't seen the conversation in which the code was written,
so it doesn't inherit its assumptions. It also has no shell. This skill gives it what it needs and handles the result.

For a general bug hunt without a spec, the built-in `/code-review` is enough. This one checks our specs, ADRs and
domain model.

## 1. Check that it's ready

- The branch isn't `main`, and the work is committed. The review names exact commits, so uncommitted changes would be
  judged without being part of the PR. If there are any, give the author the commit command and wait.
- `make ci` passes. If it fails, stop and show the failure: reviewing broken code wastes a round.
- Only docs changed? Say this skill isn't needed.

## 2. Save the diff

Use a new folder outside the repo (the session's scratch folder, or `mktemp -d`). `BASE_BRANCH` is `origin/main`,
or the parent branch if this one was built on top of another PR.

```bash
git fetch origin
BASE=$(git merge-base "$BASE_BRANCH" HEAD)
{ git log --format='%h %s%n%b' "$BASE"..HEAD; git diff --stat "$BASE" HEAD; } > "$OUT/summary.txt"
git diff -U10 "$BASE" HEAD -- . ':(exclude)uv.lock' > "$OUT/changes.diff"
git diff "$BASE" HEAD -- uv.lock > "$OUT/lock.diff"
git diff --shortstat "$BASE" HEAD -- . ':(exclude)uv.lock'
```

- If `lock.diff` is empty, delete it and leave it out of the message below.
- If `changes.diff` is empty, the base is wrong. Find out why before continuing.
- Over about 400 changed lines: tell the author, suggest where to split, and ask whether to review it anyway.

## 3. Start the reviewer

Start the `code-reviewer` agent with this message. Don't change files or switch branches until it's done, because it
reads the working folder.

```text
Repository root: <path>
Base: <sha>   Head: <sha>
Review folder: <path>   (changes.diff, summary.txt, lock.diff)
Spec: docs/specs/<name>.md, PR <n>, covering <AC1, AC2>
Deliberate choices: <decisions the author made that aren't in the spec, or "none">
```

- **No spec** (a bug fix, a foundation PR): replace the spec line with the expected behaviours, or the ADR and
  domain-model rules it implements.
- **Give facts, not opinions.** "Pre-releases are left out on purpose" helps. "This part is fine" hides problems.

## 4. Check the findings

The reviewer can be wrong. For each `[blocking]` and `[should-fix]` finding, open the lines and follow the described
failure yourself. If you disagree, keep the finding and add your reason: the author decides, so nothing disappears
silently.

## 5. Let the author choose

Show the verdict, the criteria table, "Not checked", and then the findings. For each finding explain in plain words
what goes wrong and why it matters, and recommend one of: fix now, fix later, or decline. Then ask which to fix, and
change nothing before the answer. Reading and judging findings is how the author stays in charge of code an AI wrote.

## 6. Fix

- Wrong behaviour: follow "Bug fixes" in the testing skill, so a failing test comes first. For a **suspected** finding,
  that test also shows whether the bug is real. If it passes, tell the author and drop the finding.
- Missing or weak test: add it, then briefly break the code to see it fail.
- A finding that shows the spec or an ADR is wrong: ask the author before changing either.
- Anything postponed goes into the PR description or an issue, or it will be forgotten.

Then run `make ci` and give the author the commit command.

## 7. Second round, only for risky fixes

One round is the default. Fixes are new code that nobody has reviewed, so do a second round if a fix:

- touches permissions, login, publishing, storage, archives, installing or showing package content, unless it's only a
  few lines and has a test that failed before it and passes now, or
- is large, or changes behaviour beyond the finding it solves.

Otherwise the failing-then-passing test and `make ci` are enough. Tell the author which applies and why.

For the second round, use the previously reviewed commit as `BASE`, so the diff holds only the fixes. Start a new
`code-reviewer`, and add the earlier findings with what was done about each.

Stop after two rounds. If something is still blocking, the problem is probably the spec or the design, so talk it
through with the author.

## 8. Finish

Give the author a line for the PR description, so the human reviewer knows what was already checked:

> AI review: 1 round, 1 blocking and 2 should-fix fixed, 1 declined (reason). Not checked: page on mobile.

The verdict is advice. `make ci` and a human reviewer decide whether the PR is merged.

## Sources

Ideas for this skill and the `code-reviewer` agent are adapted from two MIT-licensed projects:
[agent-skills](https://github.com/addyosmani/agent-skills) (Addy Osmani): review areas, tests first, severity labels,
dropping disproved findings, security and performance checks.
[superpowers](https://github.com/obra/superpowers) (Jesse Vincent): a separate reviewer with prepared context, fixed
commits, judging what the spec leaves out, listing what was set aside.
