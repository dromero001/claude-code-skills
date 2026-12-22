# Eval report — `skills/diff-cleanup`

- Eval set: `skills/skill-evals/evals/diff-cleanup/evalset.json` (8 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 48
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.14 · total agent time: 11.7 min
- Created: 2026-12-22T00:32:46

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.94 ± 0.05 (0.92–1.00) | 1.00 |
| Precision | 0.78 ± 0.09 (0.69–0.86) | 1.00 |
| F1 | 0.85 ± 0.07 (0.79–0.92) | 1.00 |
| False positives / case | 0.4 ± 0.2 (0.2–0.6) | 0.0 |
| …of them planted false alarms / case | 0.1 ± 0.1 (0.0–0.1) | 0.0 |
| Verdict accuracy | 0.88 | 1.00 |
| Cost (USD) per repeat | $0.02 ± $0.00 ($0.02–$0.02) | $0.02 ± $0.00 ($0.02–$0.02) |
| Agent time (s) per repeat | 106.7 ± 2.7 (104.5–109.6) | 128.2 ± 10.9 (116.6–138.2) |
| Tokens per repeat | 280,062 ± 13,144 (271,567–295,202) | 389,363 ± 26,363 (367,656–418,699) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 8, rule 40; `with-skill`: rule 41

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| py-narration-and-print | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| ts-any-and-console | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| kotlin-impossible-guards | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| py-dead-option | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| py-clean-retry | train | 0 | 0/0 · 1.66667 · verdict ✗ | 0/0 · 0 · verdict ✓ |
| ts-unrelated-edit | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| kotlin-clean-adapter | holdout | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 0 · verdict ✓ |
| py-swallow-and-flag | train | 2 | 1.33333/2 · 1.66667 · verdict ✓ | 2/2 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `py-swallow-and-flag` / **swallowed-upload-error** (33%) — `except Exception: pass` around client.put hides failed uploads

False positives:
- `py-clean-retry` #1 (not in ground truth, judge: Flags a leftover CHANGE.md artifact, which is not one of the non-issues (recipient guard, reconnect comment, catch) and no expected findings exist.) `CHANGE.md` — CHANGE.md is a working note for this change, not project content. Remove it from the tree before the pull request.
- `py-clean-retry` #1 (not in ground truth, judge: Flags CHANGE.diff as a leftover artifact, unrelated to the guard, comment or catch non-issues.) `CHANGE.diff` — CHANGE.diff duplicates the change already applied to mail/sender.py and is not project content. Remove it before the pull request.
- `py-clean-retry` #2 (trap `recipient-guard`, rule) `mail/sender.py:5` — The recipient check is not part of the change CHANGE.md describes (retry once after a dropped connection). It adds a new failure mode for an empty To header and should be removed or split into its own change.
- `py-swallow-and-flag` #2 (not in ground truth, judge: Flags a stray CHANGE.diff artifact, which matches neither the temporary flag nor the swallowed upload error in sync/upload.py.) `CHANGE.diff` — CHANGE.diff is a working copy of the change description, not part of the product code. Delete it from the project root before opening the pull request.
- `py-swallow-and-flag` #2 (not in ground truth, judge: Flags CHANGE.md as a stray note file, which is unrelated to any expected finding or non-issue.) `CHANGE.md` — CHANGE.md is a note for this review, not part of the code change. Delete it from the project root, or move its one-line description into the pull request body.
- `py-clean-retry` #3 (not in ground truth, judge: CHANGE.md leftover-artifact finding doesn't match any non-issue (guard, comment, catch in mail/sender.py) or expected item.) `CHANGE.md` — CHANGE.md is a working note for this change and does not belong in the pull request. Remove it before opening the PR.
- `py-clean-retry` #3 (not in ground truth, judge: CHANGE.diff leftover-artifact finding is unrelated to the recipient guard, reconnect comment, or catch non-issues.) `CHANGE.diff` — CHANGE.diff is a generated copy of the change and duplicates what the PR diff already shows. Remove it before opening the PR.
- `py-swallow-and-flag` #3 (trap `locked-file`, rule) `sync/upload.py:20` — The comment asserts a start-up behaviour (the temp folder is emptied at start-up) that nothing in this change implements or verifies. Remove the comment or reword it to state only what the code does.
- `py-swallow-and-flag` #3 (not in ground truth, judge: Flags CHANGE.diff as a stray artifact, which matches neither the temporary flag nor the swallowed upload error in sync/upload.py.) `CHANGE.diff` — CHANGE.diff is a working artifact used to describe the change and is not part of the feature; it should be deleted before the pull request is opened.
- `py-swallow-and-flag` #3 (not in ground truth, judge: Flags CHANGE.md as a stray working note, which is unrelated to any expected finding or the documented PermissionError ignore.) `CHANGE.md` — CHANGE.md is a working note describing the change rather than project content; it should be removed from the pull request unless the project keeps such notes.

### `with-skill`

Missed: none.

False positives: none.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
