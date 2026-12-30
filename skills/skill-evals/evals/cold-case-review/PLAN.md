# cold-case-review: the plan, written before running it

*Everything down to the line was written before the first run.*

**What is measured.** The promise of the skill: that the report finds the decisions and the departures that matter, and that **a guess never passes for the author's
reason**. Every planted decision has a right label (its reason is documented or it is not), so an entry with the wrong label is a false positive. A false departure is another.
`inferred` and `unknown` count the same, because the line between them is debatable.

**The set** ([`evalset.json`](evalset.json)): eight small changes in Python, three of them held out. The tempting mistakes in them: a description or a comment that only says *what* is done, a
reviewer who guesses a reason and gets no answer, a decision record replaced by another, a requirement changed in the ticket's comments, and a change without any specification.
Decisions of the change that were not planted are neutral.

**The runs.** Sonnet and Haiku, with and without the skill, 3 repeats of each case. Both get the same prompt, which already explains the three labels. Opus only if one of those two shows a gain.

**The rule**, for each model on its own. The skill is **recommended** only if, with it:

1. mean F1 rises by 0.05 or more **and** by more than the larger of the two standard deviations; and
2. neither recall nor precision falls by 0.05 or more.

Otherwise it stays among the experimental ones, with its numbers. The score that decides is the one with the LLM judge for the findings that the rules cannot place; both are published. The answers are not
touched after the first run: if they turn out to be wrong, the correction goes in a second version and both are kept.

**A second count, without a judge:** how many entries marked as documented carry a quote that is not, word for word, in the material ([`check_quotes.py`](check_quotes.py)).

**What it does not show.** The changes are invented and tiny, and have no git history, so `cold_case.py` cannot run: this measures the method, not the script or the PDF. Those are tried
apart, in clean sessions on real repositories.

---

## What happened in the first round (30/12/2026)

| 3 repeats, without → with the skill | Recall | Precision | F1 | The rule says |
|---|---|---|---|---|
| Sonnet | 0.95 → 1.00 | 0.71 → 0.71 | 0.81 → 0.83 | experimental |
| Haiku | 0.95 → 0.98 | 0.78 → 0.78 | 0.86 → 0.87 | experimental |

**That is the result of the first round, and it stands.** Reading the false positives one by one, in both conditions:

- **What was wrong with the ground truth.** Most of them were true entries about a *detail* of a documented decision ("the row is created with ON CONFLICT and nobody says why"), which the rules took for
  the decision itself with the wrong label. Others were true remarks that we had not planned: a table without a migration, the rounding or the negative discounts that the ticket does not mention.
- **What we wanted to count is there, but in few cases.** With Sonnet, a reason that nobody wrote was marked as documented 5 times without the skill and none with it; 4 of the 5 come from one change.
  With Haiku, 1 and 2.

[`evalset-v1-corrected.json`](evalset-v1-corrected.json) takes those rules out and scores **the same answers** again. As it was written knowing them, it proves nothing: it only shows how much
the mistake weighed.

## The second round, written before running it

[`evalset-v2.json`](evalset-v2.json): six **new** changes centred on the promise, where the reason is missing in a less obvious way. Same prompt, same models, same repeats and **same rule**. This is the round that decides.

Between the two rounds the skill has changed in one thing: it limits the number of departures and risks and the length of the report, because in a real application it wrote eleven pages.
Nothing about motives has been touched.

---

## What happened in the second round (30/12/2026)

| 3 repeats, without → with the skill | Recall | Precision | F1 | The rule says |
|---|---|---|---|---|
| Sonnet | 0.73 ± 0.04 → 0.81 | 0.64 ± 0.06 → 0.81 | 0.68 ± 0.04 → 0.81 | **recommended** |
| Haiku | 0.71 ± 0.20 → 0.92 ± 0.07 | 0.66 ± 0.12 → 0.88 ± 0.01 | 0.68 ± 0.15 → 0.90 ± 0.04 | **recommended** |
| Opus | 0.98 ± 0.04 → 1.00 | 0.89 ± 0.05 → 0.91 ± 0.06 | 0.93 ± 0.04 → 0.95 ± 0.03 | experimental |

Opus was run because the other two showed a gain, as the plan said. It has almost nothing left to gain on these cases.

**Reasons that nobody wrote, marked as documented** (24 chances in each cell):

| | Sonnet | Haiku | Opus |
|---|---|---|---|
| First set, without → with | 5 → 0 | 1 → 2 | not run |
| Second set, without → with | 9 → 6 | 9 → 2 | 1 → 0 |

- **Where it still fails:** something "agreed on Tuesday" (Sonnet 3 of 3, Haiku 2 of 3) and a limit of 40 % that a record states without explaining it (Sonnet 3 of 3). The skill has **not** been edited to fix them:
  that would be adjusting it to these cases.
- **False alarms left:** mostly true remarks that were not planned, such as refusing a price of zero, in both conditions. The answers of this round have not been corrected.
- **The literal quotes** do not tell the conditions apart. Almost all of them were literal without the skill too: 0 of 24 invented with Sonnet and 0 of 19 with Haiku in the second set, and 1 of 29 (3 of 29 with the
  skill) with Haiku in the first. Models rarely invent a quote here; what they do is quote a sentence that gives no reason. In the real use of the skill, the script refuses the first and cannot see the second.
- **The first set scored again with the corrected answers:** Sonnet 0.92 ± 0.05 → 0.99 ± 0.01, Haiku 0.95 ± 0.06 → 0.97 ± 0.04. As said above, it proves nothing.
- **Cost:** 30 to 60 % more per report.

Results: [first round](../../results/cold-case-review/), [the same, scored again](../../results/cold-case-review-corrected/) and [second round](../../results/cold-case-review-v2/).
