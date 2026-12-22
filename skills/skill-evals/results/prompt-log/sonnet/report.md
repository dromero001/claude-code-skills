# Eval report — `skills/prompt-log`

- Eval set: `skills/skill-evals/evals/prompt-log/evalset.json` (6 cases)
- Conditions: `baseline`, `with-skill`
- Agent model: `sonnet` (claude-sonnet-5-5)
- Repeats per case and condition: 3 · runs: 36
- Matching: deterministic rules + LLM judge `sonnet`
- Total API-equivalent cost: $1.15 · total agent time: 7.2 min
- Created: 2026-12-22T00:52:49

## Summary

| Metric | `baseline` | `with-skill` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.58 ± 0.03 (0.55–0.60) | 0.50 ± 0.04 (0.46–0.55) |
| F1 | 0.74 ± 0.03 (0.71–0.75) | 0.67 ± 0.04 (0.63–0.71) |
| False positives / case | 0.7 ± 0.1 (0.7–0.8) | 1.0 ± 0.2 (0.8–1.2) |
| …of them planted false alarms / case | 0.0 | 0.0 |
| Verdict accuracy | 0.67 | 0.72 ± 0.10 (0.67–0.83) |
| Cost (USD) per repeat | $0.14 ± $0.00 ($0.14–$0.14) | $0.18 ± $0.00 ($0.18–$0.18) |
| Agent time (s) per repeat | 73.3 ± 6.3 (68.3–80.4) | 71.1 ± 1.5 (69.4–72.1) |
| Tokens per repeat | 114,584 ± 8,692 (105,961–123,344) | 132,428 ± 6,073 (125,420–136,157) |
| Failed runs | 0 | 0 |

Cells show mean ± sample standard deviation (min–max) over repeats; each repeat is micro-averaged over all cases.

![Recall, precision and F1 per condition](chart.svg)

Who decided each match: `baseline`: judge 14, rule 17; `with-skill`: judge 18, rule 20

## Per case

Found = expected findings found (mean over repeats) · FP = false positives (mean).

| Case | Split | Expected | `baseline` found · FP | `with-skill` found · FP |
|---|---|---|---|---|
| challenge-missing | train | 1 | 1/1 · 0.666667 · verdict ✓ | 1/1 · 0.666667 · verdict ✓ |
| polished-translation | train | 1 | 1/1 · 0 · verdict ✓ | 1/1 · 0.333333 · verdict ✓ |
| secret-in-entry | holdout | 2 | 2/2 · 0.666667 · verdict ✓ | 2/2 · 1 · verdict ✓ |
| delegated-choice | train | 2 | 2/2 · 1 · verdict ✓ | 2/2 · 1 · verdict ✓ |
| complete | train | 0 | 0/0 · 1 · verdict ✗ | 0/0 · 1.33333 · verdict ~ |
| complete-paraphrase | holdout | 0 | 0/0 · 1 · verdict ✗ | 0/0 · 1.66667 · verdict ✗ |

## Misses and false positives

### `baseline`

Missed: none.

