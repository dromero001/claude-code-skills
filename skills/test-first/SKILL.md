---
name: test-first
description: Write the failing test before the production code, one behaviour at a time, for every feature, bug fix or behaviour change. Use whenever production code is about to be added or changed, unless the user has said this project does not use tests.
---

# Test first

Production code exists to make a failing test pass. A test written after the code tends to describe what the code
does, not what it should do — and nobody has seen it fail, so nobody knows it can.

## The cycle, one behaviour at a time

1. **Pick one behaviour.** The smallest observable thing the change needs: an input and the output or effect it must
   produce. Not "the cart", but "an empty cart totals 0".
2. **Write the test** for that behaviour only. Name it after the behaviour (`emptyCartTotalsZero`), use the public
   interface, and assert on the result a user or caller would notice.
3. **Run it and watch it fail.** Read the failure: it must fail *because the behaviour is missing* (an assertion on the
   expected value), not because of a typo, a missing import or a broken fixture. Fix those first and run again.
4. **Write the least code that makes it pass.** No extra branches "while you are there", no generalising ahead of a
   test that needs it.
5. **Run the whole relevant suite.** Everything green, including tests that were green before.
6. **Tidy up** names, duplication and structure, with the suite staying green after each change.
7. Next behaviour.

## Bugs

Reproduce the bug as a failing test first, using the input that triggered it. The test fails for the reason the bug
report gives; then fix; then it passes. A bug fixed without such a test can come back unnoticed.

## Existing code without tests

- **Changing its behaviour:** first pin down what it does today around the change with a few tests that pass now
  (characterisation tests), then add the failing test for the new behaviour. These are the one kind of test that is
  meant to pass the first time; break the code once to see that they can fail.
- **Refactoring:** no new failing test, because no behaviour changes. The suite must cover what you move, and stay green.
- **Hard to reach** (a clock, the network, a constructor that does everything): make the smallest change that lets the
  test in, such as passing the dependency as a parameter, and nothing more.
- **No test set-up at all:** say so and propose the smallest one; do not skip the test silently.

## Keep the evidence

When the project asks for it (progress reports, pull request descriptions), record for each behaviour the test name,
the failing run (the relevant line of its output) and the passing run. "Tests pass" without the red step proves
little.

## Red flags — stop and go back to step 2

- Writing production code with no failing test that asks for it.
- A new test that passes the first time it runs (unless it pins down existing behaviour).
- "I'll add the tests at the end."
- Changing a test's expectation to match what the code does, without a requirement saying so.
- A test that would still pass if the feature were deleted.
- Mocking the very thing the test is supposed to check.
