---
name: adversarial-review
description: High-precision code review of a change - several reviewers run in parallel, then independent refuter agents try to disprove every finding against the code (find the guard, reproduce it, check the premise), and only findings that survive a majority vote are reported, each with a confidence level, next to what was refuted and why. Use before merging a risky change, when false positives would waste the author's time, or when the user asks for an adversarial, verified or high-confidence review.
---

# Adversarial review

A single reviewer, human or model, mixes real problems with plausible ones: the "possible null" that a constructor
already rules out, the "SQL injection" through an enum, the "race" under a lock. Each false alarm costs the author
time and teaches them to skim the review. This skill keeps the reviewers' breadth and removes their false alarms by
making every finding survive an attempt to disprove it **against the code**, by agents that did not write it.

Cost: reviewers + one to three refuters per claim — measured at 14–25× the tokens of a single reviewer on small
changes (README, *Measured*). Every subagent carries a fixed context of tens of thousands of tokens, so the price
follows the **number of agents**, not the size of the claims. Use it where a wrong finding is expensive; for a quick
look, a single reviewer is enough.

## 1. Scope the change

Settle what is under review before launching anything: the diff (`git diff <base>...HEAD`, or the patch or file list
you were given), the change's description or specification, and the project's `CLAUDE.md`/`README` and decision
records (ADRs). Write the scope in two lines; every brief below starts with it.

Then run the project's existing tests once (read-only, the command the project documents) and add the result — passed,
failed with which tests, or could not run and why — to the scope. On real changes, the false alarms came from
reviewers who wrote before the tests had answered.

## 2. Review in parallel

Launch the reviewers **in one message** (parallel subagents) and **wait for all of them** — run them in the
foreground (`run_in_background: false` where the tool offers it), because the next step needs their findings.
Each answers one question:

| Reviewer | Question | When |
|---|---|---|
| `code-reviewer` | Is the code correct and maintainable? | always |
| `risk-reviewer` | What can go wrong in production? | always |
| `functional-reviewer` | Does it do what was asked, nothing more? | when there is a spec or task |
| `hexagonal-check` (skill) | Do dependencies respect the architecture? | ports-and-adapters projects |

Use the names your session lists (as a plugin they are `david-skills:code-reviewer`, …). If one is not available,
start a general-purpose subagent with the reviewer's question as its brief. Add to every brief:

> Scope: <the two lines>. Do not edit files. Report each finding as a **claim**: `file`, `line`, one falsifiable
> sentence (it must be possible to show it false), the **trigger** (the input, sequence or configuration that makes
> it happen), the evidence you saw (quoted code), and severity high/medium/low. Put matters of taste (naming,
> structure preferences) in a separate list of judgement calls.

## 3. Turn findings into claims

