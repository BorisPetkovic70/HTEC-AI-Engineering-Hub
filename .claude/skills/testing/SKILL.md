---
name: testing
description: Write and run tests for the HTEC AI Engineering Hub (registry, portal, manifest, htec-ai CLI). Decides when to write the failing test first (TDD) and applies our pytest, PostgreSQL, storage and CLI test conventions. Use when implementing a feature or acceptance criteria, fixing a bug, or adding or reviewing tests, e.g. "write tests for X", "add tests", "do this with TDD", "test first", "fix this bug", "implement publish", "is this tested enough?", "why does this test fail?".
---

# Testing

Write the tests a change needs, in the right order. This skill doesn't write specs or make design decisions: if the
expected behaviour is unclear, ask before testing a guess.

## 1. Test first or test after?

| Code | When to write the test |
|---|---|
| **Rules:** manifest validation, version ordering, permissions, publishing and immutability, checksums, archive unpacking, where adapters place files | First (section 2) |
| **Bug fixes**, in any code | First (section 3) |
| **Glue:** templates, route wiring, seed data | After, in the same PR |
| Constants, docs, behaviour that belongs to a library | No test |

If unsure, ask: "could a bug here publish, install or overwrite something it shouldn't?" If yes, it's a rule.

Why rules go first: a test written after the code tends to confirm what the code does, not what the ADR says.

## 2. Rules: failing tests, pause, then code

1. **Collect the expected behaviours** for the PR you're building: the acceptance criteria its spec lists for it
   (`docs/specs/`), the "Checked by" list of the ADR that covers it (`docs/adr/`), and "Rules the diagram can't show"
   in `docs/design/domain-model.md`. Every "Checked by" test for behaviour in this PR is required.
2. **Write the tests for all of the PR's rules.** For each test, name the bug it would catch; if you can't, drop
   it. If the list is too long to review in one sitting, suggest splitting the PR. Add only a stub, so that tests
   don't fail on an import error: a function that raises `NotImplementedError`, or a Pydantic model with typed fields
   and no rules.
3. **Run them and read each failure.** They must fail because the behaviour is missing, not because of a typo or a
   broken fixture. A test that already passes is testing something else, so fix it. The exception is "valid input is
   accepted" on a Pydantic stub: it passes from the start, and later catches rules that are too strict.
4. **Pause once per PR.** Show the table below, grouped by rule, with the behaviours you left out and why. Wait
   for the author's OK: this is the cheapest moment to catch a misunderstanding.

   | Rule | Behaviour | Test | Fails now because |
   |---|---|---|---|
5. **Write the simplest code that passes, one rule at a time.** If an approved test turns out to be wrong, say so and
   ask. Don't quietly change it to match the code.
6. **Refactor while the tests are green.** Remove duplication, improve names, split long functions. Don't add
   behaviour in this step, and run the tests after each change: if one fails, you know exactly which change did it.
7. Finish with section 8.

## 3. Bug fixes

1. Write a test that reproduces the bug, before touching the code. It must fail in the way the bug report describes. If
   it passes, you haven't reproduced the bug yet, so a fix would be a guess.
2. Fix the cause, and see the test pass. No pause is needed.
3. Keep the test, named after the correct behaviour (`test_latest_version_is_highest_semver`, not `test_bug_12`), so
   the bug can't return unnoticed. Then run the package's other tests.
4. Stop and ask if the fix would change a rule in an ADR, or if the ADR says the current behaviour is correct.

## 4. Choose the test level
Before writing a test, ask: which part of the system enforces this rule? Use the smallest
test that includes that part.

- Enforced in Python code (e.g. manifest field rules): test that code directly. No database, no app.
- Enforced by PostgreSQL (unique, foreign key, lock, rollback): use the real database.
  A fake database can't catch a missing constraint.
- Enforced on disk (unpacking, installing): use a real folder in `tmp_path`.
- Routes and CLI commands: one or two tests that check they call the rule and show the right error.
  Don't repeat every rule case there.
- Whole flows (publish → install → use): only for the few the product can't work without.

Don't repeat every unit case through the API: 20 invalid manifests are 20 unit cases plus one API test. There is no
target ratio between test types; the mix is a result.

## 5. Writing good tests

- **Three steps:** set up, do one thing, check the result, with a blank line between them.
- **One behaviour per test.** Several asserts are fine if they describe the same result. If the name needs "and", split
  it: when it fails, the name should tell you what broke.
- **Name the behaviour:** `test_rejects_name_without_namespace`, not `test_name` or `test_works`.
- **Check results, not calls.** Look at the row, file, response or output, not at which internal function ran.
  Otherwise refactoring breaks tests although nothing is wrong.
- **Keep each test readable on its own**, even if that repeats a few lines. Values that matter to the result stay
  visible in the test; only boring setup goes into fixtures.
- **Real parts first,** then a fake (a small working version), then a stub (fixed answers), and a mock (checks calls)
  last. Use a stand-in only for something slow, random or outside our control, or to force a failure.
- **Write expected values by hand.** For a checksum, use a literal or call `hashlib` in the test. A test that gets its
  expected value from our own function passes even when that function is wrong.

