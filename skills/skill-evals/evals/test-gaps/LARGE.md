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

---

## What happened with the first version (28/12/2026)

By the numbers, the skill won with Sonnet: false positives per case went from 1.6 to 0.1 and the verdict was right in 10 of 10 runs instead of 5. **It was not true: the ground truth
was wrong.** Reading the false positives one by one:

- Sonnet without the skill kept saying that no test invoices or renews a *yearly* subscription. It is right: charging a year at the price of a month, or renewing it every month, leaves
  all the tests green, in the version we called adequate too. All 187 mutants had been checked, but none of the classic mutations makes that mistake.
- It also found a real bug in the code: `renew()` moved the renewal day before charging, so a gateway that does not answer did change the subscription, against the description.

As the plan says, that version is not touched. It stays with its results, and next to them the same answers scored against the corrected ground truth
([`evalset-large-corrected.json`](evalset-large-corrected.json)), without running anything again.

## The second version, written before running it

[`evalset-large-v2.json`](evalset-large-v2.json): the bug fixed, the description clearer about what is not in the change, and every debatable point raised in the first round either tested or
neutral. One version has **five** gaps: the four of before and the yearly subscriptions, which are out of reach of the mutation check. The other has tests for the five.

Same runs (Sonnet and Haiku, 5 repeats) and **same rule**. This is the version that decides.

What we expect, because we have already seen the first round: with the skill, Sonnet raises fewer false alarms and is more likely to miss the yearly gap, because "all mutants killed" looks like
a proof. As we know it beforehand, it is a check of something seen and not an independent discovery.
