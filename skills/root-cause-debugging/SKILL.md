---
name: root-cause-debugging
description: Find the root cause of a bug, failing test or unexpected behaviour before changing any code — reproduce it, form hypotheses, test them one at a time with evidence, then fix the cause and prove it. Use whenever something does not behave as expected, especially before trying a second fix for the same problem.
---

# Root-cause debugging

A change made before the cause is known is a guess. Guesses that happen to make the symptom disappear leave the real
problem in place, and each failed guess adds noise for the next attempt. This is the order instead.

## 1. Reproduce

- Get the exact failure: the full error, the stack trace, the log lines around it, the input that triggered it, the
  environment (versions, configuration, data).
- Make it happen on demand with the fewest steps possible, ideally as a failing test or a single command.
- If it cannot be reproduced, the next job is to collect more evidence (logs, timestamps, the state at the time), not
  to change code.
- If it fails only sometimes, measure how often: run it enough times to know the rate (say, 6 of 50) and write it down.
  It is the baseline the fix is compared with; one green run proves nothing.

## 2. Narrow down

- **What changed?** Compare with the last known good state: recent commits, dependency updates, configuration, data,
  the environment. `git bisect` when the good and bad commits are known.
- **Where exactly?** Follow the data from input to wrong output and find the first point where it is already wrong.
  Read the code there instead of the code you suspect.
- **What is different between the failing case and a working one?** Make the two cases converge one difference at a
  time.

## 3. Hypothesise and test, one at a time

Write each hypothesis down as a claim that can be false ("the cache returns the entry from before the update because
the key ignores the currency"). For each one:

1. Predict what you would observe if it is true.
2. Run the check that shows it: a log line, a breakpoint, a query, a minimal test.
3. Record the result: confirmed, refuted, or still unclear.

Change one thing per experiment, and undo experiments that did not confirm anything.

After **three refuted hypotheses**, stop inventing a fourth: go back to step 2 with what they ruled out, and check
the assumption they shared (that this is the code running, the configuration loaded, the data you think it is).

## 4. Fix the cause

- Write a test that fails because of the confirmed cause (see `test-first`).
- Fix the cause, not the symptom: no retries around an error you do not understand, no special case for the one input
  that failed.
- Look for the same cause elsewhere: other callers, other places that build the same value.
- Prove it (see `prove-it-works`): the new test passes, the original reproduction no longer fails, the suite is green.
  For an intermittent failure, repeat it enough times that the old rate would have shown.
- If production cannot wait for the cause, a mitigation (roll back, switch the feature off) is fine: call it that, and
  keep the investigation open.

## Red flags — stop and go back to step 1 or 3

- "Let me just try…" a change without a hypothesis it tests.
- A second fix attempt for the same problem after the first one failed.
- Suppressing the error, widening a timeout or adding a retry to make it go away.
- "It works on my machine" without finding the difference.
- Declaring it fixed because the symptom stopped once.
