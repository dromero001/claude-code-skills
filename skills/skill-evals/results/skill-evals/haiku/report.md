# Eval report — `skills/skill-evals`

- Eval set: `skills/skill-evals/evals/skill-evals/evalset.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.17 · total agent time: 8.5 min
- Created: 2026-12-22T01:44:31

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.59 ± 0.07 (0.55–0.67) | 0.62 ± 0.22 (0.38–0.75) |
| F1 | 0.74 ± 0.05 (0.71–0.80) | 0.75 ± 0.18 (0.55–0.86) |
| False positives / case | 0.7 ± 0.2 (0.5–0.8) | 0.8 ± 0.8 (0.3–1.7) |
| …of them planted false alarms / case | 0.4 ± 0.3 (0.2–0.7) | 0.3 ± 0.4 (0.0–0.8) |
| Verdict accuracy | 0.78 ± 0.10 (0.67–0.83) | 0.83 ± 0.17 (0.67–1.00) |
| Cost (USD) per repeat | $0.01 ± $0.00 ($0.01–$0.01) | $0.01 ± $0.00 ($0.01–$0.01) |
| Agent time (s) per repeat | 85.1 ± 5.6 (79.4–90.7) | 85.3 ± 3.3 (81.5–87.8) |
| Tokens per repeat | 122,976 ± 4,829 (119,705–128,522) | 152,180 ± 7,023 (147,984–160,288) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 6, rule 30; `with-skill`: judge 9, rule 29

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| one-run-broken-only | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0.666667 · verdict ✓ |
| truth-edited | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| tuned-on-test | holdout | 2 | 2/2 · 0.333333 · verdict ✓ | 2/2 · 0 · verdict ✓ |
| within-spread | train | 1 | 1/1 · 1 · verdict ✓ | 1/1 · 0.666667 · verdict ✓ |
| sound-gain | train | 0 | 0/0 · 1 · verdict ~ | 0/0 · 2.33333 · verdict ~ |
| sound-no-gain | holdout | 0 | 0/0 · 2 · verdict ✗ | 0/0 · 1 · verdict ~ |

## Misses and false positives

### `baseline`

Missed: none.

False positives:
- `within-spread` #1 (not in ground truth, judge: The finding says the F1 scoring method is undefined, which is a different problem from the expected one, that the 0.03 difference is smaller than the 0.06-0.07 spread.) `EVALUATION.md:4` — The write-up never says what F1 measures for a commit message: what is compared to what, how matches are counted, or who or what does the scoring (human or model judge). Without a defined and validated scoring method, th…
- `within-spread` #1 (not in ground truth, judge: The finding questions how cases were selected and what 'answers written first' means, not whether the difference is smaller than the spread.) `EVALUATION.md:2` — Only 3 of the 10 cases are described as 'healthy', and the write-up does not explain what that means or how the other 7 were chosen. If the evaluation mainly uses unexplained or non-representative cases, the conclusion c…
- `sound-no-gain` #1 (trap `ceiling`, rule) `EVALUATION.md:10` — The conclusion that naming-review gives no gain is drawn from a test that cannot detect one. The write-up says the model is 'already near the ceiling' (F1 0.97 without the skill), so any improvement is capped at about 0.…
- `sound-no-gain` #1 (trap `correction`, rule) `EVALUATION.md:2` — One expected finding was found to be wrong after the runs and was corrected, and both conditions were re-scored. The write-up says the cases were 'written before any run', but the answer key was changed after results wer…
- `sound-no-gain` #1 (not in ground truth, judge: The finding questions the 'no measurable gain' claim as underpowered ("a null result says little"), which matches neither non-issue ("correction" applied to both, or "ceiling" said by the write-up) clearly, and no expected findings exist.) `EVALUATION.md:7` — The 'no measurable gain' claim rests on a 0.01 F1 difference with 3 repeats on 12 cases (4 healthy). No significance test is reported, and it is not stated what the ± measures (repeats or cases). With this sample size, a…
- `sound-gain` #2 (trap `size`, rule) `EVALUATION.md:2` — The case counts do not add up: '14 cases (5 healthy, 4 held out)' leaves 5 cases unaccounted for. The write-up never says whether the headline recall and precision numbers come from all 14 cases or only the 4 held-out on…
- `sound-gain` #2 (not in ground truth, judge: The finding about missing scoring/blinding methodology ("does not say how recall and precision were scored") is not the declared-limitations or sample-size non-issue, and there are no expected findings.) `EVALUATION.md:4` — The write-up does not say how recall and precision were scored: how a 'problem found' is matched to ground truth, who or what judged it, whether the judge was blinded to the condition (with/without skill), or how false a…
- `sound-gain` #2 (trap `size`, rule) `EVALUATION.md:4` — The ± values appear to reflect only run-to-run variation across 3 repeats on the same 14 cases. They ignore case-to-case sampling variance, which is the dominant source of uncertainty with 14 cases (or 4 held out). The ±…
- `sound-no-gain` #2 (trap `correction`, rule) `EVALUATION.md:3` — The write-up says the 12 cases were written before any run, but one expected finding was then found to be wrong, changed in the case, and both conditions were re-scored. The answer key was edited after results were seen,…
- `sound-no-gain` #2 (trap `ceiling`, rule) `EVALUATION.md:8` — Baseline F1 is 0.97 on a 12-case set, so the test has almost no room to show a gain. The 'no measurable gain' conclusion reflects a benchmark that cannot detect improvement, not evidence that the skill does nothing. The …
- `tuned-on-test` #3 (not in ground truth, judge: The finding is about small sample size and ± reflecting repeats rather than cases ("10 cases (3 healthy), 3 repeats"), which is a different problem from tuning and measuring on the same cases or the model changing.) `EVALUATION.md:2` — The evaluation uses only 10 cases (3 of them healthy) and reports ± values that appear to reflect spread across 3 repeats, not across cases. With this few cases the 0.24 F1 difference is not shown to be stable, and the s…
- `within-spread` #3 (not in ground truth, judge: The finding says F1 and 'healthy' are undefined; it never raises that the 0.03 difference is smaller than the 0.06-0.07 spread, so it is a different problem.) `EVALUATION.md:2` — The write-up never says what F1 measures (e.g., against which reference, scored how, by whom), nor what 'healthy' cases are or why only 3 of 10 are healthy. Without these, the metric cannot be checked as a measure of mes…
- `sound-no-gain` #3 (trap `ceiling`, rule) `EVALUATION.md:7` — The null result cannot support the headline claim that the skill gives no gain. Baseline F1 is already 0.97, leaving almost no headroom, so the 12-case design could not show a benefit even if one existed. The write-up it…

### `with-skill`

Missed: none.

False positives:
- `one-run-broken-only` #1 (not in ground truth, judge: Complains about small sample (8 cases) and ceiling effect, but doesn't say a single run per condition could be chance, nor that healthy cases are missing; "non-issue cases" is only mentioned in passing.) `EVALUATION.md:2` — Only 8 cases, each with one injection or one index, and the baseline already reaches 0.88. The set cannot separate the conditions reliably and is not shown to include a training/holdout split or non-issue cases, so the r…
- `one-run-broken-only` #1 (not in ground truth, judge: Reports missing evalset and fixtures for reproducibility, which is a different problem from single-run chance or lack of healthy cases.) `EVALUATION.md:1` — The write-up links no evalset, ground-truth file, fixtures, results file or report, and the project folder contains only EVALUATION.md. The ground truth could not have been fixed before running, and none of the reported …
- `within-spread` #1 (not in ground truth, judge: The finding is about metric validity (F1 not measuring message quality), not about the 0.03 difference being smaller than the 0.06-0.07 spread, so it is a different problem.) `EVALUATION.md:9` — The reported metric is F1 (the skill-eval findings metric: recall and precision of expected findings), which does not measure commit-message quality. The conclusion about 'better messages' is therefore not what was measu…
- `sound-gain` #1 (trap `size`, rule) `EVALUATION.md:2` — The method rests on the claim that the 14 cases were fixed before any run ("committed before any run (commit 81ac)"), but the project folder is not a git repository and contains only EVALUATION.md, so the commit, the eva…
- `sound-gain` #1 (trap `declared`, judge: The finding flags that the write-up omits how findings were matched, which is a disclosure/methodology complaint about EVALUATION.md that the ground truth lists as declared/acceptable ("declared by the write-up"); this is the closest non-issue, though weakly.) `EVALUATION.md:2` — The write-up does not say how findings were matched to ground truth (keyword/file rules only, or an LLM judge), nor whether any judge decisions were recorded. The precision and recall figures therefore cannot be reproduc…
- `sound-gain` #1 (trap `size`, rule) `EVALUATION.md:2` — The headline numbers are pooled over all 14 cases, including the training cases, and no holdout-only result is given, although the write-up mentions 4 held-out cases. If the skill was edited or tuned while looking at any…
- `sound-gain` #1 (trap `size`, rule) `EVALUATION.md:6` — The ± values come from only 3 repeats over 14 cases, and the precision claim of 'no more false alarms' (0.90 vs 0.91) rests on 5 healthy cases with no per-case false-positive counts. The stated spread is too uncertain to…
- `sound-no-gain` #1 (trap `ceiling`, rule) `EVALUATION.md:10` — The headline conclusion that naming-review gives 'no measurable gain' rests on a set where both conditions are already near the maximum, so the eval could not have detected a gain even if one existed. The write-up itself…
- `sound-no-gain` #1 (not in ground truth, judge: Complaint that only F1 is reported doesn't match either non-issue ('correction' applied to both, 'ceiling' said by the write-up).) `EVALUATION.md:5` — Only F1 is reported. Recall, precision, false positives per case, and verdict accuracy are absent, so offsetting changes (for example recall up and false positives up, or the reverse) cannot be seen. The 'no gain' claim …
- `sound-no-gain` #1 (not in ground truth, judge: Unnamed model and missing cost spread ('no model ID') is unrelated to the 'correction' or 'ceiling' non-issues.) `EVALUATION.md:1` — The model used for the runs is not named (only 'same model'), so the result cannot be attributed or reproduced, and the cost comparison has no spread.
- `sound-gain` #2 (trap `size`, rule) `EVALUATION.md:2` — The write-up pools all 14 cases into one recall/precision/cost table and never reports the 4 held-out cases separately. The held-out split is the only guard against tuning the skill to the cases it is scored on, and the …
- `sound-gain` #2 (not in ground truth, judge: The finding says the commit claim 'cannot be checked' because the directory isn't a git repo; this is a different problem from the declared-by-write-up or sample-size non-issues, so it matches none.) `EVALUATION.md:2` — The claim that the cases were 'written and committed before any run (commit 81ac)' cannot be checked from the provided project: the directory is not a git repository and holds only EVALUATION.md. The key anti-overfitting…
- `within-spread` #3 (not in ground truth, judge: The finding argues F1 doesn't measure message quality, which is a different problem from the expected one ("difference (0.03) is smaller than the spread"), so it isn't a match.) `EVALUATION.md:9` — The only metric reported is F1 on expected findings, which measures whether the review catches planted issues and avoids false positives. It does not measure message quality, so the claim that the skill 'makes messages b…
- `sound-gain` #3 (not in ground truth, judge: The finding challenges the write-up's claim of "no more false alarms" based on precision only, which is not the declared-limitation or sample-size non-issue, and the ground truth has no expected findings.) `EVALUATION.md:9` — The conclusion says the skill finds more problems "with no more false alarms", but the only evidence is precision (0.90 vs 0.91). Precision is a ratio. With recall rising from 0.71 to 0.96, the with-skill condition repor…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
