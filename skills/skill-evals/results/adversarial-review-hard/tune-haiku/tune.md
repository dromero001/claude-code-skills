# Tune — `adversarial-review`

Proposer: `opus` · agent: `haiku` · repeats: 2 · proposal cost: $0.12

**Decision: REJECTED** (train F1 gain +0.095)

- regression: payment-retries false positives 0.5 -> 1.5 per run

## Rationale

Every false positive had a trigger that today's code can't produce. Some depended on a future change to a schema or invariant ("latent", "the current code cannot hit this"). Some needed input that breaks a documented format or a type's constructor. One was a cost that was never measured. The reviewers often admitted this in their own wording, yet the findings still became claims and survived refutation. The fix adds a reachability rule in step 3 that sends these findings to judgement calls, tells the premise refuter to check reachability, and adds a matching red flag.

## Numbers (all cases)

| Metric | `before` | `after` |
|---|---|---|
| Recall | 1.00 | 1.00 |
| Precision | 0.38 | 0.43 |
| F1 | 0.55 | 0.60 |
| False positives / case | 0.6 | 0.5 |
| …of them planted false alarms / case | 0.5 | 0.2 ± 0.1 (0.1–0.2) |
| Verdict accuracy | 0.38 | 0.44 ± 0.09 (0.38–0.50) |
| Cost (USD) per repeat | $0.67 ± $0.04 ($0.63–$0.70) | $0.46 ± $0.00 ($0.46–$0.46) |
| Agent time (s) per repeat | 1371.8 ± 29.7 (1350.9–1392.8) | 1079.5 ± 9.4 (1072.8–1086.1) |
| Tokens per repeat | 8,458,742 ± 763,767 (7,918,678–8,998,807) | 5,969,500 ± 65,992 (5,922,836–6,016,163) |
| Subagents per repeat | 188 ± 6 (183–192) | 116 ± 4 (114–119) |
| Failed runs | 0 | 0 |

## Diff

```diff
--- SKILL.md (current)
+++ SKILL.md (proposed)
@@ -47,13 +47,19 @@
 - Number the claims `F1…Fn` and rewrite any vague finding as a falsifiable sentence with a trigger ("`page_for`
   skips the first `size` orders when `page=1`", not "pagination looks wrong"). A finding that cannot be made
   falsifiable is a judgement call, not a claim.
+- A trigger must be reachable **in the code as it is now**, with input the project accepts: input that stays within
+  the documented formats, schema constraints, type invariants and constructors. A finding that only happens after a
+  hypothetical future change ("if the schema later allows…", "latent today"), only on input that breaks a documented
+  contract the code already enforces or rejects, or that is an unmeasured cost concern, is not a claim. List it as a
+  judgement call at most. If the reviewer's own wording admits the current code cannot hit it, believe that.
 - Do **not** pre-filter claims you believe are wrong; that is the refuters' job, and your belief is not evidence.
 
 ## 4. Refute
 
 For each claim, launch **three `finding-refuter` subagents in parallel**, one per angle — `guard` (what prevents
-the trigger), `reproduce` (run or trace it), `premise` (is the code reachable, does the library behave like that,
-does the spec or an ADR allow it). Launch all claims' refuters together, in the foreground, and wait for every
+the trigger: a check, a schema constraint, a type's constructor, a documented format), `reproduce` (run or trace
+it), `premise` (is the trigger reachable with input the project accepts, does the library behave like that, does
+the spec or an ADR allow it). Launch all claims' refuters together, in the foreground, and wait for every
 vote before tallying. Each refuter gets the claim, its trigger and its angle — not the reviewer's reasoning and not
 the other refuters' votes — and returns `REFUTED`, `STANDS` or `INCONCLUSIVE` with evidence. With more than 10
 claims, give low-severity claims a single `guard` refuter.
@@ -116,5 +122,7 @@
 - You are about to skip the refutation for "small" or "clear" findings.
 - A refuter's `REFUTED` is a general argument ("this is a common pattern", "the framework handles it") with no file
   and line.
+- A confirmed claim's own text says "latent", "future change", "cannot hit today", "not measured" or "out of the
+  documented format": it has no reachable trigger and should not have been a claim.
 - You merged two different mechanisms into one claim to make the list shorter.
 - A finding disappeared between the reviewers' output and the report without appearing in the refuted table.
```

## Addendum — re-scored after a matching fix

After this run, ground truth v2 was corrected once more: the trap `race-check-then-act` matched the substring "race"
inside "trace" (one "after" finding about releases without a reservation ledger). Both `before/` and `after/` were
re-scored with the corrected set and the same decision rule was applied again:

| Split | Metric | before | after |
|---|---|---|---|
| train (5 cases) | F1 · precision · planted false alarms / case | 0.57 · 0.40 · 0.5 | 0.73 · 0.58 · 0.1 |
| holdout (3 cases) | F1 · precision · planted false alarms / case | 0.50 · 0.33 · 0.5 | 0.50 · 0.33 · 0.17 |
| all | true-but-peripheral remarks / case (neutral) | 5.1 | 2.6 |

**Decision unchanged: REJECTED** (train F1 gain +0.162; regression: payment-retries false positives 0.5 → 1.5 per
run — true but unasked-for remarks, a 75 s worst-case backoff and unvalidated amounts, that the ground truth does not
list). The edit was not applied.