Avoid:

| Problem | Why it hurts | Instead |
|---|---|---|
| Depends on timing or test order | Fails at random, so people stop trusting the tests | Each test sets up its own data; no `sleep` |
| Tests the library (Pydantic, FastAPI) | Its authors already do | Test the rule we added |
| Compares a whole page or JSON dump | Breaks on every change, and nobody reads the diff | Check the values that matter |
| Vague check (`assert result`) | Passes with a wrong result | Compare with the exact value |
| Skipped to get a green run | Hides a real bug | Fix it, or delete it and say why |

Read [references/pytest-patterns.md](references/pytest-patterns.md) when writing the first test of a kind (API, portal
page, CLI, archive, forced failure) or when deciding whether to replace a real part.

## 6. Conventions

- **Location:** `packages/<package>/tests/test_*.py`. Follow `packages/registry/tests/test_registry_smoke.py` for the
  API (`create_app()` + `TestClient`) and `packages/cli/tests/test_cli_smoke.py` for the CLI (`CliRunner`).
- **Shared setup goes in `conftest.py` as fixtures.** Our pytest import mode (`importlib`) doesn't let test files
  import each other. If a helper needs arguments, make a fixture that returns a function.
- **Real PostgreSQL, never SQLite or a mock.** We rely on arrays, JSONB and advisory locks, and a mocked database only
  proves what the mock was told to say.
- **Local-folder `Storage`**, never a real git host (ADR-0003).
- **Hosts:** use `registry.example`. `make check-hosts` scans test files too, so a real git host fails CI.
- **Never touch the real home folder.** Pass `tmp_path` folders as project and home, so a test can't write to the
  developer's own `~/.claude`. If the code offers no way to pass them, change the code.
- **Synthetic data only**, with namespaces like `@embedded` and `@ana`.

## 7. Traps in this project

**Invalid manifests.** Start from a valid manifest, change one field, and check which field was rejected. Otherwise a
test for `..` in a path can pass only because `README.md` was missing too. (Names are illustrative.)

```python
@pytest.mark.parametrize(
    ("field", "bad_value"),
    [
        ("name", "cpp-code-review"),  # no namespace
        ("version", "1.0.0+build1"),  # build metadata
        ("files", ["README.md", "../secrets.txt"]),  # leaves the package folder
    ],
)
def test_rejects_invalid_field(
    valid_manifest: dict[str, object], field: str, bad_value: object
) -> None:
    with pytest.raises(ValidationError) as error:
        Manifest.model_validate(valid_manifest | {field: bad_value})

    assert {e["loc"][0] for e in error.value.errors()} == {field}
```

**Schema changes.** Keep a complete manifest for every supported `schema_version` and test that it stays valid.

**Rejected actions.** Check the error and that nothing changed: no new row, no new file, old bytes intact. Cover
another user publishing to a namespace, and republishing an existing version.

**Publishing in steps.** Make each step fail, not just the first (ADR-0003 has the order). The easy one to miss: the
push succeeds but the database commit fails. Retrying with the same bytes must work; different bytes must be refused.

**Simultaneous publishes.** Use two database connections. PostgreSQL gives a connection a lock it already holds, so
with one connection the test passes even if locking is broken. These tests also need real commits, so they can't use
a fixture that rolls everything back, and must clean up after themselves. Control the order by holding the lock from
the second connection, not with `sleep`, which makes tests flaky.

**Malicious archives.** Build them in the test with `tarfile`. Check that extraction is refused and that nothing was
written outside the target folder.

**Installing.** Test that an existing user file is unchanged after a refused overwrite, and that a checksum mismatch
leaves nothing installed.

## 8. Before saying it's done

- **Code that existed before its test:** break the line briefly, check that a test fails, and restore it. This replaces
  having seen the test fail first.
- **Look for gaps:** would a test fail if a check were removed, a condition reversed, or an empty result returned?
- **Run one test while working** (`uv run pytest <file>::<test>`), then `make ci` once at the end.
- **Report** what was tested, what was left out and why, and every failure, including ones you didn't cause. Never
  skip or weaken a test to get a green run.


## 9. Not built yet

Replace each item with a link to the real file once it exists.

- **PostgreSQL fixture:** the first feature that needs the database adds `testcontainers` and a fixture in
  `packages/registry/tests/conftest.py`. Start one container per test run, create the tables with the Alembic
  migrations (so they get tested too), and roll back after each test with SQLAlchemy's
  [external transaction recipe](https://docs.sqlalchemy.org/en/21/orm/session_transaction.html#joining-a-session-into-an-external-transaction-such-as-for-test-suites).
- **Git `Storage`:** test it against a local bare repo in `tmp_path`, so no network or credential is needed.

## Sources

Ideas adapted from two MIT-licensed skills:
[superpowers](https://github.com/obra/superpowers) (Jesse Vincent): checking why a test fails, naming the bug, breaking code to check tests.
[agent-skills](https://github.com/addyosmani/agent-skills) (Addy Osmani): reproducing bugs first, refactoring, good-test rules, test patterns.
