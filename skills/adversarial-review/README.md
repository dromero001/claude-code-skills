# adversarial-review

**A review where every finding has to survive an attempt to disprove it.** Several reviewers look at a change in
parallel; then, for each finding, three independent refuter agents try to break it against the code — find the
guard, reproduce it, check the premise. Only findings that resist a majority vote are reported, each with a
confidence level, next to a table of what was refuted and why.

> 🇪🇸 Resumen en español al final.

```mermaid
flowchart TB
    C[Change<br/>diff + description + ADRs] --> R1[code-reviewer] & R2[risk-reviewer] & R3[functional-reviewer<br/>or hexagonal-check<br/>when relevant]
    R1 & R2 & R3 --> N[Claims F1…Fn<br/>merged, falsifiable, with a trigger]
    N --> G[refuter · guard<br/>what prevents the trigger?]
    N --> P[refuter · reproduce<br/>run or trace it]
    N --> Q[refuter · premise<br/>reachable? library? spec / ADR?]
    G & P & Q --> T{tally.py<br/>majority vote}
    T -->|refuted by a majority| X[Refuted table<br/>with the evidence]
    T -->|all stand, reproduced| H[Confirmed · HIGH]
    T -->|majority stands| M[Confirmed · MEDIUM]
    T -->|split / inconclusive| L[Unverified · LOW<br/>reported, not hidden]
```

## Why

A single reviewer, human or model, mixes real problems with plausible ones: the "possible `None`" that a constructor
already rules out, the "SQL injection" through an enum, the "race condition" under a lock, the "non-atomic update"
inside a transaction. Each false alarm costs the author time, and enough of them teach the author to skim the review.
Adding reviewers raises recall and makes this worse. This skill keeps the breadth and pays for precision with
verification: claims are checked against the code by agents that did not write them and are briefed to prove them
wrong.

## How it works

| Step | What happens |
|---|---|
| 1. Scope | The diff, the change description, the project's `CLAUDE.md`/README and ADRs, written down in two lines. |
| 2. Review in parallel | `code-reviewer`, `risk-reviewer` (and `functional-reviewer` with a spec, `hexagonal-check` for ports-and-adapters), launched together, in the foreground; each returns **claims**: file, line, one falsifiable sentence, the trigger, the evidence, severity. Taste goes to a separate list. |
| 3. Claims | Duplicates merged (same place, same mechanism), vague findings rewritten as falsifiable sentences, nothing pre-filtered. |
| 4. Refute | Three [`finding-refuter`](../../agents/finding-refuter.md) subagents per claim, one per angle — **guard**, **reproduce**, **premise** — each seeing only the claim, never the reviewer's reasoning or the other votes. No edits; `REFUTED` needs a `path:line`, a command output or a document passage. |
| 5. Tally | [`scripts/tally.py`](scripts/tally.py) applies the rules mechanically (below). |
| 6. Report | Confirmed (with confidence, votes, evidence and fix), unverified, the refuted table, at most three judgement calls, and a verdict. |

### The vote

| Votes | Result |
|---|---|
| `REFUTED` by a strict majority | **Refuted** — listed with the evidence that broke it |
| every vote `STANDS` and at least one refuter reproduced it | **Confirmed, HIGH** |
| a strict majority `STANDS` | **Confirmed, MEDIUM** |
| anything else (split, inconclusive, no votes) | **Unverified, LOW** — reported separately, never dropped |

A `REFUTED` vote without evidence counts as `INCONCLUSIVE`; `reproduced` without evidence counts as not reproduced.
The verdict is `CHANGES REQUIRED` when a confirmed claim is high or medium severity.

The script's real output for [`examples/votes-transfer-fee.json`](examples/votes-transfer-fee.json) — votes
written by hand from the claims of a real run on the transfer-fee case, with reproductions checked against the
fixture — is [`examples/report-transfer-fee.md`](examples/report-transfer-fee.md):

