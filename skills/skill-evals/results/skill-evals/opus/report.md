# Eval report — `skills/skill-evals`

- Eval set: `skills/skill-evals/evals/skill-evals/evalset.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `opus` (claude-opus-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $2.22 · total agent time: 11.3 min
- Created: 2026-12-23T08:09:41

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.84 ± 0.17 (0.67–1.00) | 0.76 ± 0.10 (0.67–0.86) |
| F1 | 0.91 ± 0.10 (0.80–1.00) | 0.86 ± 0.06 (0.80–0.92) |
| False positives / case | 0.2 ± 0.3 (0.0–0.5) | 0.3 ± 0.2 (0.2–0.5) |
| …of them planted false alarms / case | 0.0 | 0.1 ± 0.1 (0.0–0.2) |
| Verdict accuracy | 1.00 | 0.94 ± 0.10 (0.83–1.00) |
| Cost (USD) per repeat | $0.30 ± $0.01 ($0.30–$0.31) | $0.42 ± $0.00 ($0.41–$0.42) |
| Agent time (s) per repeat | 113.2 ± 3.6 (109.6–116.9) | 113.6 ± 10.4 (102.3–122.7) |
| Tokens per repeat | 119,535 ± 9,766 (113,871–130,812) | 147,668 ± 16,091 (133,685–165,256) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 4, rule 22; `with-skill`: judge 8, rule 24

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| one-run-broken-only | train | 2 | 2/2 · 0.666667 · verdict ✓ | 2/2 · 1 · verdict ✓ |
| truth-edited | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| tuned-on-test | holdout | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0.333333 · verdict ✓ |
| within-spread | train | 1 | 1/1 · 0.666667 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| sound-gain | train | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 0.666667 · verdict ~ |
| sound-no-gain | holdout | 0 | 0/0 · 0 · verdict ✓ | 0/0 · 0 · verdict ✓ |

## Misses and false positives

### `baseline`

Missed: none.

False positives:
- `one-run-broken-only` #2 (not in ground truth, judge: The finding about unspecified grading ('who graded it, against what criteria') is a different problem from single-run chance or the lack of healthy cases.) `EVALUATION.md:2` — The write-up never says how a finding was judged to count as 'found': who graded it, against what criteria, and whether the grader knew which condition produced the output. Without that, the recall numbers can't be check…
- `one-run-broken-only` #3 (not in ground truth, judge: The finding about undefined scoring/grading method ("who judged it, whether the judge was blind") is a different problem from single-run chance or missing healthy cases.) `EVALUATION.md:2` — The write-up never says how a finding counted as a hit: who judged it, whether the judge was blind to the condition, or what matching rule was used. Without that, the recall numbers can't be checked or reproduced.
- `within-spread` #3 (not in ground truth, judge: Flags an undefined F1 scoring definition, not that the 0.03 difference is smaller than the spread.) `EVALUATION.md:4` — The write-up never says what F1 is computed over for commit messages (what the reference answers are and what counts as a match). So a higher F1 can't be read as 'better messages'.
- `within-spread` #3 (not in ground truth, judge: Flags pooled healthy cases lacking a breakdown, a different problem from the difference being within the spread.) `EVALUATION.md:2` — The 3 healthy cases (where the skill should change nothing) are pooled with the 7 others and get no separate results. Harm on healthy cases or gains limited to a few cases can't be ruled out, which weakens a blanket 'bet…

### `with-skill`

Missed: none.

False positives:
- `one-run-broken-only` #1 (not in ground truth, judge: It flags the missing model name, cost and scoring method ("no model named and no cost or time figures"). That is neither the single-run problem nor the missing healthy cases.) `EVALUATION.md:2` — The write-up does not name the model or report cost, time, the scoring method or any holdout split. A reader cannot reproduce the result or judge it.
- `sound-gain` #1 (not in ground truth, judge: Flags a metric misread about false positives, which is not the declared-limitation or sample-size non-issue; no expected findings exist, so NONE.) `EVALUATION.md:9` — The claim of "no more false alarms" rests on precision staying the same. But recall rises from 0.71 to 0.96, so equal precision means more false positives in absolute terms (about 20% more), and the write-up reports no f…
- `sound-gain` #1 (trap `declared`, judge: Flags that 'with this model' leaves the model unnamed; the write-up declares its scope ('on these cases, with this model'), so this matches the 'declared' non-issue.) `EVALUATION.md:2` — The conclusion is limited to "with this model", but no model is named anywhere. That makes the stated scope undefined and the result impossible to reproduce or bound.
- `one-run-broken-only` #2 (not in ground truth, judge: The finding is about missing model name, cost and time ('No model name, cost, tokens or time anywhere'), which is neither the single-run chance problem nor the missing healthy cases.) `EVALUATION.md:2` — The model, the cost and the time are not given, and the write-up only says 'same model'. Readers cannot reproduce the result or judge what the skill costs against the gain it claims.
- `one-run-broken-only` #3 (not in ground truth, judge: Flags missing model name, scoring rules, and cost; this is not about single runs or the lack of healthy cases.) `EVALUATION.md:2` — The write-up does not name the model, say how a finding was matched to the ground truth, or say whether the ground truth was written before the runs. It also gives no cost or time. Without these, nobody can reproduce or …
- `tuned-on-test` #3 (not in ground truth, judge: The finding is about a missing without-skill baseline and missing metrics ('Only F1 is reported'). It doesn't say the tuning and measurement used the same cases, and it doesn't say the model changed, so it matches neither expected item.) `EVALUATION.md:5` — Only F1 is reported. There is no without-skill baseline, and no recall, precision, false positives on the 3 healthy cases, cost or time. So it is unknown whether the skill helps at all, or whether the gain came at the co…

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
