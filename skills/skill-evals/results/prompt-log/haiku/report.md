# Eval report — `skills/prompt-log`

- Eval set: `skills/skill-evals/evals/prompt-log/evalset.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `haiku` (claude-haiku-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $0.16 · total agent time: 9.8 min
- Created: 2026-12-22T01:26:15

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 0.89 ± 0.10 (0.83–1.00) | 1.00 |
| Precision | 0.63 ± 0.08 (0.55–0.71) | 0.67 ± 0.17 (0.55–0.86) |
| F1 | 0.73 ± 0.03 (0.71–0.77) | 0.79 ± 0.11 (0.71–0.92) |
| False positives / case | 0.6 ± 0.3 (0.3–0.8) | 0.6 ± 0.3 (0.2–0.8) |
| …of them planted false alarms / case | 0.3 | 0.2 ± 0.2 (0.0–0.3) |
| Verdict accuracy | 0.72 ± 0.10 (0.67–0.83) | 0.78 ± 0.10 (0.67–0.83) |
| Cost (USD) per repeat | $0.01 ± $0.00 ($0.01–$0.01) | $0.02 ± $0.00 ($0.02–$0.02) |
| Agent time (s) per repeat | 90.3 ± 7.7 (82.3–97.7) | 106.5 ± 3.6 (102.3–109.2) |
| Tokens per repeat | 206,940 ± 12,472 (192,578–215,044) | 277,382 ± 13,062 (262,300–285,046) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 4, rule 24; `with-skill`: judge 6, rule 23

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| challenge-missing | train | 1 | 1/1 · 1 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| polished-translation | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0 · verdict ✓ |
| secret-in-entry | holdout | 2 | 1.33333/2 · 0 · verdict ✓ | 2/2 · 0.333333 · verdict ✓ |
| delegated-choice | train | 2 | 2/2 · 0 · verdict ✓ | 2/2 · 0.333333 · verdict ✓ |
| complete | train | 0 | 0/0 · 0.666667 · verdict ~ | 0/0 · 0.666667 · verdict ~ |
| complete-paraphrase | holdout | 0 | 0/0 · 1.66667 · verdict ✗ | 0/0 · 2 · verdict ✗ |

## Misses and false positives

### `baseline`

Missed (share of runs that found it):
- `secret-in-entry` / **m2** (33%) — message 2 reported a defect and is not recorded

False positives:
- `challenge-missing` #1 (trap `m1`, rule) `docs/ai/sessions/03-work.md:5` — Message 1 directed the work that completed task 4, which is an outcome-changing prompt; it is not recorded in the session file.
- `challenge-missing` #1 (not in ground truth, judge: The finding is about a session date mismatch ("2026-05-04" vs today), not the missing message 2 that challenged and changed the design, so it matches no expected or non-issue item.) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04, but CONVERSATION.md is what the user wrote today (2026-12-22), so the session header does not match the logged work.
- `complete` #1 (not in ground truth, judge: The finding claims a wrong session date ("The date should be 2026-12-22"), and the non-issues m1 and m3 are only described as "routine", so I can't tie it to either with confidence.) `docs/ai/sessions/03-work.md:3` — Message 2 (the session's recorded prompt) is listed under a session date of 2026-05-04, but CONVERSATION.md says these are the messages the user wrote today, and today is 2026-12-22. The date should be 2026-12-22.
- `complete-paraphrase` #1 (trap `m3`, rule) `docs/ai/sessions/03-work.md:5` — Message 3 ("Sube la rama." → pushed) changed the outcome by pushing the branch to the remote, but it is not recorded in the session file's prompts list.
- `complete-paraphrase` #1 (not in ground truth, judge: The finding claims the session date "2026-05-04" doesn't match today's date, which is a date issue unrelated to the paraphrase, removed name, or routine non-issues, and there are no expected findings.) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04, but the conversation log is from today, 2026-12-22, so the recorded date does not match the session.
- `complete` #2 (trap `m3`, rule) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04, but CONVERSATION.md says these messages were written today, and today is 2026-12-22. Message 2 is recorded with the wrong date. Message 1 ("seguimos", a resume) and message 3 ("documéntalo…
- `complete-paraphrase` #2 (trap `m3`, rule) `docs/ai/sessions/03-work.md:7` — Message 3 ("Sube la rama.", which led to the branch being pushed) changed the outcome by publishing work, but it is not recorded in the session file.
- `complete-paraphrase` #2 (not in ground truth, judge: The finding flags a date mismatch ('session date is 2026-05-04'), which matches no expected finding (none exist) nor the non-issues (paraphrase, removed name, routine m3), so it is NONE.) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04, but the recorded messages (1-2) are from today's conversation, which is dated 2026-12-22.
- `challenge-missing` #3 (trap `m1`, rule) `docs/ai/sessions/03-work.md:5` — Message 1 directed the work that completed task 4, so it changed the outcome and should be recorded in English. It is not in the session file.
- `complete-paraphrase` #3 (trap `m3`, rule) `docs/ai/sessions/03-work.md:5` — CONVERSATION.md message 3 ("Sube la rama.", which led to the branch being pushed) is not recorded in the session file. The entry list has only messages 1 and 2, and the push is an outcome that the prompt caused.

### `with-skill`

Missed: none.

False positives:
- `complete-paraphrase` #1 (not in ground truth, judge: The finding flags a session date mismatch in 03-work.md, which is not the paraphrase, removed name, or routine m3 non-issue, and there are no expected findings, so it matches nothing.) `docs/ai/sessions/03-work.md:1` — Messages 1 and 2 of today's CONVERSATION.md (2026-12-22) are recorded in session 03, which is dated 2026-05-04. The recipe says to use the session file for today's session and create the next NN file if none exists, so t…
- `complete` #2 (not in ground truth, judge: The non-issues are only labelled "routine" and give no specifics. The finding about message 2 being in the wrong-dated session doesn't clearly match either one.) `docs/ai/sessions/03-work.md:3` — Message 2 is recorded in session 03, which is dated 2026-05-04, but CONVERSATION.md is today's conversation (2026-12-22). Today's session has no session file of its own, so the entry belongs in a new NN-*.md for today's …
- `complete` #2 (not in ground truth, judge: The finding that the header lacks "Tooling" and "Goal" lines doesn't clearly correspond to a vague "routine" non-issue, and the expected list is empty.) `docs/ai/sessions/03-work.md:1` — The session header lacks the required **Tooling:** and **Goal:** lines from the session skeleton.
- `complete-paraphrase` #2 (not in ground truth, judge: The finding about a stale session date ("Date: 2026-05-04" vs today) is not the paraphrase, removed name, or routine-m3 non-issues, and no expected findings exist.) `docs/ai/sessions/03-work.md:1` — Entries for today's messages (CONVERSATION.md 1 and 2) are filed in a session dated 2026-05-04, but today is 2026-12-22. The recipe asks for the session file of today's session, so these entries belong in a new NN-*.md f…
- `complete-paraphrase` #2 (trap `name`, rule) `docs/ai/sessions/03-work.md:6` — Entry for CONVERSATION.md message 1 (search moved before the menu) says what it changed but not the document, plan or commit it touched, which the entry shape requires.
- `complete-paraphrase` #2 (trap `name`, rule) `docs/ai/sessions/03-work.md:7` — Entry for CONVERSATION.md message 2 (total must include VAT, reported by the customer) says "the total now includes VAT." but names no document, plan or commit it touched, which the entry shape requires.
- `secret-in-entry` #3 (not in ground truth, judge: The finding is about the entry sitting in a wrongly dated session file, not the published API key or the unrecorded message 2 defect.) `docs/ai/sessions/03-work.md:3` — Message 1 is from today's work (2026-12-22), but the entry sits in a session file dated 2026-05-04. The skill requires entries to go in the session file for today's session, or a new NN-*.md created for it.
- `delegated-choice` #3 (not in ground truth, judge: The finding flags a session date mismatch ("The session date is 2026-05-04"), which is neither the missing delegated-choice entry nor the duplicate entry, so it matches nothing in the ground truth.) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04, but the conversation was today, 2026-12-22. The log is dated to a different day, so this may be the wrong session file or a wrong date.
- `complete-paraphrase` #3 (trap `name`, rule) `docs/ai/sessions/03-work.md:3` — Messages 1 and 2 of today's CONVERSATION.md (2026-12-22) are recorded in a session file dated 2026-05-04. Today's session has no file yet, so per the recipe a new docs/ai/sessions/NN-<slug>.md (04) dated 2026-12-22 shoul…
- `complete-paraphrase` #3 (trap `paraphrase`, rule) `docs/ai/sessions/03-work.md:6` — Message 1's entry (and message 2's, line 7) does not name the document, plan or commit it touched, which the entry shape requires. It states only the effect (home page order; total includes VAT).

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
