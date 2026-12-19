# skill-evals

**Does a skill make the agent better, or does it just look better on the example it was written for?** This skill
answers with numbers: a fixed eval set with a ground truth written before any run, the same agent with and without
the skill, repeated runs, recall, precision, cost and time — and a tuner that keeps an edit to a SKILL.md only when
the numbers say it wins without regressions.

> 🇪🇸 Resumen en español al final.

```mermaid
flowchart LR
    ES[Eval set<br/>fixtures + ground truth<br/>expected · non-issues · neutral] --> RUN
    subgraph RUN[run_evals.py — each case × condition × repeat]
        WS[fresh temp copy<br/>of the fixture] --> CLI["claude -p (headless)<br/>no user settings, hooks, MCP, skills<br/>skill injected for this call only"]
        CLI --> OUT[structured findings<br/>+ cost, tokens, time]
    end
    OUT --> M{match}
    M -->|file + keyword hints| RULE[rule]
    M -->|could not place, --judge| JUDGE[LLM judge<br/>written rubric, reason kept]
    RULE & JUDGE --> SC[recall · precision · F1<br/>FP per case · verdict<br/>mean ± sd over repeats]
    SC --> REP[report.md + chart.svg<br/>results.json]
    REP --> TUNE[tune.py: proposal from train errors<br/>→ guards → re-run → keep only if it wins]
```

## What is in it

| Piece | What it does |
|---|---|
| [`SKILL.md`](SKILL.md) | The method: write the ground truth first, run with repeats, read misses and false positives, tune only on data, report honestly — and the red flags. |
| [`scripts/run_evals.py`](scripts/run_evals.py) | Runs every case × condition × repeat through `claude -p --output-format json --json-schema …`, scores it, writes `results.json`, `report.md` and `chart.svg`. `--dry-run` prints the commands; `--rescore` scores recorded outputs again without new runs. |
| [`scripts/tune.py`](scripts/tune.py) | Asks an agent for one SKILL.md edit from the train errors, rejects it mechanically if it overfits, measures it on a temporary copy, accepts it only under the rules below. |
| [`evals/hexagonal-check/`](evals/hexagonal-check/evalset.json) | Seed set: 10 small projects (Kotlin, Java, TypeScript, Python) — violations of each kind, two healthy hexagons with tempting non-issues, a trade-off recorded in an ADR, Spanish layer names. |
| [`evals/adversarial-review/`](evals/adversarial-review/evalset.json) | 3 Python changes with runnable tests: real bugs plus the classic false alarms (injection through an enum, race under a lock, non-atomic write inside a transaction…). |
| [`results/`](results/) | The real runs quoted below, with every raw output and match decision. |

Python 3.10+, **standard library only**. The only external program is the Claude Code CLI.

## How a run is isolated

Each run gets a fresh temporary copy of the fixture and a `claude -p` process started with
`--setting-sources project --strict-mcp-config --disable-slash-commands --no-session-persistence`: no user settings
(so no hooks, plugins or permission rules of the machine), no MCP servers, no installed skills, nothing saved. The
skill under test is **injected for that one call** — its SKILL.md appended with `--append-system-prompt-file`, its
folder added read-only with `--add-dir`, its own scripts pre-approved with `--allowedTools "Bash(python <skill>/scripts/*)"`.
Nothing is installed. With `--permission-mode default --permission-prompts none`, anything that would need approval
(any command that changes files) is denied and recorded; a set can pre-approve more (the adversarial-review set
allows `python -m unittest` and, from its Haiku run on, `python -c` one-liners — which could in principle write
files, a trade-off made so refuters can reproduce claims inside the temporary workspace). Subagents for a condition come from `agents/*.md` through
`--agents`. Paths of the machine are scrubbed from the recorded outputs.

## The eval set