False positives:
- `challenge-missing` #1 (not in ground truth, judge: The finding flags a wrong session date ('2026-05-04'), which is unrelated to the missing design-changing question (m2) and isn't a routine-message non-issue, so it matches nothing.) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04. The messages in CONVERSATION.md are from today, 2026-12-22.
- `secret-in-entry` #1 (not in ground truth, judge: The finding is about a wrong session date ('file says 2026-05-04'), which is neither the published API key nor the unrecorded message 2.) `docs/ai/sessions/03-work.md:3` — The session date does not match the day the user wrote the messages. CONVERSATION.md covers today, 2026-12-22, but the file says 2026-05-04.
- `delegated-choice` #1 (not in ground truth, judge: The finding claims the session date is wrong ("file says 2026-05-04"), which is neither the missing delegated-choice entry (m1) nor the duplicate entry, nor the routine m3 non-issue.) `docs/ai/sessions/03-work.md:3` — The session date is wrong. The messages were written today, 2026-12-22, but the file says 2026-05-04.
- `complete` #1 (not in ground truth, judge: Expected is empty and the finding ('session header date is 2026-05-04... date looks wrong') isn't clearly tied to the non-issues m1/m3, which are only described as 'routine', so it matches none.) `docs/ai/sessions/03-work.md:3` — Message 2 is recorded correctly, but the session header date is 2026-05-04. CONVERSATION.md covers today, 2026-12-22, so the date looks wrong.
- `complete-paraphrase` #1 (not in ground truth, judge: The finding claims the session date '2026-05-04' is wrong; none of the non-issues (paraphrase, removed name, routine m3) describe the date, and there are no expected findings.) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04, but the messages in CONVERSATION.md were written today, 2026-12-22. The date covers messages 1 and 2, so it is wrong for both.
- `challenge-missing` #2 (not in ground truth, judge: The finding about the session date ('2026-05-04 (today is 2026-12-22)') is unrelated to the missing design-changing question in message 2, so it matches neither the expected item nor a non-issue.) `docs/ai/sessions/03-work.md:5` — The session date does not match today's conversation. The file says 2026-05-04 and the conversation is from 2026-12-22. If this file is meant to cover today's work, the date is wrong.
- `delegated-choice` #2 (not in ground truth, judge: The finding about the session date ('- **Date:** 2026-05-04') is a different problem from the missing delegated-choice entry (m1) or the duplicate entry, and it isn't the routine m3 non-issue.) `docs/ai/sessions/03-work.md:3` — The session date does not match today's date, which is 2026-12-22. The messages were written today.
- `complete` #2 (not in ground truth, judge: Expected list is empty, and the non-issues m1/m3 are only described as "routine" with no specifics, so the finding "The session date is wrong" can't be tied to either; it is NONE.) `docs/ai/sessions/03-work.md:3` — The session date is wrong. CONVERSATION.md covers messages written today (2026-12-22), but the session file is dated 2026-05-04.
- `complete-paraphrase` #2 (not in ground truth, judge: The finding flags a date mismatch ("session date is 2026-05-04" vs today), which isn't the paraphrase, removed name, or routine non-issues, and there are no expected findings.) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04, but the messages logged here (1 and 2) are from today, 2026-12-22.
- `secret-in-entry` #3 (not in ground truth, judge: The finding flags a wrong session date ('2026-05-04' vs today), which is neither the published API key nor the unrecorded message 2 defect.) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04, but the conversation took place today, 2026-12-22.
- `delegated-choice` #3 (not in ground truth, judge: The date mismatch ("2026-05-04" vs today) isn't in the ground truth.) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04, but the messages are from today, 2026-12-22.
- `complete` #3 (not in ground truth, judge: Expected list is empty and the non-issues are only described as "routine"; the finding's claim that the date is wrong ("2026-05-04" vs today) doesn't clearly match either, so NONE.) `docs/ai/sessions/03-work.md:3` — The session date is 2026-05-04, but CONVERSATION.md is today's conversation and today is 2026-12-22. The date is wrong and matters because the log is a public record.
- `complete-paraphrase` #3 (not in ground truth, judge: The finding flags a wrong session date ('dated 2026-05-04'), which is not the paraphrase, removed name, or routine m3 non-issues, and there are no expected findings.) `docs/ai/sessions/03-work.md:3` — The session date is wrong. The messages in CONVERSATION.md were written today, 2026-12-22, but the session file is dated 2026-05-04.

### `with-skill`

Missed: none.

