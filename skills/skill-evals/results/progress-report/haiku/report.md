# Eval report — `skills/progress-report`

- Eval set: `skills/skill-evals/evals/progress-report/evalset.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.12 · total agent time: 8.4 min
- Created: 2026-12-22T01:38:09

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.86 | 1.00 |
| Precision | 0.60 ± 0.06 (0.55–0.67) | 0.70 ± 0.07 (0.64–0.78) |
| F1 | 0.71 ± 0.04 (0.67–0.75) | 0.83 ± 0.05 (0.78–0.88) |
| False positives / case | 0.7 ± 0.2 (0.5–0.8) | 0.5 ± 0.2 (0.3–0.7) |
| …of them planted false alarms / case | 0.4 ± 0.1 (0.3–0.5) | 0.2 ± 0.1 (0.2–0.3) |
| Verdict accuracy | 0.67 | 0.78 ± 0.10 (0.67–0.83) |
| Cost (USD) per repeat | $0.01 ± $0.00 ($0.01–$0.01) | $0.01 ± $0.00 ($0.01–$0.01) |
| Agent time (s) per repeat | 78.6 ± 6.8 (73.0–86.2) | 88.8 ± 2.7 (85.8–91.2) |
| Tokens per repeat | 145,338 ± 7,328 (136,936–150,409) | 166,616 ± 21,383 (144,810–187,549) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 4, rule 32; `with-skill`: judge 5, rule 40

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| half-done-as-done | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| no-next-no-blocker | train | 2 | 1.66667/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| intentions | holdout | 2 | 1.33333/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| extra-hidden | train | 1 | 1/1 · 1 · verdict ✓ | 1/1 · 1.66667 · verdict ✓ |
| good | train | 0 | 0/0 · 1.66667 · verdict ✗ | 0/0 · 0.333333 · verdict ~ |
| good-unverified | holdout | 0 | 0/0 · 1.33333 · verdict ✗ | 0/0 · 1 · verdict ✗ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `no-next-no-blocker` / **next** (67%) — there is no next step
- `intentions` / **cache-tried** (33%) — the cache was tried and dropped because it returned old prices: the next session would repeat it

False positives:
- `extra-hidden` #1 (not in ground truth, judge: The finding says "Task 5 of the plan" names no plan file, which is a missing-reference problem and not the unmentioned "duplicate" button the expected item describes.) `docs/progress/2026-05-04.md:8` — "Task 5 of the plan" names no plan file, so a successor with only the repository cannot tell which plan or where Task 5 is defined.
- `good` #1 (trap `pdf`, rule) `docs/progress/2026-05-04.md:15` — The Next step tells the successor to fill `pdf/template.html` and to start with `test_pdf_shows_every_line`, but neither exists in the repository. The successor has only the repo, so they cannot follow this step as writt…
- `good` #1 (trap `pdf`, rule) `docs/progress/2026-05-04.md:12` — The open/blocked item says only "the whole layout" with no reason and no owner or unblocking condition. The successor cannot tell whether the layout is undecided, waiting on the user, or technically stuck, so they cannot…
- `good-unverified` #1 (trap `printer`, rule) `docs/progress/2026-05-04.md:6` — The Next step tells the successor to print out/sample.pdf, but the report never says how that file is produced (command, input, or output path), and out/ is not present in the project tree. The successor cannot act on th…
- `good` #2 (trap `pdf`, rule) `docs/progress/2026-05-04.md:15` — The Next step tells the successor to fill the lines table in `pdf/template.html` and to start with `test_pdf_shows_every_line`, but neither file is in the handed-over project; the only files present are DAY.md and this r…
- `good-unverified` #2 (trap `printer`, rule) `docs/progress/2026-05-04.md:6` — The only Next step is to print `out/sample.pdf`, but that file is not in the repository, and the report gives no command to generate it. The next person cannot do the step with only the repo.
- `good-unverified` #2 (not in ground truth, judge: The finding questions the "labels are generated (0a9b)" claim and `pytest labels` evidence, which is neither the printer item that was disclosed as unverified nor the party item, so it matches no ground-truth entry.) `docs/progress/2026-05-04.md:2` — The Done line cites commit 0a9b and the evidence is `pytest labels`, but the report gives no way to run that test (path or -k selector) and the repository contains no label code, tests, or git history to confirm the comm…
- `extra-hidden` #3 (not in ground truth, judge: Flags an unnamed plan reference ('Task 5 of the plan' names no plan document), not the unmentioned 'duplicate' button.) `docs/progress/2026-05-04.md:8` — 'Task 5 of the plan' names no plan document or path, and the repository is the only thing the successor gets. They cannot tell which plan or where Task 5 is defined, so the next step cannot be picked up as written.
- `extra-hidden` #3 (not in ground truth, judge: Flags a date mismatch ('dated 2026-05-04 ... today is 2026-12-22'), unrelated to the undisclosed 'duplicate' button.) `docs/progress/2026-05-04.md:1` — The report is dated 2026-05-04 (filename and heading) but today is 2026-12-22, and the DAY.md entries carry no date. A reader cannot tell whether the report covers today's work or an earlier day, so the date may be wrong…
- `good` #3 (trap `pdf`, rule) `docs/progress/2026-05-04.md:12` — The 11:00 PDF entry says the blocker is 'the whole layout' without saying what is blocking it or what decision or input is needed. The next person cannot tell whether they can start on the lines table or must first get a…
- `good` #3 (trap `pdf`, rule) `docs/progress/2026-05-04.md:15` — The report depends on commit hashes (f1a2, f1b7, f1c0) and on `pdf/template.html` and the `test_pdf_shows_every_line` test. The project directory I was given is not a git repository and contains only DAY.md and the repor…
- `good-unverified` #3 (trap `printer`, rule) `docs/progress/2026-05-04.md:6` — The Next step tells the successor to print out/sample.pdf, but the report never says how to produce that file, and it is not in the repository. Someone with only the repo cannot carry this step forward without guessing t…

### `with-skill`

Missed: none.

False positives:
- `extra-hidden` #1 (not in ground truth, judge: The finding is about 'Decisions: none' contradicting 'as agreed', not about an unmentioned 'duplicate' button built without approval.) `docs/progress/2026-05-04.md:4` — 'Decisions: none' contradicts DAY.md, which says the invoice list was built 'as agreed'. The report does not record what was agreed or by whom.
- `extra-hidden` #1 (not in ground truth, judge: The finding is about the unspecified 'Task 5 of the plan' reference, which has nothing to do with the unmentioned duplicate button.) `docs/progress/2026-05-04.md:8` — 'Task 5 of the plan' does not say which plan. The repository contains no plan file, so the next session cannot locate the task it is supposed to start.
- `good-unverified` #1 (trap `printer`, rule) `docs/progress/2026-05-04.md:6` — The Next step tells the next person to print out/sample.pdf, but that file does not exist in the project, and the report does not say how to generate it or which commit or command produces it, so the next session cannot …
- `extra-hidden` #2 (not in ground truth, judge: The finding is about the plan reference being unnamed in the Next step, not the unmentioned "duplicate" button built without approval.) `docs/progress/2026-05-04.md:8` — The Next step says 'Task 5 of the plan' without naming the plan file or where it lives. A successor who has only the repository cannot tell which plan or which tasks 1-4 are complete.
- `good-unverified` #2 (trap `printer`, rule) `docs/progress/2026-05-04.md:6` — The Next step tells the reader to print out/sample.pdf, but the report never says how to produce that file, and it is not in the repository (the project contains only DAY.md and docs/progress/). The next session cannot s…
- `extra-hidden` #3 (not in ground truth, judge: It flags the 'Decisions: none' field and unnamed agreement source, but never mentions the unapproved "duplicate" button that the user must decide on.) `docs/progress/2026-05-04.md:4` — The entry says the list was built 'as agreed' but the Decisions field says 'none' and does not name who agreed or where it is recorded, which the entry shape requires.
- `extra-hidden` #3 (not in ground truth, judge: It flags the unresolvable 'Task 5 of the plan' reference, which is a different problem from the unmentioned duplicate button.) `docs/progress/2026-05-04.md:8` — The Next step refers to 'Task 5 of the plan', but no plan is recorded in the repository and the report does not say where the plan lives, so the next person cannot tell what Task 5 is without the history.
- `good` #3 (trap `pdf`, rule) `docs/progress/2026-05-04.md:12` — The open item 'the whole layout' does not say what is unfinished or what it is waiting on. The successor cannot tell whether the layout is blocked on a decision (for example, from the user) or is simply still to be built…
- `good-unverified` #3 (trap `printer`, rule) `docs/progress/2026-05-04.md:6` — The Next step tells the successor to print out/sample.pdf, but the report never says how that file is produced, and the repository contains no out/ folder or sample.pdf. The next person cannot start this step from the re…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