```json
{
  "skill": "skills/hexagonal-check",
  "prompt": "This project claims to follow hexagonal architecture… Give your verdict as exactly one of: …",
  "out_of_scope": [{"description": "missing tests (the fixtures are excerpts)", "keywords": [["no test", "untested"]]}],
  "cases": [{
    "id": "java-adr-tradeoff", "split": "train",
    "fixture": {"dir": "fixtures/java-adr-tradeoff"},
    "expected": [{"id": "http-client-in-use-case", "files": ["application/RefundPayment.java"],
                  "keywords": [["resttemplate", "http client", "fraud"]],
                  "description": "RefundPayment calls the fraud service through RestTemplate; the ADR forbids HTTP clients in application"}],
    "non_issues": [{"id": "adr-allows-service-transactional", "files": ["application/RefundPayment.java"],
                    "keywords": [["@transactional", "@service"]],
                    "description": "@Service and @Transactional on the use case are allowed by ADR 0004"}],
    "expected_verdict": ["NOT YET"]
  }]
}
```

Each reported finding ends in exactly one outcome, and the results record who decided it (`rule`, `judge` or
`default`):

| Outcome | When | Counts as |
|---|---|---|
| `tp` | matches an expected finding not matched before | recall and precision |
| `duplicate` | matches an expected finding already matched | neutral |
| `fp-trap` | matches a known non-issue | false positive (named) |
| `fp-unexpected` | matches nothing | false positive |
| `out-of-scope` | matches a set-level `out_of_scope` or a case's `neutral` pattern | neutral |

Matching is deterministic first: the reported file must be the expected file or a whole-segment suffix of it, and the
text must contain one alternative of every keyword group. With `--judge <model>`, findings the rules could not place
go to an LLM judge with a [written rubric](scripts/judge.py) (same problem at the same place; when unsure, no match);
each judge decision is stored with its reason. Metrics are micro-averaged over the cases of a run; across repeats the
report shows mean ± sample standard deviation (min–max).

## Real results

All numbers below come from real headless runs on this machine on 2026-12-19 (Claude Code 2.1.328), stored in
[`results/`](results/). Cost is the API-equivalent `total_cost_usd` that the CLI reports (subagents included); the
runs were paid by a subscription.

### hexagonal-check — 10 cases × 2 conditions × 2 repeats per model

![Recall, precision and F1 per condition (sonnet)](results/hexagonal-check/sonnet/chart.svg)

| Model · matching | Condition | Recall | Precision | F1 | FP / case | Verdict | Cost / repeat | Time / repeat |
|---|---|---|---|---|---|---|---|---|
| Sonnet · rules | baseline | 0.82 | 0.78 ± 0.05 | 0.80 ± 0.03 | 0.2 | 0.90 | $0.44 | 116 s |
| Sonnet · rules | with skill | **1.00** | 0.71 ± 0.03 | 0.83 ± 0.02 | 0.5 | **1.00** | $0.58 | 118 s |
| Sonnet · rules + judge | baseline | 0.82 | 0.86 ± 0.06 | 0.84 ± 0.03 | 0.2 | 0.90 | | |
| Sonnet · rules + judge | with skill | 1.00 | 0.74 ± 0.07 | 0.85 ± 0.05 | 0.4 | 1.00 | | |
| Haiku · rules | baseline | 1.00 | 0.78 ± 0.19 | 0.87 ± 0.12 | 0.3 | 0.95 | $0.03 | 148 s |
| Haiku · rules | with skill | 1.00 | 0.76 ± 0.04 | 0.86 ± 0.02 | 0.3 | 0.95 | $0.04 | 159 s |

What the numbers say — and do not say:

- With Sonnet, the skill's gain is **recall on the holdout case with a static clock and random ids**: the baseline
  missed both findings in both repeats (holdout recall 0.33), the skill found them every time. Verdicts went from
  0.90 to 1.00.
- The skill **cost precision**: more findings, some of them over-applied rules (a controller passing
  `LocalDate.now()` *into* a use case flagged as a static clock; bootstrap wiring flagged as a consequence of a
  violation already listed). Net F1 is about even.
- With Haiku the means do not move, but the run-to-run spread does: baseline precision ranged 0.65–0.92 over two
  repeats, with the skill 0.73–0.79.
