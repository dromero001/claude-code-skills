# cold-case-review: the plan, written before running it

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
