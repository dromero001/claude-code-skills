# test-gaps on a large change: the plan, written before running it

The first sets are too easy for Sonnet: it finds every gap by reading, with or without the skill, so they cannot tell whether the skill is worth its cost. The
skill's own README said it: "the scripts should matter more on large changes [...] this eval does not show that".

**The set** ([`evalset-large.json`](evalset-large.json)): one change of 17 source files, twice. One version has four gaps spread among good tests; the other has
those tests too, to count false alarms. Neither the code nor the tests carry any hint.

**The runs**: Sonnet and Haiku, with and without the skill, 5 repeats of each case. Same prompt as in the first sets.

**The rule**, for each model on its own. The skill **stays** recommended for that model only if, with it:

1. mean recall rises by 0.10 or more, **or** false positives per case fall by 0.5 or more; and
2. the other one of the two does not get worse by as much.

Otherwise it is **withdrawn** for that model. If the model already has a recall of 1.00 and no false positives without the skill, there is nothing left to gain and it
is withdrawn too. The cost is published, but it does not decide.

**The score that decides** is the one with the LLM judge for the findings the rules cannot place, because the rules punish a good finding worded in another way. Both are
published. The ground truth is not touched after the first run; if it turns out to be wrong, the correction goes in a second version and both are kept.

**What it will not show**: it is one change, in Python, invented, with tests that take milliseconds.