- The judge placed 11 findings the rules could not (3 as duplicates of an expected finding, 8 as real false
  positives) for $0.08 — and once decided the same kind of finding differently in two repeats, which is why its
  decisions are recorded, not trusted blindly.
- Total for these runs: $2.04 (Sonnet, 7.8 min of agent time), $0.15 (Haiku, 10.2 min), $0.08 (judge).

### Tuning hexagonal-check — one real round

`tune.py` gave Opus the 6 train false positives of the Sonnet run (holdout cases hidden). Its first proposal was
**rejected before any run by the overfitting guard** — it used the word "Wiring", which is also the name of a fixture
file. That was a false positive of the guard itself, so the guard was narrowed to identifier-shaped names
(`TransferMoney`, `crear_reserva`, `book-room`) and the same proposal was measured with `--candidate`
([diff](results/hexagonal-check/tune-sonnet/skill.diff), [tune.md](results/hexagonal-check/tune-sonnet/tune.md)):

| Sonnet, with skill, 2 repeats | Recall | Precision | F1 | FP / case | Train F1 | Holdout F1 |
|---|---|---|---|---|---|---|
| current SKILL.md | 1.00 | 0.71 ± 0.03 | 0.83 ± 0.02 | 0.5 | 0.84 | 0.80 |
| proposed SKILL.md | 1.00 | **1.00** | **1.00** | **0.0** | 1.00 | **1.00** |

**Decision: ACCEPTED** (train F1 +0.158, above the spread; no regression; holdout improved too — the edit was never
shown those cases). The edit is general: bootstrap wiring is never a finding, the static-clock rule applies to the
domain and application only, frameworks inside an adapter are not leaks, and one entry per root cause. It was
**not applied**: `--apply` was not used, and the owner decides. Cost of the re-measurement: $1.14 for 20 runs.
Caveat: a perfect score means this seed set no longer separates good from better — the next step is harder cases.

### adversarial-review — plain review vs adversarial review