```console
$ python scripts/tally.py examples/votes-transfer-fee.json
# Adversarial review — transfer fee of 1.5%, rounded half up

Reviewers: code-reviewer, risk-reviewer, functional-reviewer · 7 raw findings → 4 claims → **2 confirmed**, 2 refuted, 0 unverified

## Confirmed

### F1 [medium] `bank/fees.py:6` — confidence HIGH
transfer_fee rounds half to even (Python's round), not half up: 300 cents pays a fee of 4 instead of 5
- Votes: 3 stand · 0 refuted · 0 inconclusive (reproduced)
...
## Refuted

| Claim | Raised by | Why it does not hold | Votes |
|---|---|---|---|
| F4 `bank/transfers.py:26`: the debit and the credits are separate statements, so a crash between them leaves the money half-moved | risk-reviewer | sqlite3's connection context manager wraps the three updates in one transaction (bank/transfers.py:25 with self._db: …) | 0 stand · 3 refuted · 0 inconclusive |
| F2 `bank/fees.py:6`: amount * 0.015 lands just below x.5 in binary floating point, so half-cent fees round down | risk-reviewer | the product is exactly x.5; the representation error is below half an ulp (python -c "print(300*0.015)" -> 4.5) | 0 stand · 2 refuted · 1 inconclusive |
...
Verdict: CHANGES REQUIRED
```

## Measured

Measured with [`skill-evals`](../skill-evals/README.md) on 3 small Python changes
([eval set](../skill-evals/evals/adversarial-review/evalset.json)): each has real bugs (a 1-based page with
`offset = page * size`, a token bucket that never advances its refill time, a fee rounded half-to-even instead of
half up) and the classic false alarms planted around them (ORDER BY through an enum, a race under a lock, a
"non-atomic" update inside a transaction, division by a validated rate, a correct ceiling that looks off by one).
**Plain** is the repository's `code-reviewer` brief as a single agent; **adversarial** is this skill with the
`code-reviewer`, `risk-reviewer` and `finding-refuter` subagents. Same prompt, 2 repeats, real headless runs on
2026-12-19 ([results](../skill-evals/results/adversarial-review/)).

| Run | Condition | Recall | Precision | F1 | FP / case | Cost / repeat | Time / repeat | Subagents |
|---|---|---|---|---|---|---|---|---|
| Sonnet, ground truth v1 (pre-registered) | plain | 1.00 | 0.62 ± 0.07 | 0.76 ± 0.05 | 0.8 | $0.12 | 40 s | 0 |
| | adversarial | 1.00 | 0.47 ± 0.04 | 0.64 ± 0.04 | 1.5 | $1.86 | 235 s | 46 |
| Sonnet, ground truth v2 (same outputs, re-scored) | plain | 1.00 | 0.86 | 0.92 | 0.3 | | | |
| | adversarial | 1.00 | 0.86 | 0.92 | 0.3 | | | |
| Haiku, ground truth v2, one-liners allowed | plain | 0.83 | 1.00 | 0.91 | 0.0 | $0.01 | 50 s | 0 |
| | adversarial | **1.00** | 0.43 | 0.60 | 2.7 | $0.29 | 563 s | 74 |

**The hypothesis was not confirmed on this set.** What the runs show:

- **The planted false alarms barely appeared.** Neither model's plain review raised the enum "injection", the race
  under the lock or the division by the validated rate. With nothing false to remove, refutation had little to do:
  across 12 adversarial runs the refuters refuted **two** claims — once correctly (a claim that `300 * 0.015` is
  not exactly 4.5 in binary floating point; it is), once **wrongly** (Haiku refuters voted away the real
  `Retry-After` rounding bug because the claim stated its trigger inaccurately).
- **Most "false positives" of the first scoring were real.** The adversarial reviewers reported unchecked `rowcount`
  on the credits (money debited and credited nowhere when an account row is missing) and a missing ORDER BY
  tie-breaker — real bugs the pre-registered ground truth lacked — and keywords such as `transaction` or `lock`
  mislabelled unrelated findings as planted traps. Ground truth v2 records each change and its reason
  ([`revisions`](../skill-evals/evals/adversarial-review/evalset.json)); with it, Sonnet's plain and adversarial
  reviews tie.
- **Breadth, not precision, is the measurable effect.** With Haiku, the adversarial run found the refill bug that
  plain review missed in both repeats (recall 0.83 → 1.00), and also many true-but-peripheral risks the ground truth
  does not count (a NaN rate passing validation, an empty API key sharing one bucket, the route never registered,
  no log line on 429). Its refuters correctly failed to refute them — so they lower precision instead.
