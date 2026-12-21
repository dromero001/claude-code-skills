---
name: test-gaps
description: Judge whether the tests of a change are good enough - list the behaviours the change promises, map every changed function to the tests that exercise it, run a mutation check on the changed lines only (does any test fail when a changed line is made wrong?), and review the tests for weak assertions, over-mocking, missing boundary, error and empty cases and flaky patterns - ending with the smallest missing test for each gap and a verdict ADEQUATE or GAPS. Use when reviewing the tests of a pull request, branch or commit, when asked whether a change is tested enough or which tests are missing, before accepting a change as tested, or when acting as the tester of a team. For writing tests while coding, use test-first instead.
---

# Test gaps

"The tests pass" says nothing about whether they would fail if the change were wrong. A test earns its place only
by turning red when the behaviour it guards breaks. So the question for every behaviour of the change is: **if this
were broken - or deleted - would any test fail?** This skill answers it with evidence: what the change promises, which
tests reach it, which deliberate small bugs the tests let through, and what the tests cannot see.

**Start with the evidence, not with an opinion.** As soon as you know where the diff is, run the two scripts from
the project root - they take seconds on a small change - and keep their output for the report:

```bash
python <this skill>/scripts/map_tests.py . --diff <diff file>      # or: --git main...HEAD
python <this skill>/scripts/mutate_diff.py . --diff <diff file>    # or: --git main...HEAD
```

Run each one as a command of its own, with the scripts' full path - no `cd … &&`, no shell variables, no chaining -
so that a permission rule for this skill's scripts matches it. Reading the tests is still required (step 4), but a
judgement made without this output is a guess.

## 1. List the behaviours the change promises

Read the description of the change (ticket, pull request, `CHANGE.md`, commit messages) and the diff, and write a
numbered list of observable behaviours: an input or situation, and the output or effect that must follow. Add the
cases the description implies even when it does not spell them out:

- **Boundaries** - every limit it names ("from 100 units", "within 14 days", "at most 5 per customer"): the value at the limit and
  its neighbours on each side; first and last page; inclusive or exclusive ends of ranges and dates.
- **Errors** - every rejection, exception or refusal, and that nothing was changed, written or sent when it happens.
- **Empty and degenerate input** - none, zero, empty list, one element, missing optional values.
- **Effects** - every record, message, event or call the description requires (an email, an event, a ledger entry).
- **Time, order and concurrency** - expiry at exactly the limit, repeated calls, retries, idempotency, ordering -
  only when the description or the domain makes them part of the behaviour.

This list, not line coverage, is what the tests are judged against. When the description is missing or vague, say so
and judge against the behaviours the diff itself introduces.

## 2. Map the change to its tests

Run both scripts (this step and the next) even when the change looks small enough to judge by reading: they take
seconds on a small change, and they show what reading misses - a test that never reaches the code, a line that can be
wrong with every test green. Run them from the project root, passing the project as `.`.

```bash
python <this skill>/scripts/map_tests.py <project> --diff change.diff          # a diff whose changes are already applied
python <this skill>/scripts/map_tests.py <project> --git main...HEAD           # a branch; default: uncommitted changes
```

For each changed function or method it lists the test cases that call it (**DIRECT**), reach it through one caller
(**INDIRECT**), only replace it with a mock or patch (**MOCKED-ONLY** - no test runs its real code), or none
(**UNTESTED**), plus the changed lines outside any function and the tests the diff itself changed. It reads Python,
Java, Kotlin, C#, JavaScript and TypeScript by names, imports and call sites, so dependency injection, reflection and
same-named functions can fool it: open the tests it names and confirm.

A behaviour from step 1 that lives in an UNTESTED or MOCKED-ONLY function is a finding. INDIRECT is a reason to check
that the caller's test actually takes the changed branch.

## 3. Run the tests, then the mutation check

Run the project's tests first; they must pass. A red suite is the first finding, and mutation results on it mean
nothing.

```bash
python <this skill>/scripts/mutate_diff.py <project> --diff change.diff --dry-run                       # list the mutants
python <this skill>/scripts/mutate_diff.py <project> --diff change.diff                                 # test command detected
python <this skill>/scripts/mutate_diff.py <project> --git main...HEAD --test-cmd "<the relevant tests>" --max-mutants 30 --timeout 120
```

It makes small, classic bugs **only on the lines the change added** - `<` ↔ `<=`, `==` ↔ `!=`, negated conditions,
`and` ↔ `or`, a returned value replaced by a constant or `None`/`null`, a call statement removed, a `raise`/`throw`
removed, `+` ↔ `-`, `*` ↔ `/`, an integer moved by one - applies each one alone to a throw-away copy of the project,
runs the tests with a timeout and reports each mutant as KILLED (a test failed), SURVIVED (every test still passed),
TIMEOUT (counted as detected) or INVALID (did not parse or compile; ignored). The project itself is never written.
On a slow suite, pass a `--test-cmd` that runs only the tests of the changed module and keep the budget small.

Judge every SURVIVED mutant - this is the core of the skill:

- **A real gap**: the line can be wrong with every test green. Name the behaviour it breaks (from step 1) and the
  smallest test that would kill it; the report's hint says what that test must assert.
