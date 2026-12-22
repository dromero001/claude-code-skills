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

### A harder set, built to provoke false alarms

The [second set](../skill-evals/evals/adversarial-review-hard/evalset.json) has 8 small Python changes where the
code *looks* wrong but is right because of something elsewhere: an allowlist in another module guarding an
f-string `ORDER BY`, a `CHECK (stock >= 0)` and a `CHECK (kind in …)` / `NOT NULL DEFAULT ''` in the schema, a
`NonEmpty` type behind an average, aware UTC datetimes from a clock and a parser in other files, a header line the
format document guarantees, a single asyncio event loop stated in the README, an idempotency key and a validated
retry policy. Three changes also carry one real bug each (SQL parameters bound in the wrong order, money truncated
through `int(float(x) * 100)`, an inverted TTL check), and every change's existing tests pass. Same two conditions,
2 repeats, Haiku and Sonnet ([results](../skill-evals/results/adversarial-review-hard/)).

| Model · ground truth | Condition | Recall | Precision | F1 | Planted false alarms / case | Other remarks / case ¹ | Verdict | Cost / repeat | Time / repeat |
|---|---|---|---|---|---|---|---|---|---|
| Haiku · v2 | plain | 1.00 | 0.88 ± 0.18 | 0.93 ± 0.10 | 0.06 | 0.7 | 0.81 | $0.03 | 139 s |
| | adversarial | 1.00 | **0.38** | **0.55** | **0.50** | **5.1** | **0.38** | $0.67 | 1372 s |
| Sonnet · v2 | plain | 1.00 | 0.88 ± 0.18 | 0.93 ± 0.10 | 0.06 | 0.4 | 1.00 | $0.27 | 77 s |
| | adversarial | 1.00 | 0.80 ± 0.28 | 0.88 ± 0.18 | 0.06 | 1.9 | 0.62 | $3.88 | 558 s |
| Haiku · v1 (pre-registered) | plain · adversarial | 1.00 · 1.00 | 0.55 · 0.07 | 0.71 · 0.14 | 0.2 · 1.9 | | | | |
| Sonnet · v1 (pre-registered) | plain · adversarial | 1.00 · 1.00 | 0.88 · 0.23 | 0.93 · 0.37 | 0.1 · 0.8 | | | | |

¹ True or debatable remarks outside the ground truth (an absurd offset overflowing SQLite's 64-bit integers, SQLite's
ASCII-only `upper()`, `splitlines()` splitting on U+2028, a caller-level retry using a new idempotency key, no
timeouts, unvalidated inputs of internal functions…), neutral in v2: neither rewarded nor penalised.

**The hypothesis is contradicted on this set, not just unconfirmed.** What the runs show:

- **Plain review did not take the bait.** With each model, the single reviewer raised a planted false alarm once in
  16 runs (Haiku: "the header line is skipped unchecked"; Sonnet: "the cache dict is never evicted" — the README
  says the catalogue is a fixed 2 000 SKUs). Both models followed the guards into other files and documents. And it
  found all three real bugs in every run.
- **Adversarial review with Haiku added false alarms instead of removing them.** Its reviewers raised 4–9 claims per
  change, and its refuters almost never refuted: the orchestrators' notes read "8 confirmed, 0 refuted", "23 STANDS,
  1 REFUTED". Eight planted false alarms came out *confirmed* — a `KeyError` "if the schema later admits a new kind",
  legacy rows "if they were written in local time" (the code documents them as UTC), the unchecked header line, the
  cache that the claim itself called "bounded in practice by the catalogue", an empty `Student` built by bypassing
  the constructor. The refuters' premise angle exists for exactly these; with Haiku it did not work.
- **With Sonnet, refutation worked but had little to remove:** it refuted the unbounded-cache claim the plain
  reviewer made, the dependency on SQLite's error text, a non-re-runnable schema script — and one planted false alarm
  still came through, as unverified. Precision ends close to plain review; the difference is within the spread.
- **Breadth, again — and a verdict problem.** The adversarial runs reported 4–7× more true-but-peripheral remarks.
  Some are worth knowing (an offset of 2⁶³ turns a 400 into a 500; a stored non-ASCII coupon code can never be found).
  But because they come out *confirmed* with medium or high severity, the skill's rule turned healthy changes into
  `CHANGES REQUIRED`: verdict accuracy 0.38 (Haiku) and 0.62 (Sonnet) against 0.81 and 1.00 for plain review.
