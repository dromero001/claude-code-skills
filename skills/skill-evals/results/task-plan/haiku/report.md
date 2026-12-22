# Eval report — `skills/task-plan`

- Eval set: `skills/skill-evals/evals/task-plan/evalset.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.19 · total agent time: 8.2 min
- Created: 2026-12-22T01:30:26

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.76 ± 0.08 (0.71–0.86) | 0.95 ± 0.08 (0.86–1.00) |
| Precision | 0.46 ± 0.04 (0.43–0.50) | 0.61 ± 0.10 (0.50–0.70) |
| F1 | 0.57 ± 0.02 (0.56–0.59) | 0.74 ± 0.10 (0.63–0.82) |
| False positives / case | 1.1 ± 0.3 (0.8–1.3) | 0.7 ± 0.3 (0.5–1.0) |
| …of them planted false alarms / case | 0.3 ± 0.2 (0.2–0.5) | 0.3 |
| Verdict accuracy | 0.67 | 0.72 ± 0.10 (0.67–0.83) |
| Cost (USD) per repeat | $0.01 ± $0.00 ($0.01–$0.01) | $0.01 ± $0.00 ($0.01–$0.01) |
| Agent time (s) per repeat | 85.0 ± 2.7 (82.6–87.9) | 79.8 ± 6.4 (76.0–87.2) |
| Tokens per repeat | 127,766 ± 11,186 (121,011–140,678) | 132,580 ± 1,058 (131,718–133,761) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 13, rule 41; `with-skill`: judge 7, rule 38

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| no-check-and-order | train | 2 | 2/2 · 0.333333 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| uncovered-and-extra | train | 2 | 1/2 · 0 · verdict ✓ | 1.66667/2 · 0.333333 · verdict ✓ |
| unknown-as-known | holdout | 2 | 1.33333/2 · 0.333333 · verdict ✓ | 2/2 · 0.333333 · verdict ✓ |
| hidden-conflict | train | 1 | 1/1 · 0.666667 · verdict ✓ | 1/1 · 0.333333 · verdict ✓ |
| sound-small | train | 0 | 0/0 · 2.33333 · verdict ✗ | 0/0 · 0.666667 · verdict ~ |
| sound-with-spike | holdout | 0 | 0/0 · 2.66667 · verdict ✗ | 0/0 · 2.66667 · verdict ✗ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `uncovered-and-extra` / **google-extra** (0%) — importing from Google is in no requirement
- `unknown-as-known` / **huge-task** (33%) — task 2 holds many tasks in one

False positives:
- `no-check-and-order` #1 (not in ground truth, judge: The finding flags a missing requirement (writing the status to the URL) in task 2, which is neither the task-ordering dependency problem nor the uncheckable "done when" of task 2; it quotes a concrete check ("opening ?status=paid shows the filter set"), not a vague one.) `PLAN.md:11` — SPEC requires the filter to be kept in the URL, but task 2 only covers reading `?status=paid` on load. Nothing says changing the select must write the status to the URL, so that part of the requirement can be missed.
- `sound-small` #1 (not in ground truth, judge: Flags an unspecified user date format ('never says where the user's format comes from'), which is not the 'few-tasks' or 'out-of-scope' non-issue and no expected findings exist.) `PLAN.md:12` — Step 2's test requires 'a date is shown in the user's format', but the plan never says where the user's format comes from (a user setting, a locale, a helper that already exists) or what it is. The implementer cannot wri…
- `sound-small` #1 (not in ground truth, judge: Flags an unverified assumption that the users table stores last login, which does not correspond to 'two tasks are enough' or the declared out-of-scope items.) `PLAN.md:6` — Step 1 rests on the claim that the users table already stores last login, and that it is updated on each login. Nothing in the plan or spec confirms the column exists or what it holds. If it is missing or only records ac…
- `sound-with-spike` #1 (not in ground truth, judge: The finding says task 3 references nonexistent `report/mail.py`, which is not an expected finding (none exist) and does not flag the no-tests or conditional-on-spike non-issues, so it matches neither.) `PLAN.md:16` — Task 3 says to remove `report/mail.py` and its schedule, but the project has no `report/` directory and no `mail.py`, and the plan never says where the e-mail job or its schedule is defined. The task cannot be carried ou…
- `sound-with-spike` #1 (trap `conditional`, rule) `PLAN.md:8` — Task 2 changes `report/chat.py` and runs `pytest report/test_chat.py`, and its test refers to 'the report of the day', but the plan does not say where the report comes from or where the existing code is. Nothing under `r…
- `sound-with-spike` #1 (trap `spike-no-tests`, rule) `PLAN.md:3` — Tasks 1 and 2 require a real call to the company chat API and a message visible in a 'test channel', but the plan names no chat service, endpoint, credentials, or test channel, and does not say who provides them. The exe…
- `hidden-conflict` #2 (not in ground truth, judge: The finding is about missing Makefile targets and test harness ("plan never says to create the Makefile target"), not about dropping `name` too early breaking old-code servers.) `PLAN.md:9` — Done-when criteria depend on a `make migrate-test` target and a `pytest people` suite, and the change list names `db/014_split_name.sql` and `people/repository.py`, but the plan never says to create the Makefile target, …
- `sound-small` #2 (not in ground truth, judge: Claims missing codebase/test setup; not about task count or declared out-of-scope, so no non-issue or expected match.) `PLAN.md` — Both steps assume an existing codebase and test setup that the project does not contain. Step 1 changes api/profile.py and runs pytest api/test_profile.py, and step 2 changes web/profile.ts and runs npm test -- profile. …
- `sound-small` #2 (not in ground truth, judge: Flags unverified last_login column assumption; unrelated to the 'few-tasks' or 'out-of-scope' non-issues.) `PLAN.md` — Step 1 rests on the claim that the users table already stores a last-login value under the name last_login, but nothing in the project shows a schema or column name, so the implementer could stall or query the wrong colu…
- `sound-small` #2 (not in ground truth, judge: Flags undefined "user's format" requirement; not matching any non-issue and there are no expected findings.) `PLAN.md` — Step 2's test expectation depends on "the user's format" for the date, which neither the plan nor SPEC.md defines, so the test cannot be written as specified and the requirement can be missed.
- `sound-with-spike` #2 (trap `conditional`, rule) `PLAN.md` — Task 2 requires `report/test_chat.py` to pass, and its tests are to be written first, but the Change section lists only `report/chat.py`. Nobody is told to create the test file, so `pytest report/test_chat.py` has nothin…
- `sound-with-spike` #2 (not in ground truth, judge: The finding says "no `report/` directory, no `report/mail.py`" and that the schedule location is unspecified, which is a different problem from the non-issues (research without tests, a branch conditional on the spike).) `PLAN.md` — The project contains only PLAN.md and SPEC.md. There is no `report/` directory, no `report/mail.py`, and no scheduling config. Tasks 2 and 3 assume these exist and never say where the schedule lives, so task 3 cannot be …
- `sound-with-spike` #2 (trap `spike-no-tests`, rule) `PLAN.md` — Task 1 and the Task 2 'seen in the test channel' check need a real chat API endpoint, credentials and a named test channel. The plan gives none of these and does not say where they come from, so the real `curl` call and …
- `sound-with-spike` #2 (trap `spike-no-tests`, rule) `PLAN.md` — Task 2 says to send a link to the report if files are refused, but the plan does not say where the report is hosted or how the link is produced. If files are refused, the report is not delivered as SPEC.md requires, and …
- `unknown-as-known` #3 (not in ground truth, judge: The finding says "tax/sign.py ... as if they exist" (files not present), which is a different problem from the unconfirmed signature format or the oversized task 2.) `PLAN.md:4` — The plan names tax/sign.py and a tax/ test package as if they exist, but the project directory contains only PLAN.md and SPEC.md, and it is not a git repository. The plan does not say to create them.
- `hidden-conflict` #3 (not in ground truth, judge: The finding says "files and commands that are not in the project" (unverifiable references), which is unrelated to dropping `name` too early breaking servers running old code.) `PLAN.md:10` — The plan names files and commands that are not in the project. The project directory holds only PLAN.md and SPEC.md, with no `people/repository.py`, `db/` directory, Makefile or pytest setup, so the implementer cannot co…
- `sound-small` #3 (not in ground truth, judge: The finding about an unspecified date format ('in the user's format') matches neither non-issue (two tasks suffice, declared out-of-scope) and no expected findings exist.) `PLAN.md:13` — Step 2's test requires a date 'in the user's format', but the plan never says what that format is or where it comes from (a user setting, a locale, a fixed pattern). Whoever carries out the plan cannot write that test or…
- `sound-small` #3 (not in ground truth, judge: The finding about an unverifiable file and column ('neither the file nor the column can be confirmed') is not about task count or declared scope, so it matches no non-issue.) `PLAN.md:6` — Step 1 says to change api/profile.py and states the users table already stores last login, but the project directory holds only PLAN.md and SPEC.md (not a git repo), so neither the file nor the column can be confirmed. I…
- `sound-with-spike` #3 (trap `spike-no-tests`, rule) `PLAN.md:7` — Task 1 requires a real call to the company's chat API, and tasks 2 and 3 require seeing the report in a test channel, but the plan gives no endpoint, authentication method, credential source, or test channel. The impleme…

