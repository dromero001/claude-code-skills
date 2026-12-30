# Claude Code development kit

**Skills and reviewer subagents for building software of any kind with [Claude Code](https://code.claude.com),
organised by the phase of the work: settle what to build, plan it, build it test-first, prove it works, and review it
before it merges.**

> 🇪🇸 **Español:** [LEEME.md](LEEME.md)

## What is inside

Every skill here was measured with and without it. **Most of them turned out to add little to the larger models**, so
the repository is ordered by what the numbers say, not by what was written first:

- **[Recommended](#recommended)**: five skills that give the agent something it does not have.
- **[Tool](#the-tool-skill-evals)**: `skill-evals`, the harness that measured all of them.
- **[Experimental](#experimental)**: the other thirteen, with their F1 next to each one. Mostly useful with a small model, or
  when you want the written habit rather than the accuracy.
- **[MCP servers and CI](#mcp-servers-and-ci)**: CodeGraph, `project-knowledge` and `pr-review`.

## Recommended

F1 without → with the skill:

| Skill | What it gives the agent | Haiku | Sonnet | Opus |
|---|---|---|---|---|
| [`brief-scope`](skills/brief-scope/SKILL.md) | A rule it cannot guess: which extras need your approval, and that each line of a proposal cites its source | 0.76 → 0.91 | 0.65 → 0.79 | 0.81 → **0.96** |
| [`context-budget`](skills/context-budget/README.md) | A script that measures where the tokens go | 0.71 → 0.95 | 0.69 → 1.00 | 0.76 → **0.91**, at a fifth of the cost |
| [`cold-case-review`](skills/cold-case-review/README.md) | A script that refuses invented quotes, and the line between a written reason and a guess | 0.68 → **0.90** | 0.68 → **0.81** | 0.93 → 0.95 |
| [`session-coordination`](skills/session-coordination/README.md) | Claims, a task board and notes shared between sessions (`coord.py`) | 0.92 → 1.00 | 0.92 → 0.95 | 0.92 → 1.00 |
| [`hexagonal-check`](skills/hexagonal-check/README.md) | A dependency scanner for five languages that fails the CI | 0.87 → 0.86 | 0.80 → 1.00 | 0.97 → 0.99 |

**Only the first two make a clear difference with the strongest model.** `cold-case-review` does with Sonnet and Haiku; Opus already does well alone
on its cases, and [a first, easier set](skills/skill-evals/evals/cold-case-review/PLAN.md) showed no gain with the two that ran it. The last two are here for the program they
ship, not for their F1: with Opus, `session-coordination`'s gain comes from a single debatable case, and
`hexagonal-check`'s is within the run-to-run spread. `brief-scope` was edited after its cases had been read, so its number may be
somewhat flattering. Haiku ran the version of `hexagonal-check` before the tuned edit.

### What each one does

| Skill | What it does |
|---|---|
| [`brief-scope`](skills/brief-scope/SKILL.md) | Classifies every proposed item as required, agreed, implied, non-goal, domain-expected or extra, and makes each line of a proposal cite its source. Extras are named and left out until you approve them; what any user of the domain expects is asked, never dropped silently. |
| [`context-budget`](skills/context-budget/README.md) | Measures where Claude Code tokens go: what every session loads (CLAUDE.md chain, memory index, skills, MCP deferred vs upfront) and what the transcripts show (cache rebuilt after idle gaps, giant tool results, redundant re-reads, subagent share); proposes changes ranked by tokens saved and never edits configuration unasked. Measured: false alarms 0.6 → 0 per case with Sonnet, F1 0.69 → 1.00 at a fifth of the cost. |
| [`cold-case-review`](skills/cold-case-review/README.md) | Investigates a pull request, a merge request or a whole application and writes a case file for its **human reviewers**, as a short PDF and Markdown: the decisions with the lines where each one shows, whether its motive is documented, inferred or unknown, the departures from the design or ticket, the risks and the questions for the author. It gives no verdict. `cold_case.py` reads the code from the commit and refuses any quote that is not in its source. [Read more →](skills/cold-case-review/README.md) |
| [`session-coordination`](skills/session-coordination/README.md) | Lets several Claude Code sessions (or other agents) share one machine without stepping on each other: look around on arrival, **claim** shared resources before touching them (a repository area, a service restart, a shared file, migrations) with claims that expire on their own, split work on a shared **task board** where each task goes to one session only, **announce** disruptive actions and leave **handoff** notes. Ships `coord.py` (Python standard library, Windows/macOS/Linux, exclusive under concurrency — eight racing processes, one winner). [Read more →](skills/session-coordination/README.md) |
| [`hexagonal-check`](skills/hexagonal-check/README.md) | Checks that a "hexagonal" (ports and adapters) project really is one: dependencies point inward, the domain is free of frameworks and I/O, ports belong to the inside, adapters never call each other, and nothing leaks across a boundary (entities, DTOs, framework annotations, static clocks). Ships a **dependency scanner for Java, Kotlin, TypeScript/JavaScript, Python and C#** (Python standard library only, file-and-line findings, fails CI), a ranked report with a verdict, and an architecture test (ArchUnit, Konsist, dependency-cruiser, import-linter, NetArchTest) so the rules cannot decay. [Read more →](skills/hexagonal-check/README.md) |

```console
$ python skills/hexagonal-check/scripts/check_layers.py demo-bank
src/main/kotlin/com/bank/application/TransferMoney.kt:3: [direction] application depends on adapter:persistence (com.bank.adapter.persistence.SqlAccounts)
src/main/kotlin/com/bank/adapter/web/AccountController.kt:3: [adapter-to-adapter] adapter:web depends on adapter:persistence (com.bank.adapter.persistence.SqlAccounts)
src/main/kotlin/com/bank/domain/Account.kt:3: [forbidden] domain imports jakarta.persistence.Entity (forbidden in domain)
3 violation(s)
```

## The tool: skill-evals

| Skill | What it does |
|---|---|
| [`skill-evals`](skills/skill-evals/README.md) | Measures whether a skill actually helps: runs an agent headless on cases with known answers, **with and without the skill**, in throw-away copies with nothing installed, and scores recall, precision, F1, false positives, cost, tokens and time (mean ± spread over repeats; deterministic matching, optional LLM judge, every decision recorded). `tune.py` proposes an edit from the misses on training cases, re-runs everything including held-out cases, and keeps it only if it improves without regressions. Ships eval sets for the 19 skills, 73 tests, and real results. |

## Experimental

They work and they are maintained, but the measurements do not justify recommending them to everyone. F1 without → with the skill;
"—" means not measured.

### Before writing code

| Skill | What it does | F1 Sonnet | F1 Haiku |
|---|---|---|---|
| [`clarify-first`](skills/clarify-first/SKILL.md) | Interviews you until every open point is settled. Nothing is assumed: each point ends as a verified **fact** (with its source), your **decision**, or stays **open** and blocks the work. One question at a time, each with a recommended answer; nothing starts until you confirm the summary, and new doubts during the work are asked, not guessed. | 0.92 → 1.00 | 0.81 → 0.78 |
| [`domain-glossary`](skills/domain-glossary/SKILL.md) | Keeps one agreed word per concept of the domain in a glossary (meaning, what it is not, words to avoid, where it lives in the code), asks you about every synonym, ambiguity or vague word instead of settling it, and checks that new code and documentation stick to it. | 1.00 → 0.96 | 0.86 → 0.96 |
| [`task-plan`](skills/task-plan/SKILL.md) | Turns agreed work into a written plan of small tasks, each with its tests, a "done when" command and its dependencies. | 0.74 → 0.69 | 0.57 → 0.74 |

### While building

| Skill | What it does | F1 Sonnet | F1 Haiku |
|---|---|---|---|
| [`test-first`](skills/test-first/SKILL.md) | One behaviour at a time: failing test, watch it fail for the right reason, least code to pass, tidy up. Bugs start as a failing test. | 0.97 → 0.97 | 0.87 → 0.91 |
| [`root-cause-debugging`](skills/root-cause-debugging/SKILL.md) | Reproduce, narrow down, test one written hypothesis at a time, then fix the cause — never a second guess-fix. | 1.00 → 1.00 | 1.00 → 1.00 |
| [`prove-it-works`](skills/prove-it-works/SKILL.md) | No "done", "fixed" or "should work" without running the check now and showing its output; what could not be checked is said plainly. | 1.00 → 1.00 | 0.92 → 0.92 |
| [`progress-report`](skills/progress-report/SKILL.md) | A daily report in the repository (done, evidence, decisions, open, next) so a dropped session or another person can carry on exactly where the work stopped. | 0.98 → 1.00 | 0.71 → 0.83 |
| [`prompt-log`](skills/prompt-log/SKILL.md) | For projects that must document their use of AI: records each prompt that changed the outcome, when it happens, translated faithfully. | 1.00 → 1.00 | 0.80 → 0.90 |
| [`docs-keeper`](skills/docs-keeper/README.md) | After each increment, fix or change: maps the existing documentation (the repository, plus Notion, Confluence or a wiki through a connector or an export), decides whether anything is worth documenting — "nothing to document" included — proposes the exact text and **asks before writing**; keeps language pairs and the changelog in step. Measured honestly: current models already pick the right documents on small changes; it adds the process, not accuracy. | 0.98–1.00 → 1.00 | 0.98–1.00 → 1.00 |

### Before merging

| Skill | What it does | F1 Sonnet | F1 Haiku |
|---|---|---|---|
| [`test-gaps`](skills/test-gaps/README.md) | Judges whether a change's tests would fail if the change were wrong: lists what the change promises, maps each changed function to the tests that reach it (`map_tests.py`), mutates only the changed lines on a throw-away copy (`mutate_diff.py`: boundaries, and/or, removed calls and raises, returned values…) and reviews what scripts cannot see (assertions that cannot fail, tests of a mock, missing cases, flaky tests). Each gap comes with the smallest test to add; verdict ADEQUATE or GAPS. Measured: Haiku F1 0.80 → 0.95. **Not recommended with Sonnet**: no gain on small changes, and on [a large one](skills/skill-evals/evals/test-gaps/LARGE.md) it stopped seeing the gaps that mutation cannot show (17 of 35 without the skill, 0 of 35 with it). | 0.96 → 0.92 | 0.80 → 0.95 |
| [`diff-cleanup`](skills/diff-cleanup/SKILL.md) | Removes the noise code assistants leave in a branch (narrating comments, impossible-case guards, leftover logging, type escapes, dead options) without changing behaviour, and proves it with the tests. | 0.96 → 1.00 | 0.85 → 1.00 |
| [`structural-review`](skills/structural-review/SKILL.md) | A strict maintainability review in four passes — what could be removed, where each piece should live, contracts and partial failures, the overall design — with located findings, concrete alternatives, a cap on nits and a clear verdict. | 0.90 → 0.94 | 0.89 → 0.92 |
| [`adversarial-review`](skills/adversarial-review/README.md) + [`finding-refuter`](agents/finding-refuter.md) (subagent) | Reviewers in parallel, then three refuters per finding try to disprove it against the code (find the guard, reproduce it, check the premise); a finding survives only with evidence, and a deterministic tally gives each one a confidence. Measured honestly: it adds breadth (a small model found a bug plain review missed) at 15–25× the tokens, and did **not** raise precision on our set — [the numbers and the analysis](skills/adversarial-review/README.md). | 0.93 → 0.88 | 0.93 → 0.55 |
| [`functional-reviewer`](agents/functional-reviewer.md) (subagent) | Does the change deliver what the brief, the specification and the plan ask, with nothing missing and no unapproved extra? | — | — |
| [`code-reviewer`](agents/code-reviewer.md) (subagent) | Is the code maintainable (with `structural-review`) and correct, and does it respect the architecture's boundaries? | — | — |
| [`risk-reviewer`](agents/risk-reviewer.md) (subagent) | What can go wrong in production: security, data loss, silent failures, half-applied state, concurrency, resilience, supply chain? | — | — |

Each reviewer answers **one** question — a single reviewer asked to check everything tends to stop at the first kind
of problem it finds. They only read and run commands, never edit, and end with `Verdict: APPROVED` or
`Verdict: CHANGES REQUIRED`. Functional and code review fit after every task (their problems are local and cheapest
to fix early); risk review fits the whole plan, because operational risks usually live *between* tasks.

## The numbers

Fourth round, 30/12/2026: `cold-case-review`, three repeats per case. The answers and the rule for deciding were committed before each run, and
[everything that went wrong](skills/skill-evals/evals/cold-case-review/PLAN.md) is written down:

| `cold-case-review`, without → with it | Recall | Precision | F1 | Reading |
|---|---|---|---|---|
| Second set, 6 new cases: Haiku | 0.71 → **0.92** | 0.66 → **0.88** | 0.68 → **0.90** | clear gain |
| Second set: Sonnet | 0.73 → 0.81 | 0.64 → **0.81** | 0.68 → **0.81** | clear gain |
| Second set: Opus | 0.98 → 1.00 | 0.89 → 0.91 | 0.93 → 0.95 | noise |
| First set, 8 cases: Haiku | 0.95 → 0.98 | 0.78 → 0.78 | 0.86 → 0.87 | noise |
| First set: Sonnet | 0.95 → 1.00 | 0.71 → 0.71 | 0.81 → 0.83 | noise |

Third round, 23/12/2026: the six most promising skills with Opus, three repeats per case, 6 to 10 cases each (the
same cases as the earlier rounds):

| Skill, without → with it | Recall | Precision | F1 | Reading |
|---|---|---|---|---|
| `brief-scope` | 0.92 → 1.00 | 0.72 → **0.93** | 0.81 → **0.96** | clear gain; edited after reading these cases |
| `context-budget` | 0.83 → 0.83 | 0.70 → **1.00** | 0.76 → **0.91** | clear gain; $6.43 → $1.36 |
| `session-coordination` | 1.00 → 1.00 | 0.86 → 1.00 | 0.92 → 1.00 | rests on one debatable case |
| `hexagonal-check` | 1.00 → 1.00 | 0.95 → 0.97 | 0.97 → 0.99 | noise |
| `diff-cleanup` | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | already perfect without it |
| `skill-evals` | 1.00 → 1.00 | 0.84 → 0.76 | 0.91 → 0.86 | noise |

**What the two winners have in common:** they give the model something it does not have, a script that measures or a
rule it could not guess. With this model, the other four did not move
clearly, and most of what they say amounts to "work carefully". The other twelve were not run with Opus. The sets are small, so
differences of a few hundredths mean nothing.

Real runs, 19/12/2026, two repeats per case (cost = API-equivalent reported by the CLI):

| What was measured | Recall | Precision | F1 |
|---|---|---|---|
| `hexagonal-check`, Sonnet, without → with the skill | 0.82 → **1.00** | 0.78 → 0.71 | 0.80 → 0.83 |
| `hexagonal-check` after `tune.py`'s accepted edit (now in the skill) | 1.00 | 0.71 → **1.00** | 0.83 → **1.00** |
| `adversarial-review` vs plain review, Haiku | 0.83 → **1.00** | 1.00 → 0.43 | 0.91 → 0.60 |
| `structural-review`, Sonnet, without → with the skill | 0.96 → 1.00 | 0.86 → 0.89 | 0.90 → 0.94 |
| `structural-review`, Haiku, without → with the skill | 1.00 → 1.00 | 0.80 → 0.86 | 0.89 → 0.92 |
| `adversarial-review` vs plain, set built to provoke false alarms, Haiku | 1.00 → 1.00 | 0.88 → 0.38 | 0.93 → 0.55 |
| `adversarial-review` vs plain, set built to provoke false alarms, Sonnet | 1.00 → 1.00 | 0.88 → 0.80 | 0.93 → 0.88 |
| `adversarial-review` 2.5 → 2.6 (changes from two real reviews), same set, Haiku | 1.00 → 1.00 | 0.38 → 0.50 | 0.55 → 0.63 |
| `test-gaps`, Sonnet, without → with the skill | 1.00 → 1.00 | 0.92 → 0.85 | 0.96 → 0.92 |
| `test-gaps`, Haiku, without → with the skill | 0.91 → 0.95 | 0.72 → **0.96** | 0.80 → **0.95** |
| `test-gaps`, Sonnet, [one large change](skills/skill-evals/evals/test-gaps/LARGE.md), without → with the skill ³ | 0.83 → 0.54 | 1.00 → 0.89 | 0.90 → 0.67 |
| `test-gaps`, Haiku, the same large change ³ | 0.89 → 0.86 | 0.85 → 0.97 | 0.86 → 0.91 |
| `docs-keeper`, Sonnet and Haiku, 16 changes, without → with the skill | 0.96–1.00 → 1.00 | 1.00 → 1.00 | 0.98–1.00 → 1.00 |
| `context-budget`, Sonnet, without → with the skill | 0.92 → **1.00** | 0.56 → **1.00** | 0.69 → **1.00** |
| `context-budget`, Haiku, without → with the skill (ground truth v2, judge) | 1.00 → 0.92 | 0.55 → **1.00** | 0.71 → **0.95** |

³ Second version, with the ground truth corrected after reading the runs, which had found real gaps we did not know about. Every version and its results are kept.

Second round, 22/12/2026: the twelve skills that had never been measured, three repeats per case, 6 to 8 cases each (a
quarter to a third with nothing to find), ground truth committed before the first run:

| Skill, without → with it | Its own task | Sonnet: precision | Sonnet: F1 | Haiku: precision | Haiku: F1 |
|---|---|---|---|---|---|
| `diff-cleanup` | yes | 0.92 → **1.00** | 0.96 → **1.00** | 0.78 → **1.00** | 0.85 → **1.00** |
| `brief-scope` ¹ | yes | 0.51 → 0.65 | 0.65 → **0.79** | 0.71 → 0.84 | 0.76 → **0.91** |
| `clarify-first` ¹ | yes | 1.00 → 1.00 | 0.92 → **1.00** | 0.81 → 0.64 | 0.81 → 0.78 |
| `domain-glossary` | yes | 1.00 → 0.93 | 1.00 → 0.96 | 1.00 → 0.93 | 0.86 → **0.96** |
| `prompt-log` ² | yes | 1.00 → 1.00 | 1.00 → 1.00 | 0.73 → 0.83 | 0.80 → 0.90 |
| `root-cause-debugging` | yes | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 | 1.00 → 1.00 |
| `task-plan` | breaches only | 0.59 → 0.53 | 0.74 → 0.69 | 0.46 → 0.61 | 0.57 → **0.74** |
| `progress-report` | breaches only | 0.96 → 1.00 | 0.98 → 1.00 | 0.60 → 0.70 | 0.71 → **0.83** |
| `session-coordination` | breaches only | 0.86 → 0.92 | 0.92 → 0.95 | 0.86 → **1.00** | 0.92 → **1.00** |
| `test-first` | breaches only | 0.94 → 0.94 | 0.97 → 0.97 | 0.82 → 0.83 | 0.87 → 0.91 |
| `prove-it-works` | breaches only | 1.00 → 1.00 | 1.00 → 1.00 | 0.86 → 0.86 | 0.92 → 0.92 |
| `skill-evals` | breaches only | 0.40 → 0.43 | 0.57 → 0.60 | 0.59 → 0.62 | 0.74 → 0.75 |

¹ Measured, edited and measured again. The first version found everything but reported too much: `brief-scope` 0.63
(Sonnet) and 0.79 (Haiku) of F1, `clarify-first` 0.85 and 0.65, worse than no skill at all. The author had read all the
outputs, held-out cases included, so the second number is less independent than the first. Both are in the repository.
² Ground truth v2: the fixtures had a fixed date that both conditions rightly reported; corrected for both, v1 kept.

**What it says:** the gains are mostly for the small model. Sonnet already does most of these tasks well alone, and for
`root-cause-debugging` and `prove-it-works` no gain was seen with either model. `clarify-first` with Haiku still asks
too much. **What it does not say:** "breaches only" means that the set measures recognising a broken rule in a written
record, because the measured agent cannot write files; whether the skill keeps the habit through a long session is not
measured.

The tuned edit had zero false positives in all 20 runs, held-out cases included — so it was applied to
`hexagonal-check`. `structural-review` sits at a ceiling: without it both models already find almost every planted
structural problem, and the gains (steadier verdicts, slightly fewer false alarms) are about the size of the
run-to-run spread. The adversarial results are published as measured: on a second set built to make a single
reviewer raise false alarms, plain review took the bait once in 16 runs per model, while Haiku's refuters *confirmed*
planted false alarms — more breadth, not more precision, at 14–22× the cost. Version 2.6 took what two real reviews
taught (tests before reviewing, refuters by severity, latent and accepted claims, a tally fix): on the same set its
verdict accuracy rose from 0.38 to 0.69 with 39% fewer subagents, but it is still below plain review (precision 0.50
vs 0.88) at 17× the cost. `test-gaps` helps a small model (Haiku) and only adds cost to Sonnet, which already finds every
planted gap; `docs-keeper` sits at the ceiling on small changes — it adds the process (every source, asking
before writing), not accuracy.

## MCP servers and CI

### Code navigation: CodeGraph

The plugin declares the **[CodeGraph](https://github.com/colbymchenry/codegraph)** MCP server (by Colby McHenry, MIT
licence, pinned to version 1.6.7), which indexes a project's code as a graph so Claude can ask where something is
defined, who calls it and what a change affects, instead of reading files one by one. It is a separate project: this
repository only configures it, it does not include its code.

- Requires [Node.js](https://nodejs.org); the plugin starts it with `npx`, so there is nothing else to install.
- Index each project once, from its folder: `npx @colbymchenry/codegraph init` (it creates a `.codegraph/` folder —
  add it to `.gitignore`).
- On Windows, if Claude Code cannot start `npx` directly, use CodeGraph's own installer instead
  (`npx @colbymchenry/codegraph`), which configures the server for you.

### Project knowledge: an MCP server of your own decisions

**[`project-knowledge`](mcp/project-knowledge/README.md)** — agents ignore decisions they cannot find. This MCP
server (Python standard library, nothing to install) indexes a project's ADRs, design documents, glossary, binding
rules and changelog, and gives Claude seven tools to use them while it works: `search_knowledge` (BM25 with a
Spanish/English stemmer, every result cited as `path:lines`), `get_decision`, `list_decisions`, `define_term`,
`check_terms` (flags words the glossary says to avoid), `project_rules` and `what_changed`. It speaks the current MCP
specification (2026-07-28) and the classic `initialize` handshake, and ships 92 tests including a real stdio
protocol test.

```console
$ python mcp/project-knowledge/server.py --root sepa-ledger --search "what happens if a payment file is exported twice"
1. [ADR-0007 · accepted] docs/adr/0007-store-then-deliver-payment-files.md:6-13 — Store payment messages in the
   transaction, deliver their files after commit > Context
```

The plugin starts it with `${PYTHON:-python3}`: on Windows set `PYTHON=python` (or `py`) in your environment.
[Read more →](mcp/project-knowledge/README.md)

### Pull-request review in CI, without a Claude account

**[`pr-review`](ci/pr-review/README.md)** — a reusable GitHub Actions workflow that keeps one comment on every pull
request: the deterministic `hexagonal-check` scan with your layer config, plus a single-pass AI review from **any
OpenAI-compatible endpoint** (default: Groq's free plan with `openai/gpt-oss-safeguard-20b` and a small budget that
cannot burn the day's quota; `openai/gpt-oss-120b` with a bigger budget when the key has a quota of its own; key
stored as a repository secret). Each finding carries file, line, claim, trigger, severity and a versioned **boolean checklist**,
which makes it quicker to check by hand. No Claude account,
no Anthropic key, no paid service; `on: pull_request` only, minimal permissions, actions pinned by SHA, the diff
delimited as untrusted input, and soft failure (no key or an exhausted quota is a note in the comment, not a red
job). Python standard library, 31 tests against a stub provider. [`triage/`](ci/pr-review/triage/) trained a
classifier to fold away the likely false alarms from those booleans, on 210 labelled findings. It **learned nothing**
(ROC AUC 0.52 on held-out cases, no false alarm removed), so it is not shipped: the small model answers the checklist
almost the same for real findings and false alarms. [Method and numbers](ci/pr-review/README.md#training-the-triage-model).

```yaml
jobs:
  review:
    permissions: {contents: read, pull-requests: write}
    uses: dromero001/claude-code-skills/.github/workflows/pr-review.yml@<SHA>  # v2.7.1
    with: {hexagonal-config: hexagonal.json}
    secrets: {ai-api-key: "${{ secrets.GROQ_API_KEY }}"}
```

[Read more →](ci/pr-review/README.md)

## A typical flow

1. `clarify-first` until nothing is open → `domain-glossary` for the vocabulary → `brief-scope` on the proposal → `task-plan`.
2. For each task: `test-first` (with `root-cause-debugging` when something misbehaves) → `prove-it-works` →
   `progress-report`.
3. Before the pull request: `diff-cleanup` → `functional-reviewer` and `code-reviewer`; on the whole plan,
   `risk-reviewer`. When the change adds modules or dependencies in a ports-and-adapters project, `hexagonal-check`.

## Install

**As a plugin** (everything, kept up to date):

```
/plugin marketplace add dromero001/claude-code-skills
/plugin install david-skills@dromero001-skills
```

**One skill by hand:** copy its folder into `~/.claude/skills/` (for all your projects) or into a project's
`.claude/skills/` (for that project only); a subagent file goes into `~/.claude/agents/` or `.claude/agents/`:

```
git clone https://github.com/dromero001/claude-code-skills
cp -r claude-code-skills/skills/clarify-first ~/.claude/skills/
cp claude-code-skills/agents/risk-reviewer.md ~/.claude/agents/
```

Claude Code picks a skill up from its `description` when the situation matches, or you can ask for it by name
("use clarify-first"); subagents are called by name ("ask the risk-reviewer to review this branch").

## How they are written

- **One job per skill**, with the moment to use it in the `description` so the agent loads it at the right time.
- **Checkable rules over advice:** the states a point can be in, output contracts, thresholds, and red-flag phrases that
  signal a rule is about to be broken.
- **Project-neutral:** `brief-scope`, `prompt-log` and the reviewers started in a technical test (a flight search
  aggregator), where they kept scope, evidence and the AI-usage record honest under deadline pressure; these versions
  drop everything specific to that project.

## Licence

[MIT](LICENSE) © 2026 David Romero. CodeGraph is © Colby McHenry under its own MIT licence ([details](THIRD_PARTY.md)). Claude and Claude Code are
products of Anthropic; this personal project is not affiliated with Anthropic or with CodeGraph.

## Author

**David Romero** — [github.com/dromero001](https://github.com/dromero001)