- **Cost: 22× (Haiku) and 14× (Sonnet) the dollars, 7–10× the time.**
- **Protocol, as measured:** `tally.py` was again blocked by the evaluation's permission layer (a JSON heredoc) in
  every run that tried it, and the orchestrators tallied by hand; most refuters could not run code beyond
  `python -c`, so few claims were reproduced; and Sonnet orchestrators sometimes kept low-severity claims away from
  the refuters "to limit cost", which the skill forbids below 10 claims.

**One tuning round, rejected.** Holdout split set before tuning (session-expiry, price-cache, payment-retries).
`tune.py` gave Opus the Haiku run's train errors; it proposed a reachability rule — a claim's trigger must be
reachable in today's code with input the project accepts; a finding that needs a future change, input a documented
contract excludes, or an unmeasured cost is a judgement call — plus the same check for the premise refuter and a
red flag ([diff](../skill-evals/results/adversarial-review-hard/tune-haiku/skill.diff),
[tune.md](../skill-evals/results/adversarial-review-hard/tune-haiku/tune.md)). With Haiku it halved the peripheral
remarks (5.1 → 2.6 per case), cut planted false alarms on train from 0.5 to 0.1 per case, raised train F1 from 0.57
to 0.73 and cost 31% less; but holdout F1 stayed at 0.50 and one held-out healthy change gained a false positive
(0.5 → 1.5 per run: a 75 s worst-case backoff, unvalidated amounts). Under the tuner's rules that is a regression,
so the edit was **not** applied. It is the most promising lead for a next round, measured on a larger holdout.

Ground truth: v1 was written before any run and its numbers are in the table. Reading the outputs showed that broad
trap keywords had placed true remarks on planted traps ("offset has no upper bound" on the limit trap, "a non-ASCII
lowercase letter" on the case trap…), so v2 narrows each trap to the false claim itself and adds neutral patterns
for the peripheral remarks; it was applied to every model and condition, every change is listed in the set's
`revisions`, and every remaining planted-false-alarm match was read by hand. Expected findings did not change. 45
runs that stopped on the account's usage limit were re-run with `run_evals.py --retry-failed` and are not counted
as misses. Spent: $1.39 (Haiku), $8.30 (Sonnet), $1.04 (the tune), plus about $1 lost in runs cut by the usage limit.

**So when is it worth it?** Not to remove false alarms of a capable single reviewer: on these sets there were almost
none to remove, and a weaker model's refuters confirm what they are shown. What it does buy is breadth — a longer list
of real edge cases, each with a reproduction or a trace — at 14–22× the cost, and its verdict should not be read as
"the change is wrong" when the confirmed claims are peripheral.

### 2.6: what two real reviews suggested, measured on the same set

The skill was then run on two real changes (a metrics PR of a Java/Spring service and a hexagonal refactor of a
Kotlin service; read-only): 19 raw findings, 14 claims, 42 refuters, everything that survived was low severity, and
one refuter per claim would have given the same statuses. The notes from those runs became version 2.6:

- **Tests first:** the project's tests run once before the reviewers start, and every brief carries the result (both
  false alarms on the real changes came from reviewers who wrote before the tests had answered).
- **Refuters by severity:** high three, medium two, low one (the `premise` angle, which also checks reachability).
- **Claims:** compound claims are split; a claim whose trigger no current path reaches is labelled `latent`, reported
  apart and never blocks. Unlike the rejected tune above, latent claims are kept and still refuted, not dropped.
- **Refuter:** stays in its angle, reads the library version the project pins, votes `ACCEPTED` (with the passage)
  when a document allows a true behaviour, and fills `narrowed` when the claim holds only in a narrower case.
- **`tally.py`:** new statuses *true but accepted* and *latent* (neither blocks), `narrowed` caps the confidence at
  MEDIUM, only the `reproduce` angle can mark a claim reproduced, and stdin is read as UTF-8 (it was decoded with the
  Windows console code page, which garbled every em dash in the evidence). 22 tests.

Haiku, hard set, ground truth v2, 2 repeats ([results](../skill-evals/results/adversarial-review-hard/haiku-skill-2.6/)):