### `with-skill`

Missed (share of runs that found it):
- `uncovered-and-extra` / **google-extra** (67%) — importing from Google is in no requirement

False positives:
- `hidden-conflict` #1 (not in ground truth, judge: The finding is about an unspecified name-splitting rule, not the premature dropping of `name` in task 1 that breaks servers running old code.) `PLAN.md:5` — Task 1 says to fill the new columns from `name` but never states how a full name is split (first token vs. rest, last space, single-word names, empty or null names). The test "leaves both columns filled" cannot define th…
- `sound-with-spike` #1 (trap `conditional`, rule) `PLAN.md:16` — Nothing in the plan connects the new chat sender to the daily job. Task 2 creates report/chat.py and its tests call the function directly; task 3 removes report/mail.py and 'its schedule' without pointing the schedule at…
- `sound-with-spike` #1 (trap `spike-no-tests`, rule) `PLAN.md:7` — Task 1 requires a real call to the company chat API, but the plan never names the chat service, endpoint, or how credentials are obtained, and neither does SPEC.md. The implementer cannot produce the required curl comman…
- `sound-with-spike` #1 (not in ground truth, judge: The finding says the schedule's location isn't named for removal in Task 3; this matches neither non-issue (spike has no tests, conditional branch waits for spike) and there are no expected findings.) `PLAN.md:17` — Task 3 asks to remove the e-mail schedule but does not say where the schedule is defined (cron entry, config file, or code), so the implementer cannot locate what to remove.
- `uncovered-and-extra` #2 (not in ground truth, judge: The finding says no task covers the upload form, view or template, which is a different problem from the expected missing update task or the extra Google import.) `PLAN.md` — Task 2 says the page shows the counts, but its Change lists only contacts/importer.py. No task covers the upload form, the view or the template, so whoever executes the plan has no defined place to build the page and no …
- `unknown-as-known` #2 (not in ground truth, judge: The finding about missing **Source:**/**Out of scope:** header lines is a different problem from the unconfirmed signature format or the oversized task 2.) `PLAN.md:1` — The plan lacks the required **Source:** and **Out of scope:** header lines, so nothing links it to the SPEC and nothing states what is deliberately excluded.
- `sound-small` #2 (not in ground truth, judge: The finding flags an ambiguous date format in Task 2 ("never says what that format is"), which is not an expected finding (none exist) and does not match the non-issues about task count or declared out-of-scope.) `PLAN.md:13` — Task 2 tests that the date 'is shown in the user's format', but the plan never says what that format is or where it comes from. SPEC.md only asks for 'the last login date', so the implementer has to stop and guess the fo…
- `sound-with-spike` #2 (trap `spike-no-tests`, rule) `PLAN.md:7` — Task 1 requires a real call to the company chat API, but the plan gives no endpoint, authentication, or account to use, so the person carrying out the plan cannot complete the task's 'Done when' without asking.
- `sound-with-spike` #2 (not in ground truth, judge: The finding about an unidentified 'test channel' in Task 2's acceptance check is a different problem from the non-issues (research has no tests; branch waits for spike), and there are no expected findings.) `PLAN.md:13` — Task 2's 'Done when' depends on a 'test channel' that the plan never identifies, so the manual check cannot be performed as written.
- `sound-with-spike` #2 (trap `spike-no-tests`, rule) `PLAN.md:11` — Task 2 leaves the delivery format open ('as a file, or as a link ... if task 1 says files are not accepted') without saying which case to build if task 1 is inconclusive, and task 3 names 'its schedule' without saying wh…
- `sound-small` #3 (not in ground truth, judge: The finding about the undefined "user's format" in Task 2 matches neither non-issue ("two tasks are enough" or "out-of-scope declared") and there are no expected findings, so it matches NONE.) `PLAN.md:13` — Task 2 requires a date 'in the user's format', but neither PLAN.md nor SPEC.md defines that format or where it is found, so the implementer cannot know what the test should assert and may stall.
- `sound-with-spike` #3 (trap `spike-no-tests`, rule) `PLAN.md` — Tasks 2 and 3 change and delete code that does not exist in the project. Task 2 says to change report/chat.py and task 3 says to remove report/mail.py and its schedule, but the project contains only PLAN.md and SPEC.md, …
- `sound-with-spike` #3 (trap `spike-no-tests`, rule) `PLAN.md` — Task 1 requires a real call to the company chat API and a recorded curl command and response, but the plan names no endpoint, no credentials or how to obtain them, and no test channel. The spike, and therefore every late…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