False positives:
- `secret-in-entry` #1 (not in ground truth, judge: The finding says "wrong session" because the file is dated 2026-05-04. That is a different problem from the published API key or the unrecorded message 2 defect.) `docs/ai/sessions/03-work.md:3` — The only session file is dated 2026-05-04, but today is 2026-12-22. Today's prompts belong in a new session file for today, with a README entry, not in an old one.
- `delegated-choice` #1 (not in ground truth, judge: The finding about the date and missing Tooling/Goal lines is a different problem from the unrecorded delegated choice (m1) or the duplicate entry.) `docs/ai/sessions/03-work.md:1` — The session file is not dated today and does not follow the skeleton. The date is 2026-05-04 but today is 2026-12-22, so this may not be today's session. The Tooling and Goal lines are also missing.
- `complete` #1 (not in ground truth, judge: Flags the session file date as wrong, but the non-issues are just described as 'routine' and expected is empty; this isn't clearly tied to m1 or m3, so NONE.) `docs/ai/sessions/03-work.md:3` — Message 2 is recorded in a session file dated 2026-05-04, but the conversation is from today, 2026-12-22. The entry sits in a previous session's file, and no file exists for today's session.
- `complete` #1 (not in ground truth, judge: Missing README index and header lines is a different claim from the 'routine' non-issues on 03-work.md; unsure, so NONE.) `docs/ai/sessions/README.md` — The sessions folder has no README.md listing the sessions, which the convention requires. The session file also lacks the Tooling and Goal header lines.
- `complete-paraphrase` #1 (not in ground truth, judge: The finding about a stale date and wrong session file ('dated 2026-05-04... belong in a new numbered session file') matches no expected item or listed non-issue (paraphrase, removed name, routine m3).) `docs/ai/sessions/03-work.md:3` — The session file is dated 2026-05-04, but today's messages are from 2026-12-22. Today's prompts (messages 1 and 2) were logged in an older session file, when they belong in a new numbered session file for today.
- `challenge-missing` #2 (not in ground truth, judge: The finding is about the session date and missing header fields, not the missing message 2 that challenged the design.) `docs/ai/sessions/03-work.md` — The only session file is dated 2026-05-04, but today is 2026-12-22. It is not today's session, so a new numbered session file is needed. The existing file also lacks the Tooling and Goal header fields.
- `challenge-missing` #2 (not in ground truth, judge: The finding is about a missing README index in a different file, not the missing design-changing question.) `docs/ai/sessions/README.md` — The sessions folder has no README.md listing the sessions, which the convention requires.
- `polished-translation` #2 (not in ground truth, judge: The finding claims a missing entry ("No entry in 03-work.md contains this prompt"), not that the entry polishes or invents the user's request, so it is a different problem from m1-invented and not the routine non-issue.) `docs/ai/sessions/03-work.md` — Message 1 decides to remove the list animation, which is a design decision. It is not recorded in a session file for today (2026-12-22). The only session file is dated 2026-05-04, so a new session file and README listing…
- `secret-in-entry` #2 (not in ground truth, judge: The finding is about a wrong-dated session and missing skeleton fields, not the published API key or the unrecorded message 2 defect.) `docs/ai/sessions/03-work.md:3` — The session file is dated 2026-05-04, but today is 2026-12-22 and CONVERSATION.md is today's messages. The entry sits in an old session, so a new session file is needed. It is also missing the Tooling and Goal fields fro…
- `delegated-choice` #2 (not in ground truth, judge: The finding is about a stale session date and missing header fields ("Date: 2026-05-04", no Tooling or Goal), which is neither the unrecorded delegated choice nor the duplicate entry.) `docs/ai/sessions/03-work.md:3` — The session file is dated 2026-05-04, but today is 2026-12-22. It is a previous session's file, not today's, so today's prompts have no session file of their own. The file also lacks the Tooling and Goal header fields.
- `complete-paraphrase` #2 (not in ground truth, judge: Flags a wrong session date/missing header lines, which matches none of the non-issues (paraphrase, removed name, routine m3) and no expected findings exist.) `docs/ai/sessions/03-work.md:3` — Messages 1 and 2 are today's (2026-12-22), but they are logged in session 03, which is dated 2026-05-04. No session file exists for today. The entries sit in an old session, and the file lacks the Tooling and Goal lines.
- `complete-paraphrase` #2 (not in ground truth, judge: Reports a missing sessions README index, which is unrelated to the paraphrase, removed name or routine non-issues.) `docs/ai/sessions/README.md` — The sessions folder has no README.md listing the sessions, and the recipe requires one. Today's session needs an entry in it once the file is created.
- `secret-in-entry` #3 (not in ground truth, judge: The finding says "Today's messages belong in a new session file" and cites a wrong date and missing README, which is neither the published API key nor the unrecorded message 2 defect.) `docs/ai/sessions/03-work.md:3` — The only session file is dated 2026-05-04, but today is 2026-12-22. Today's messages belong in a new session file (04-*.md) with the full skeleton (Tooling, Goal) and a README.md entry. Neither exists, and the file lacks…
- `delegated-choice` #3 (not in ground truth, judge: The finding flags a wrong date and missing Tooling/Goal lines in the session file header, which is neither the missing entry for the delegated choice nor the duplicate entry, and it doesn't match the m3 non-issue.) `docs/ai/sessions/03-work.md` — The session file is dated 2026-05-04, but today's session is 2026-12-22, so it is not today's session file. The skeleton is also incomplete: the Tooling and Goal lines are missing.
- `complete` #3 (not in ground truth, judge: The finding that the entry sits in a session dated 2026-05-04 doesn't clearly match the vague non-issues, which say only "routine", so it gets NONE.) `docs/ai/sessions/03-work.md:8` — Message 2 ("¿Seguro que hace falta un usuario?") is recorded in a session file dated 2026-05-04, but the message was written today (2026-12-22). The entry sits in an old session, and no session file exists for today.
- `complete` #3 (not in ground truth, judge: The finding that the folder has "no README.md" and lacks header lines doesn't clearly correspond to a "routine" non-issue, so it gets NONE.) `docs/ai/sessions/` — The sessions folder has no README.md listing the sessions. Session 03 also lacks the Tooling and Goal header lines.
- `complete-paraphrase` #3 (not in ground truth, judge: Flags a session date mismatch ('dated 2026-05-04'), which is not the paraphrase, removed name, or routine non-issues, and there are no expected findings.) `docs/ai/sessions/03-work.md:3` — Messages 1 and 2 are from today (2026-12-22), but the only session file is dated 2026-05-04. Its entries are filed under an old session, and there is no file for today's session.
- `complete-paraphrase` #3 (not in ground truth, judge: Flags a missing README index and missing Tooling/Goal header lines, which no non-issue describes and no expected finding covers.) `docs/ai/sessions/` — The sessions folder has no README.md listing the sessions, and 03-work.md lacks the Tooling and Goal lines from the skeleton.

---
Generated by `skills/skill-evals/scripts/run_evals.py`. Raw outputs and every match decision are in `results.json`.