| Condition | Recall | Precision | F1 | Planted false alarms / case | Verdict | Cost / repeat | Subagents / repeat |
|---|---|---|---|---|---|---|---|
| plain review | 1.00 | 0.88 ± 0.18 | 0.93 ± 0.10 | 0.06 | 0.81 | $0.03 | 0 |
| adversarial 2.5 | 1.00 | 0.38 | 0.55 | 0.50 | 0.38 | $0.67 | 188 |
| adversarial **2.6** | 1.00 | 0.50 ± 0.35 | 0.63 ± 0.32 | 0.4 | **0.69** | **$0.52** | **114** |

Better on every line than 2.5 — the verdict most clearly (0.38 → 0.69), with 39% fewer subagents and 22% less cost —
but the precision gain is inside a wide spread over two repeats, and 2.6 is **still below plain review** on every
quality metric at 17× its cost. Haiku's refuters still confirmed the unchecked header line, and the held-out
`payment-retries` change still drew 1.5 false positives per run. The conclusion above stands; 2.6 makes the method
cheaper and its verdict less misleading, not more precise than a single reviewer.

**A later candidate, rejected (22/12/2026).** Refuters were told not to refute a claim labelled `latent` just because
nothing reaches it today. On the same set, Haiku, 2 repeats: precision 0.27 (0.23–0.30) against 0.50 (0.25–0.75), verdict
accuracy 0.56 against 0.69, 122 subagents against 105. The ranges overlap, but nothing improved, so it was not kept
([results](../skill-evals/results/adversarial-review-hard/haiku-latent-candidate/)).

## Use it

As part of the plugin, ask for it by name: *"run an adversarial review of this branch against main"*. It uses the
plugin's `code-reviewer`, `risk-reviewer`, `functional-reviewer` and `finding-refuter` subagents (by hand: copy
[`agents/finding-refuter.md`](../../agents/finding-refuter.md) and the reviewers into `.claude/agents/`, and this
folder into `.claude/skills/`).

`scripts/tally.py` is Python 3.9+, standard library only, and is tested (`python -m unittest` in `scripts/`,
22 tests: every vote rule, evidence-less refutations and acceptances, accepted, latent and narrowed claims, which
angle may reproduce, verdict spellings, ordering, the verdict, the Markdown report and the stdin CLI in UTF-8).

## Limits

- **Cost and time.** Reviewers plus one to three refuters per claim: many times the tokens of one reviewer. Use it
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
- **Not shown to raise precision** (see *Measured*): on two sets, including one built to provoke false alarms,
  plain review raised almost none, Sonnet's refuters had little to remove, and Haiku's refuters confirmed planted
  false alarms instead of removing them. The measurable effect is breadth, at 14–25× the cost, and confirmed
  peripheral claims can turn a healthy change into `CHANGES REQUIRED`.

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
publican tal cual. Un segundo conjunto, de 8 cambios hechos para que el código *parezca* erróneo pero esté protegido en
otro sitio (una lista blanca en otro módulo, una restricción CHECK, un tipo que no puede estar vacío, un formato
documentado, un único bucle de eventos), con 3 fallos reales, lo confirma con más fuerza: la revisión simple picó una
sola vez en 16 ejecuciones con cada modelo; con Sonnet la refutación funcionó pero casi no tenía nada que quitar, y
con Haiku los refutadores *confirmaron* ocho falsas alarmas sembradas. Además, los hallazgos periféricos confirmados
convierten cambios sanos en «CHANGES REQUIRED». Coste: 14 a 22 veces más. Una ronda de ajuste (exigir que el
disparador sea alcanzable hoy) mejoró el entrenamiento, pero se rechazó por una regresión en un caso reservado.

La versión 2.6 aplica lo aprendido al usarla en dos cambios reales: ejecutar las pruebas antes de revisar, refutadores
según la severidad (3, 2 o 1), separar las afirmaciones compuestas, marcar como «latente» lo que hoy no puede pasar,
el voto «cierto pero aceptado» cuando un documento lo permite y el arreglo de `tally.py` con la codificación de
Windows. Medida con Haiku en el conjunto difícil: mejora en todo respecto a la 2.5 —sobre todo el veredicto, de 0,38 a
0,69— con un 39 % menos de subagentes y un 22 % menos de coste, pero la precisión (0,38 → 0,50) se mueve dentro de
una dispersión amplia y sigue por debajo de la revisión simple (0,88), que cuesta 17 veces menos.