- **An equivalent mutant**: the mutated code behaves the same for every input (`if n <= 0: return 0` before
  `return n * rate` - with `<` instead, n = 0 still gives 0; `4 + n * 0` vs `4 - n * 0`). Not a gap - but say
  *why* in one line; "probably equivalent" without a reason is not allowed.
- **Behaviour nobody promised** (a return value no caller uses, the wording of a log line): not a gap unless step 1
  needs it; mention it at most as low.

Several survivors on the same behaviour are **one** finding. A killed mutant proves a test notices *that* bug, not
that the tests are good: mutation cannot see a case the code does not handle at all, nor a test that passes for the
wrong reason. Step 4 covers that.

## 4. Review the tests - what the scripts cannot see

Read every test of the change against this list; each failure is a finding.

**Assertions that cannot fail**
- Only "something came back": `assertIsNotNone`, `assertTrue(result)`, `toBeDefined()`, `toBeTruthy()`, `!= null`;
  only "no exception"; a loose comparison (`total < 80`) where the description gives an exact value.
- The expected value computed with the same formula as the production code, or copied from its output.
- One field of a result checked when the description promises several.

**Mocks**
- The code under change (or the function it changed) is mocked or patched, so the test asserts what the mock
  returned: it tests the mock. The real code needs its own test.
- A stub returns exactly the value the test then asserts, through code that does nothing to it.
- Interactions verified (`verify`, `assert_called_with`) where the description promises an outcome, and the outcome
  is not checked - or the reverse: a required effect (an event, an email, a ledger entry) never verified.

**Missing cases** - every boundary, error, empty and effect case from step 1 that no test exercises.

**Coupling to the implementation** - assertions on private fields, the order of internal calls, exact log lines or
SQL text: they break on a harmless refactor and often miss the behaviour.

**Flaky patterns** - `sleep` to wait for time to pass; the real clock (`time.time()`, `datetime.now()`,
`Date.now()`, `System.currentTimeMillis()`, `LocalDateTime.now()`) where the code accepts a time or a clock;
randomness without a fixed seed; real network, ports or shared files; tests that depend on the order they run in or
on state another test leaves (module globals, class-level fixtures, a shared database row); timeouts tight enough to
fail on a slow machine.

**Would it fail if the feature were removed?** Imagine deleting the new code of the main behaviour (the
`remove-call`, `remove-raise` and `return-value` mutants do exactly that for single lines). If no test would turn
red, that is a high finding.

## 5. Report

```markdown
# Test gaps - <change>

Behaviours promised: <n> (source: <ticket | description | diff only>)
Map: `map_tests.py …` → <n> direct, <n> indirect, <n> mocked-only, <n> untested
Tests: `<command>` → <n> passed
Mutation: `mutate_diff.py …` → <killed>/<valid> killed, <n> survived: <n> real gaps, <n> equivalent

## Findings (most severe first)
1. **[high] untested boundary** `loyalty/points.py:12` - a purchase of exactly 100 units (the description: "from
   100 units") is never tested; the mutant `>=` → `>` survives.
   Smallest test: `test_exactly_100_units_earn_the_bonus`: `bonus_points(100) == 50`.
2. **[medium] weak assertion** `tests/test_invoice.py:21` - `assertIsNotNone(invoice)` passes for any amount;
   mutant `-` → `+` survives. Smallest test: `build_invoice(order).total == Decimal("90.00")`.

## Equivalent mutants (not gaps)
- `stock/reorder.py:7` `qty if qty < max_qty else max_qty` with `<` → `<=`: at equality both branches give the
  same number.

## Covered well
<one line each: the behaviours whose tests would catch a break>

## Verdict
ADEQUATE · or · GAPS (<n> high, <n> medium, <n> low)
```

Severity:
- **high** - a promised behaviour can be broken or removed with every test green: untested, mocked-only, or a
  surviving non-equivalent mutant on its main path; a test that only tests a mock of the code under change.
- **medium** - a boundary, error, empty or effect case from step 1 without a test; an assertion too weak to catch a
  wrong value; a flaky pattern in a test of the change.
- **low** - coupling to the implementation; a case the domain suggests but the description does not require.

Verdict: **GAPS** if there is any high or medium finding, **ADEQUATE** otherwise (low findings may still be listed).
Write the report in the language of the request.

## Rules

- Do not change the project to judge it: `mutate_diff.py` works on a copy. Write the missing tests only if asked,
  then test-first: each new test must fail against the mutant it targets - re-run `mutate_diff.py` to show it is
  killed now.
- One finding per missing behaviour, placed at the source line of that behaviour - or at the test line, for a problem
  inside a test (weak assertion, mock, flakiness).
- A bug in the production code found on the way is reported apart, as a bug, not as a test gap.
- Judge against the behaviours of the change. Do not ask for tests of code the change did not touch, for 100 %
  coverage, for a test per mutant, or for style (names, `subTest` vs parametrize).

## Red flags - you are about to approve too easily

- "Coverage is high, so it is tested." Coverage says a line ran, not that a test would notice it being wrong.
- Every changed function is DIRECT in the map, so you skipped the mutation check and the assertions.
- A surviving mutant called equivalent without a one-line reason.
- The description names a limit, an error or an effect and you did not look for its test.
- You judged by reading alone, without the output of `map_tests.py` and `mutate_diff.py` in front of you.
- Mutation results from a suite that was red, or from a diff that no longer matches the files (`skipped: … stale`).
