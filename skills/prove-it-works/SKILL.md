---
name: prove-it-works
description: Before saying that something is done, fixed, working or passing, run the check that proves it and show the evidence. Use before every completion claim, commit, pull request or status report, and whenever you are about to write "should work".
---

# Prove it works

"Done" is a claim about the world, so it needs evidence from the world: a command that was run, its output, and what
it shows. Reasoning that the code *should* work is not evidence.

## Before any claim of done

1. **Say what "works" means here.** The behaviour the user asked for, in observable terms ("the export file opens in
   Excel with the totals row"), not "the code compiles".
2. **Pick the check that shows it:** the relevant tests, the build, the linter, a request to the running service, the
   app on a device, a query on the data. Prefer the check closest to what the user will do.
3. **Run it now**, on the current code. A run from before the last change does not count.
4. **Make sure the check could have failed.** A test that never reaches the change, a filter that matched 0 tests or a
   request answered by the old process passes whatever you did. If you have not seen it fail, break the change for a
   moment (or run it on the previous version), see it fail, and restore it.
5. **Read the output**, all of it: warnings, skipped tests and partial failures included.
6. **Report with the evidence:** the command, the relevant lines of its output, and what they show. If something could
   not be checked (no device, no credentials, no network), say exactly that and what remains unverified.

## How to word the result

| The evidence | Say |
|---|---|
| The check ran and shows the behaviour | "Done: `<command>` → `<output>`" |
| Tests pass but the real behaviour was not exercised | "Tests pass; not yet tried in `<real environment>`" |
| The check could not run | "Not verified: `<reason>`" |
| The check failed | "Not working yet: `<the failure>`" — never "almost done" |

## Red flags — you are about to claim without proof

- "This should work now." / "That fixes it." / "Everything is in place."
- Quoting a test run from before your last edit.
- Reporting only the passing part of a mixed result.
- "I can't run it, but I'm confident."
- "The subagent says it is done." Its report is a claim too: look at the diff and run the check yourself.
- "0 tests run" or "no files matched" read as a pass.

Each one means: run the check, or say plainly that it was not run.