- **Cost: about 15× (Sonnet) to 25× (Haiku) the tokens and 6–11× the time** of a single reviewer.
- **Protocol problems the runs exposed, now fixed in the skill:** in the first trials the orchestrator launched
  reviewers in the background and answered before they returned (the skill now requires foreground subagents and
  waiting); in one Sonnet run it still produced its answer before refuting. `tally.py` never ran in the measured
  runs: the evaluation's permission layer blocked it (after a `cd …&&`, or with a JSON heredoc), and the
  orchestrators applied the same rules by hand, saying so. In the Sonnet run refuters could not execute code at all,
  so every vote there is a static trace; in the Haiku run `python -c` one-liners were allowed and some claims were
  reproduced by running them.

Total spent on these runs: $3.95 (Sonnet) and $0.60 (Haiku), API-equivalent.

When is it worth it, then? Where a single reviewer does produce false alarms — weaker models, larger and less
familiar code, domains with many guards in other files — and where acting on a wrong finding is expensive. On small,
well-guarded fixtures, a strong single reviewer is already precise, and this skill mostly buys breadth at a high
price. A set that elicits more false alarms from plain review is the next step to test the precision claim fairly.

## Use it

As part of the plugin, ask for it by name: *"run an adversarial review of this branch against main"*. It uses the
plugin's `code-reviewer`, `risk-reviewer`, `functional-reviewer` and `finding-refuter` subagents (by hand: copy
[`agents/finding-refuter.md`](../../agents/finding-refuter.md) and the reviewers into `.claude/agents/`, and this
folder into `.claude/skills/`).

`scripts/tally.py` is Python 3.9+, standard library only, and is tested (`python -m unittest` in `scripts/`,
12 tests: every vote rule, evidence-less refutations, verdict spellings, ordering, the verdict, the Markdown report
and the stdin CLI).

## Limits

- **Cost and time.** Reviewers plus about three refuters per claim: several times the tokens of one reviewer. Use it
  where a wrong finding is expensive (a release, a risky migration, a review someone else must act on), not on every
  small commit.
- **Correlated refuters.** The refuters are the same model as the reviewers. Different angles and isolated briefs
  reduce, but do not remove, shared blind spots: a claim all of them misunderstand the same way can survive or die
  wrongly.
- **Refutation can remove true findings.** A refuter that finds a plausible guard which does not actually cover the
  trigger can vote a real bug away; requiring evidence and a majority makes it harder, not impossible. The refuted
  table exists so a person can check.
- **No edits means limited reproduction.** Refuters can run existing tests and read-only commands; they do not write
  new tests, so "reproduced" often means a concrete trace rather than a failing run.
- **Not yet shown to raise precision** (see *Measured*): on the small set it was measured on, the planted false
  alarms did not appear in plain review, and the measurable effect was breadth at 15–25× the tokens.

---

### 🇪🇸 En español

**adversarial-review** es una revisión de código en la que cada hallazgo tiene que sobrevivir a un intento de
refutarlo. Varios revisores (código, riesgos y, si aplica, funcional o arquitectura) revisan el cambio en paralelo;
cada hallazgo se convierte en una afirmación falsable y tres agentes refutadores independientes intentan tumbarla
contra el código desde tres ángulos: buscar la guarda que lo impide, reproducirlo y comprobar la premisa (¿se llega a
ese código?, ¿la librería se comporta así?, ¿lo permite la especificación o un ADR?). Un script sin dependencias
cuenta los votos con reglas fijas: refutado por mayoría, confirmado con confianza alta o media, o sin verificar (se
informa aparte, nunca se oculta). Una refutación sin pruebas no cuenta. El informe final muestra lo confirmado, lo
refutado y por qué, y un veredicto. Medido con skill-evals (3 cambios, 2 repeticiones, Sonnet y Haiku): en este
conjunto no mejora la precisión —la revisión simple apenas dio falsas alarmas y los refutadores solo tumbaron dos
afirmaciones, una de ellas verdadera—; lo que aporta es amplitud (con Haiku encuentra el fallo que la revisión simple
pasa por alto) a un coste de 15 a 25 veces más tokens. Los resultados, con sus fallos de protocolo ya corregidos, se
publican tal cual.