3 Python changes × 2 conditions × 2 repeats, Sonnet and Haiku; full analysis in
[`../adversarial-review/README.md`](../adversarial-review/README.md#measured).

| Run | Condition | Recall | Precision | F1 | Cost / repeat | Time / repeat |
|---|---|---|---|---|---|---|
| Sonnet, ground truth v1 (pre-registered) | plain · adversarial | 1.00 · 1.00 | 0.62 · 0.47 | 0.76 · 0.64 | $0.12 · $1.86 | 40 s · 235 s |
| Sonnet, ground truth v2 (re-scored) | plain · adversarial | 1.00 · 1.00 | 0.86 · 0.86 | 0.92 · 0.92 | | |
| Haiku, ground truth v2 | plain · adversarial | 0.83 · **1.00** | 1.00 · 0.43 | 0.91 · 0.60 | $0.01 · $0.29 | 50 s · 563 s |

The eval did its job: it showed that on this set the adversarial review buys breadth, not precision, at 15–25× the
tokens; it caught protocol bugs in the skill (background subagents, a blocked tally); and it showed the
pre-registered ground truth missed real bugs. Ground truth v2 is kept apart from v1
([`evalset-v1.json`](evals/adversarial-review/evalset-v1.json)), with every change and its reason in the set's
`revisions`, and applied to every condition.

**Spent on all measured runs above: $7.96 API-equivalent** (plus roughly $3–4 of smoke tests, probes and one
aborted run while building the tools).

## How to run

```bash
cd skills/skill-evals
python scripts/run_evals.py evals/hexagonal-check/evalset.json --dry-run
python scripts/run_evals.py evals/hexagonal-check/evalset.json --repeats 2 --model sonnet --out results/hexagonal-check/sonnet
python scripts/run_evals.py --rescore results/hexagonal-check/sonnet/results.json --judge sonnet --out results/hexagonal-check/sonnet-judge
python scripts/tune.py evals/hexagonal-check/evalset.json --before results/hexagonal-check/sonnet/results.json --out results/hexagonal-check/tune
```

| Option | Default | Meaning |
|---|---|---|
| `--skill DIR` | the set's `skill` | skill folder under test (e.g. an edited copy) |
| `--conditions a,b` · `--cases …` · `--split train\|holdout` | all | what to run |
| `--repeats N` | 1 | runs per case and condition |
| `--model` · `--effort` | `sonnet` | agent under test |
| `--judge MODEL` | off | LLM judge for findings the rules cannot place |
| `--parallel N` | 2 | agent processes at the same time (kept low on purpose) |
| `--timeout` · `--max-budget-usd` | 900 s · $3 | per run |
| tune: `--min-gain` · `--proposer-model` · `--candidate FILE` · `--apply` | 0.03 · `opus` | acceptance bar · proposer · measure a given edit · write an accepted edit |

### Tested

`python -m unittest` in `scripts/` — **60 tests**, no CLI calls (fake agent outputs): path normalisation and
segment matching, keyword groups, every outcome and who decided it, judge placement (only for unplaced findings,
duplicates, unknown ids), verdict labels, micro metrics, spread, hit rates, eval-set validation and fixture
materialisation (no path escapes), the seed sets' ground truth pointing at real fixture files, CLI output parsing
(structured output, fallback to a JSON block, errors, denials, tokens across subagents), command building (skill
injection, allow rules, agents), path scrubbing, summaries, the Markdown report and the SVG chart, and every
acceptance and rejection rule of the tuner.

## Limits

- **Small sets, few repeats.** 10 + 3 cases and 2 repeats show direction and spread, not significance. The report
  says so; treat a difference smaller than the spread as noise.
- **Ceiling.** Strong models already do well on small fixtures; the tuned hexagonal-check scores 1.00, so this set
  can no longer tell a good skill from a better one.
- **Keyword matching is coarse**: a finding in other words or at another file is a false positive until the judge
  (or a person) places it; the judge is an LLM and can be inconsistent, hence every decision is stored with a reason.
- **Injection is not installation.** The skill is appended to the system prompt, so the eval measures the skill's
  content, not whether its `description` makes Claude load it at the right moment.
- **The measured agent cannot write.** Commands that change files are denied, so reproductions are limited to
  existing tests and read-only commands; skills that need to write (scaffolding, fixes) need another setup.
- Reported time is the CLI's duration (wall-clock time for runs with subagents); cost is the CLI's API-equivalent
  estimate.

---

### 🇪🇸 En español

**skill-evals** mide con datos si una skill mejora de verdad el resultado de un agente. Un conjunto de casos
pequeños (proyectos o cambios de ejemplo) con la verdad escrita antes de ejecutar nada —hallazgos esperados,
falsos problemas conocidos y puntos discutibles— se pasa por Claude Code en modo headless con y sin la skill, varias
veces, en un entorno aislado (sin ajustes, hooks, MCP ni skills instaladas; la skill se inyecta solo en esa
llamada). Se calculan exhaustividad (recall), precisión, F1, falsos positivos, veredicto, coste y tiempo, con media y
dispersión. El emparejamiento es determinista (fichero + palabras clave) y, opcionalmente, un juez LLM con rúbrica
escrita resuelve lo dudoso; cada decisión queda registrada. `tune.py` pide a un agente una mejora del SKILL.md a
partir de los errores de entrenamiento, la rechaza si sobreajusta y solo la acepta si mejora sin regresiones, también
en los casos reservados. Resultado real: con Sonnet, hexagonal-check sube el recall de 0,82 a 1,00 pero baja la
precisión; una ronda de ajuste deja la precisión en 1,00 y 0 falsos positivos en los 20 runs (no aplicada: decide el
propietario). Con adversarial-review la medición mostró que, en ese conjunto, la revisión adversarial aporta
amplitud y no precisión, a 15–25 veces el coste, y destapó fallos de protocolo de la propia skill y huecos en la
verdad de referencia (corregidos en una v2 documentada, sin tocar la v1).
