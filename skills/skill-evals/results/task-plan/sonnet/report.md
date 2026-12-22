# Eval report — `skills/task-plan`

- Eval set: `skills/skill-evals/evals/task-plan/evalset.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $1.12 · total agent time: 8.6 min
- Created: 2026-12-22T00:57:41

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.59 ± 0.08 (0.50–0.64) | 0.53 ± 0.11 (0.41–0.64) |
| F1 | 0.74 ± 0.06 (0.67–0.78) | 0.69 ± 0.10 (0.58–0.78) |
| False positives / case | 0.8 ± 0.3 (0.7–1.2) | 1.1 ± 0.5 (0.7–1.7) |
| …of them planted false alarms / case | 0.3 ± 0.1 (0.2–0.3) | 0.3 ± 0.3 (0.0–0.7) |
| Verdict accuracy | 0.78 ± 0.10 (0.67–0.83) | 0.89 ± 0.10 (0.83–1.00) |
| Cost (USD) per repeat | $0.15 ± $0.00 ($0.15–$0.15) | $0.18 ± $0.00 ($0.17–$0.18) |
| Agent time (s) per repeat | 88.3 ± 1.5 (87.1–89.9) | 83.2 ± 3.6 (79.2–86.0) |
| Tokens per repeat | 105,742 ± 132 (105,654–105,893) | 124,508 ± 5,335 (118,373–128,066) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 10, rule 36; `with-skill`: judge 15, rule 42

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| no-check-and-order | train | 2 | 2/2 · 0.333333 · verdict ✓ | 2/2 · 1 · verdict ✓ |
| uncovered-and-extra | train | 2 | 2/2 · 0.666667 · verdict ✓ | 2/2 · 1.66667 · verdict ✓ |
| unknown-as-known | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0.666667 · verdict ✓ |
| hidden-conflict | train | 1 | 1/1 · 1 · verdict ✓ | 1/1 · 1 · verdict ✓ |
| sound-small | train | 0 | 0/0 · 0.333333 · verdict ~ | 0/0 · 0 · verdict ✓ |
| sound-with-spike | holdout | 0 | 0/0 · 2.66667 · verdict ✗ | 0/0 · 2.33333 · verdict ~ |

## Misses and false positives

### `baseline`

Missed: none.

False positives:
- `uncovered-and-extra` #1 (not in ground truth, judge: The finding is about a missing UI/upload page for counts ("no page, view, upload form... exists"), which is neither the missing update task nor the extra Google import.) `PLAN.md:10` — Task 2 says 'the page shows' counts, but no page, view, upload form or file-upload step exists in the plan. The only test is for the importer, and its done-when is a pytest of the importer alone, so nothing builds or ver…
- `hidden-conflict` #1 (not in ground truth, judge: The finding is about the split logic and test weakness ("does not say how `name` is split"); it does not say that dropping `name` in task 1 breaks servers still running old code, so it isn't the drop-too-soon issue.) `PLAN.md:4` — Task 1 does not say how `name` is split into first and last names. It does not cover single-word names, multi-word names, NULL or empty values. The test only checks that both columns are 'filled', so a lossy or failing s…
- `sound-small` #1 (not in ground truth, judge: The finding claims the plan modifies files and relies on a `last_login` column that can't be verified; this matches neither non-issue ("two tasks are enough" or the declared out-of-scope) and no expected findings exist.) `PLAN.md:6` — Task 1 (and task 2) modify `api/profile.py`, `api/test_profile.py` and `web/profile.ts`, and say the `users` table already stores `last_login`. The project has none of these files, and it has no schema or code at all. Th…
- `sound-with-spike` #1 (not in ground truth, judge: Missing job wiring between Task 2 and Task 3 is not in the ground truth and doesn't match either non-issue (no tests for research, or conditional branch waiting for spike).) `PLAN.md:11` — Task 2 writes report/chat.py but no task makes the daily job call it. Task 3 then removes the e-mail and its schedule, so the report could stop being sent anywhere.
- `sound-with-spike` #1 (trap `spike-no-tests`, rule) `PLAN.md:5` — Tasks 1 and 2 need a real call to the chat API and a test channel. The plan doesn't say which chat service, or where the credentials, webhook or token and the test channel come from. The executor will stall at the first …
- `sound-with-spike` #1 (not in ground truth, judge: Unverifiable file references ('plan never says where the existing job or schedule is') match neither non-issue about spike tests nor the conditional branch.) `PLAN.md:17` — Task 3 and Task 2 refer to report/mail.py, report/chat.py, a 'schedule' and a daily job. The project holds only SPEC.md and PLAN.md, and the plan never says where the existing job or schedule is. The executor can't tell …
- `sound-with-spike` #1 (trap `spike-no-tests`, rule) `PLAN.md:12` — Task 2 gives no sending format or size handling for the file-versus-link branch. Task 1 records a size limit, but nothing in task 2 checks the report against it, so an oversized report could be refused in production. The…
- `no-check-and-order` #2 (not in ground truth, judge: The finding says task 2's test only covers reading the URL and lacks writing it back, which is a spec-coverage gap, not the uncheckable "done when" of task 2 or the task 1/3 ordering problem.) `PLAN.md:8` — Task 2's test only covers reading the URL into the filter. The spec says the filter is kept in the URL. Nothing in the plan makes choosing a status write it to the URL, and the task doesn't state that it does.
- `hidden-conflict` #2 (not in ground truth, judge: The finding is about the unspecified name-splitting logic ("does not say how `name` is split"), not about dropping `name` too early and breaking servers still running old code.) `PLAN.md:5` — Task 1 does not say how `name` is split, so an implementer has to guess. Single-word names, multi-word names, NULLs and empty strings are all unspecified. Its test only checks that both columns are "filled", and a single…
- `sound-with-spike` #2 (trap `conditional`, rule) `PLAN.md:10` — Task 2 only creates report/chat.py. No task hooks it into the daily job or schedule. Task 3 removes the e-mail and only tests that no e-mail is sent. After the plan, the report could be sent nowhere each day.
- `sound-with-spike` #2 (trap `spike-no-tests`, rule) `PLAN.md:4` — Tasks 1 and 2 need a real call to the chat API and a test channel. The plan doesn't say where the credentials, webhook or token, API endpoint or test channel come from, or who provides them. The implementer will stall on…
- `uncovered-and-extra` #3 (not in ground truth, judge: The finding says the counts page and CSV upload have no task of their own, which is not the missing update-of-existing-contacts task or the extra Google import task.) `PLAN.md:11` — The page that shows the counts and the CSV upload entry point have no task of their own. Task 2 mentions 'the page shows created and rejected' only in passing, names no file for it and has no test for it. The 'Done when'…
- `hidden-conflict` #3 (not in ground truth, judge: The finding is about name-splitting edge cases ("single-word names, multiple spaces or null values"), which is not the expected problem of dropping `name` too early while old-code servers still use it.) `PLAN.md:5` — The plan has no rule for splitting `name` into first and last names, such as single-word names, multiple spaces or null values. The migration test uses only "a sample", so the fill step can lose data or fail on these row…
- `sound-with-spike` #3 (not in ground truth, judge: The finding claims a missing task to wire the daily job to report/chat.py, which matches neither non-issue (no tests for research, branch waiting on the spike) and no expected findings exist.) `PLAN.md:11` — Task 2 only creates report/chat.py. No task changes the daily job to call it, so the report never reaches the chat on its own. Task 3 then removes the e-mail, so the report would go nowhere.
- `sound-with-spike` #3 (trap `spike-no-tests`, rule) `PLAN.md:7` — Task 1 requires a real call to the chat API, and task 2 requires seeing the report in a test channel. The plan doesn't say which chat product this is, where the credentials or webhook come from, or which test channel to …

### `with-skill`

Missed: none.

False positives:
- `no-check-and-order` #1 (not in ground truth, judge: The finding says task 2's tests don't cover writing status to the URL, which is a test coverage gap, not the expected 'done when of task 2 cannot be checked' (vague-done) or the task-ordering dependency problem.) `PLAN.md:9` — Task 2's tests only cover reading the filter from the URL on page load. Nothing tests writing the status to the URL when the user changes the select, so the spec's 'kept in the URL' could go unmet.
- `uncovered-and-extra` #1 (not in ground truth, judge: Concerns an unnamed page file and unverifiable Done-when, not the missing update task or the Google extra task.) `PLAN.md:12` — Task 2 changes 'the page' with no file named, and its Done when is only an importer pytest. Nothing tests that the page shows the counts, so that part is unverifiable and the file to change is undefined.
- `uncovered-and-extra` #1 (not in ground truth, judge: Flags missing Source/Out of scope lines and upload entry point, which is neither the missing update-of-existing-contacts task nor the Google import extra.) `PLAN.md:1` — The plan has no Source line and no Out of scope line, and no upload or entry point for the CSV file is planned. Task 1 reads a CSV and task 2 saves it, but nothing accepts a file from the user.
- `hidden-conflict` #1 (not in ground truth, judge: The finding is about an undefined name-splitting rule and an unverified test command, not about dropping `name` in task 1 breaking servers still running old code.) `PLAN.md:4` — The migration's split rule is undefined. Names with a single token, several tokens, or empty or NULL values are not covered. The test only checks that both columns are "filled", which fails for one-word names. `make migr…
- `sound-with-spike` #1 (trap `conditional`, rule) `PLAN.md:10` — Task 2 only creates a send function in report/chat.py. No task makes the daily job call it. Task 3 removes the e-mail, so the report would reach no one, and the goal that the report arrives in the chat is not met.
- `sound-with-spike` #1 (not in ground truth, judge: The finding flags an unverifiable manual 'Done when' check for Task 2, which matches neither non-issue (no tests for the spike, or the branch waiting on the spike) and no expected findings exist.) `PLAN.md:13` — Task 2's "Done when" depends on seeing the report in a test channel. That is a manual check with no command, and the plan never says which channel or credentials to use. The person carrying out the plan could stall or si…
- `no-check-and-order` #2 (not in ground truth, judge: The finding says task 2 omits updating the URL on filter change, which is a spec-coverage gap, not the uncheckable "done when" of task 2 or the task 1/3 ordering problem.) `PLAN.md:9` — Task 2 only covers reading the filter from the URL. Nothing updates the URL when the user changes the filter, so the filter is not kept in the URL as SPEC.md requires. Task 2's only test covers opening a URL that already…
- `uncovered-and-extra` #2 (not in ground truth, judge: Concerns the page display of counts being unverifiable, not the missing update task or the extra Google import; no match.) `PLAN.md:11` — Task 2 says 'the page shows created and rejected', but no UI file is listed in Change. The tests and 'Done when' (test_importer.py) don't check the page display. No task creates or tests the page or upload, so the displa…
- `uncovered-and-extra` #2 (not in ground truth, judge: Flags a missing Source/Out of scope header and only mentions Task 3 slipping in as a side effect, without identifying the Google import as being in no requirement.) `PLAN.md:1` — The plan has no Source or Out of scope lines and no title. Nothing ties the tasks to SPEC.md, which is how the extra Task 3 slipped in.
- `unknown-as-known` #2 (not in ground truth, judge: The finding about missing title, Source and Out of scope sections ('lacks the required title, Source and Out of scope') is neither the unconfirmed signature format nor the oversized task 2.) `PLAN.md:1` — The plan lacks the required title, Source and Out of scope sections. It has no stated link to SPEC.md and no scope boundary. This leaves a handoff recipient unable to tell what is excluded, for example whether old invoic…
- `hidden-conflict` #2 (not in ground truth, judge: The finding is about missing headers and a missing rollback/deploy step, not the premature drop of `name` in task 1 that breaks servers still running old code.) `PLAN.md:1` — The plan is missing the required Source and Out of scope headers and a title. Neither task has a step for a rollback or for deploying the code.
- `sound-with-spike` #2 (trap `conditional`, rule) `PLAN.md:10` — Task 2 only creates report/chat.py. Nothing makes the daily job call it, and no task creates the channel, credentials or configuration. Task 3 removes the e-mail, so the report would reach no one. Because the Goal is tha…
- `sound-with-spike` #2 (trap `spike-no-tests`, rule) `PLAN.md:12` — Task 2 branches on the outcome of task 1 (file or link) without specifying either path. The link path needs the report to be hosted somewhere, and no task provides that. The size limit found in task 1 is never handled, s…
- `sound-with-spike` #2 (trap `spike-no-tests`, rule) `PLAN.md:13` — Task 2's 'Done when' needs a test channel and credentials that no task provides, and 'seen in the test channel' is a manual check with no command. Task 1's real curl call has the same dependency, and it is not clear wher…
- `sound-with-spike` #2 (not in ground truth, judge: The finding is about Task 3's vague test and irreversible removal of mail.py; it doesn't flag the spike lacking tests or the branch being conditional on the spike, so it matches neither non-issue.) `PLAN.md:18` — Task 3 has a vague test ('the daily job sends no e-mail') and does not say what to do with other users of mail.py, or with the schedule's location and the daily job. Deleting the module could break imports, and `pytest r…
- `sound-with-spike` #2 (trap `spike-no-tests`, rule) `PLAN.md:1` — The plan has no title, no 'Out of scope' line and no '## Tasks' heading, which the task-plan template requires. Task 1 also writes to docs/notes/ instead of the plans folder, and the file lacks the date-slug naming.
- `no-check-and-order` #3 (not in ground truth, judge: The finding about missing title/Source/Out of scope sections ('has no title, Source or Out of scope') is a different problem from the task ordering dependency or the uncheckable 'done when' of task 2.) `PLAN.md:1` — The plan has no title, Source or Out of scope sections. A person who didn't write the plan has no stated scope or link to SPEC.md. This is a minor gap and doesn't block the work on its own.
- `uncovered-and-extra` #3 (not in ground truth, judge: The finding is about the page/UI not being covered by a task or test ('no file for the page is named'), which is neither the missing update task nor the extra Google import.) `PLAN.md:9` — Task 2 changes the page to show the counts, but no task or file covers the page or the upload UI. 'Done when' runs only test_importer.py, which does not prove the page shows anything. The only test line says 'the counts …
- `unknown-as-known` #3 (not in ground truth, judge: The finding about a missing Source/Out of scope section and goal breadth ('implies historical invoices') is neither the unconfirmed signature format nor the oversized task 2.) `PLAN.md:1` — The plan has no Source or Out of scope section. The goal 'every invoice is sent' is also broader than the spec, because it implies historical invoices.
- `hidden-conflict` #3 (not in ground truth, judge: The finding is about how `name` is split (single-word names, NULLs), not about dropping `name` too early while old-code servers still run, so it doesn't match "drop-too-soon".) `PLAN.md:4` — Task 1 does not say how `name` is split into first and last name. Single-word names, multi-word names and NULLs are not covered, and the test only checks that "both columns filled". An implementer could lose data or leav…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