- Merge duplicates: same location and same mechanism is one claim; keep the list of reviewers that raised it.
- Number the claims `F1…Fn` and rewrite any vague finding as a falsifiable sentence with a trigger ("`page_for`
  skips the first `size` orders when `page=1`", not "pagination looks wrong"). A finding that cannot be made
  falsifiable is a judgement call, not a claim.
- Split compound claims: "X happens, and no test covers X" is two claims, because the second half can stand while
  the first is refuted.
- Check the trigger starts somewhere that exists **today**: an entry point, a caller or input the project accepts
  now. If it needs a caller, a value or a data size that no current path produces, keep the claim but label it
  `latent` — it is reported apart and never blocks.
- Do **not** pre-filter claims you believe are wrong; that is the refuters' job, and your belief is not evidence.

## 4. Refute

Launch `finding-refuter` subagents by the claim's severity — each on one angle: `guard` (code that prevents the
trigger), `reproduce` (run or trace it), `premise` (is the trigger reachable today, does the pinned library version
behave like that, does the spec, an ADR or the change's documents allow it):

| Severity | Refuters |
|---|---|
| high | three: `guard`, `reproduce`, `premise` |
| medium | two: `reproduce`, `premise` |
| low | one: `premise` |

On real changes, one refuter per low claim gave the same statuses as three at a third of the cost. Launch all
claims' refuters together, in the foreground, and wait for every vote before tallying. Each refuter gets the scope
(with the test result), the claim, its trigger, its `latent` label if it has one, and its angle — not the
reviewer's reasoning and not the other refuters' votes — and returns `REFUTED`, `STANDS`, `ACCEPTED` (true, but a document allows it) or `INCONCLUSIVE`
with evidence, plus `narrowed` when the claim holds only in a narrower case than written.

Never vote yourself, never re-run refuters on a claim to get a different result, and never drop a claim because
its refuters were inconclusive.

## 5. Tally

The rules, applied by `scripts/tally.py` — write the votes to a JSON file and run
`python <this skill>/scripts/tally.py <votes.json>` as a single command, without a `cd` in front, so a permission rule
for the script matches (stdin with `-` also works; the input format is in the script's header):

- A `REFUTED` or `ACCEPTED` vote without evidence (a quoted guard with `path:line`, a command output, a document
  passage) counts as `INCONCLUSIVE`.
- **Refuted** when a strict majority of the votes refute it.
- **True but accepted** when a vote shows a document that allows it and a strict majority stands or accepts it.
- **Confirmed, HIGH** when every vote stands and the `reproduce` refuter reproduced it; any `narrowed` vote caps
  the confidence at MEDIUM and the report says how the claim really holds.
- **Confirmed, MEDIUM** when a strict majority stands.
- **Latent** when a claim labelled `latent` in step 3 is confirmed: real mechanism, no trigger today.
- **Unverified, LOW** otherwise (split or inconclusive): reported in its own section, never silently dropped.

If the script cannot be run, apply the same rules by hand and say so in the report.

## 6. Report

```markdown
# Adversarial review — <change>

Reviewers: <names> · <n> raw findings → <n> claims → **<n> confirmed**, <n> refuted, <n> unverified

## Confirmed
### F1 [high] `shop/orders.py:63` — confidence HIGH
<claim>
- Trigger: <input>  · Votes: 3 stand · 0 refuted (reproduced)  · Evidence: <command → output>  · Fix: <smallest fix>

## Unverified (split or inconclusive — check by hand)
## True but accepted (the specification, an ADR or the change's documents allow it)
## Latent (the mechanism is real, but no trigger reaches it today)
## Refuted
| Claim | Raised by | Why it does not hold | Votes |
## Judgement calls (not refutable, not blocking; three at most)

Verdict: APPROVED · or · CHANGES REQUIRED
```

`CHANGES REQUIRED` only when a **confirmed** claim has severity high or medium; accepted, latent and unverified
claims are reported and never block. The refuted table is part of the value: it tells the author which
plausible-looking problems were checked and why they do not apply. Write the report in the language of the request.

## Rules

- Nobody edits files: reviewers and refuters read, search and run read-only commands and existing tests.
- Every claim gets the same process, including the ones you find obviously right — "obvious" is where false
  positives hide.
- Evidence beats eloquence: a long argument without a location or an output does not refute and does not confirm.
- Report what was not checked (a reviewer or refuter that failed, a claim with no votes) instead of hiding it.

## Red flags — the review is about to be less adversarial than it claims

- You are about to write the report while reviewers or refuters are still running.
- You are reviewing or refuting yourself instead of launching subagents. The value comes from independent agents
  that did not write the finding; an orchestrator that does the work alone is a single reviewer with extra steps.
- You are about to skip the refutation for "small" or "clear" findings.
- A refuter's `REFUTED` is a general argument ("this is a common pattern", "the framework handles it") with no file
  and line.
- You merged two different mechanisms into one claim to make the list shorter.
- A confirmed claim's own text says "a future caller", "if someone passes" or "latent": it needed the `latent`
  label in step 3.
- A finding disappeared between the reviewers' output and the report without appearing in the refuted table.
