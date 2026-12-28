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

## What happened with the second version (28/12/2026)

**The ground truth was wrong again, and again the model was the one who noticed.** The description now said that after 28 February a renewal stays on the 28th, and no test checks it: going back to the
starting day leaves every test green, in both versions. So there is a second correction ([`evalset-large-v2-corrected.json`](evalset-large-v2-corrected.json)), scored on the same answers. The decision is the same with
either ground truth:

| Second version, 5 repeats | Recall | False positives / case | Verdict | The rule says |
|---|---|---|---|---|
| Sonnet, as planned, without → with | 0.88 → 0.76 | 0.5 → 0.3 | 0.60 → 1.00 | withdraw |
| Sonnet, corrected | 0.83 → 0.54 | 0.0 → 0.3 | 0.90 → 0.50 | withdraw |
| Haiku, as planned | 0.84 → 0.84 | 1.5 → 1.0 | 0.50 → 0.50 | stays, just (a fall of exactly 0.5) |
| Haiku, corrected | 0.89 → 0.86 | 0.6 → 0.1 | 1.00 → 1.00 | stays, just (a fall of 0.5) |

### What the two rounds say together

Gaps found, adding both rounds with the corrected ground truths. "In reach" are the four a classic mutation shows (a boundary, a function only mocked, a path never run, a call nobody checks). "Out of reach" are the three it cannot
show (nobody bills a year, nobody checks what a renewal does when the bank does not answer, nobody renews twice):

| | Without the skill | With the skill |
|---|---|---|
| Sonnet, in reach of the mutation | 40 of 40 | 39 of 40 |
| Sonnet, **out of reach** | **17 of 35** | **0 of 35** |
| Haiku, in reach | 40 of 40 | 40 of 40 |
| Haiku, out of reach | 21 of 35 | 15 of 35 |

The skill did not find anything the models did not find alone, and with it Sonnet stopped seeing what the tool does not see. The likely reason is that "188 of 189 mutants killed" reads like a proof; we have not tested that
explanation.

### What not to conclude

- It is one invented change, in Python, and two rounds of the same one: the 35 are not 35 independent cases.
- The three gaps out of reach were written into the ground truth *after* reading the answers. They were checked by breaking the code by hand, but whoever raises more remarks has more chances of being right that way.
- The version called adequate was not adequate, twice. So there is no good measure of false alarms here.
- It says nothing about mutation testing in general, only about this skill as it is written.
