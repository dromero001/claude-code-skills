---
name: skill-evals
description: Measure whether a Claude Code skill (or a subagent, or a prompt) actually improves results, with data - run an eval set of small fixtures with known findings through Claude Code headless with and without the skill, score recall, precision, cost and time over repeated runs, and tune the SKILL.md only when an edit wins without regressions. Use when writing or changing a skill, before claiming a skill helps, when comparing review strategies, or when the user asks to evaluate, benchmark or improve a skill.
---

# Skill evals

A skill is a bet that some instructions make an agent better at a task. "It looks better on the example I tried" is
not evidence: agent outputs vary from run to run, and the example you tried is the one you wrote the skill for. This
skill turns the bet into numbers: a fixed set of cases with a ground truth written **before** any run, the same
agent with and without the skill, repeated runs, and a report that shows the spread, the cost, and every decision
the scorer made.

The tools are in `scripts/` (Python 3.10+, standard library only; they call the `claude` CLI, nothing else).
`<this skill>` is the folder this SKILL.md was loaded from: write its full path, because commands run from the project
folder, not from here.

## 1. Write the eval set first

`evals/<skill>/evalset.json` — one case per situation the skill is meant to handle. Each case has:

- a **fixture**: a folder with a tiny project or a change (`CHANGE.md` + `CHANGE.diff` + the files), small enough to
  read in a minute, realistic enough that a reviewer would recognise it;
- the **task prompt** (one for the whole set is best: the conditions must differ only in the skill);
- **expected findings**: id, a one-line description, and matching hints — the file(s) where a correct report would
  point, and keyword groups (every group needs one hit);
- **non-issues**: the plausible-looking things that are *not* problems (a recorded trade-off, a guarded "null", a
  pure standard-library type in the domain). A finding that matches one is a false positive with a name;
- optional `neutral` patterns for debatable points (neither rewarded nor penalised), an `expected_verdict`, and a
  `split` (`train` or `holdout`).

Include healthy cases (nothing to find) and cases built around a known false positive; without them precision is
not measured at all. Write the ground truth before running anything, and do not reshape it after seeing outputs to
make the numbers nicer: if an agent finds a real problem you missed, add it **with a note in the case** and re-score
(`--rescore`) every condition, not only the one that found it.

## 2. Run

```bash
python <this skill>/scripts/run_evals.py evals/<skill>/evalset.json --dry-run          # see the exact commands
python <this skill>/scripts/run_evals.py evals/<skill>/evalset.json --repeats 2 --out results/<skill>/<model>
```

Each run gets a fresh temporary copy of the fixture and a `claude -p` session with no user settings, hooks, MCP
servers or installed skills; the skill under test is injected for that one call (its SKILL.md appended to the system
prompt, its folder added read-only, its scripts pre-approved). Commands that change files are denied. Conditions
default to `baseline` vs `with-skill`; a set can define others (subagents from `agents/*.md`, extra system text,
tools, an MCP server of its own through `mcp_config`). Use at least two repeats: the report gives mean ± standard deviation (min–max) per metric, and a difference
smaller than the spread is not a difference.

A run that failed for a reason outside the agent (the account's usage limit, a timeout of the machine) is not a
miss: re-run only those with `python <this skill>/scripts/run_evals.py --retry-failed results/<skill>/<model>/results.json`, which
keeps the successful runs and lists every replaced one with its original error.

## 3. Read the report, not just the table

`report.md` has the summary (recall, precision, F1, false positives per case, verdict accuracy, cost, time, tokens),
a chart, a per-case table, every miss with its hit rate, and every false positive with what it matched. For each
false positive decide which it is:

- a real error of the agent (the point of the measurement — leave it);
- the same issue reported at another place or in other words: run `--rescore --judge <model>`; the judge sees only
  what the rules could not place, follows a written rubric, and each of its decisions is recorded with its reason;
- a real problem the ground truth missed: fix the ground truth as described in step 1.

## 4. Tune, only if the numbers say so

```bash
python <this skill>/scripts/tune.py evals/<skill>/evalset.json --before results/<skill>/<model>/results.json --out results/<skill>/tune
```

An agent proposes one edit to SKILL.md from the **train** misses and false positives (holdout cases are never shown
to it). The edit is rejected without a run if it renames the skill, grows the file by more than 40%, or names
fixture files or classes. Otherwise it is measured on a temporary copy and kept only if train F1 rises by more than
`--min-gain` *and* more than the run-to-run spread, recall and precision do not drop, no expected finding that was
found at least half of the time disappears, no case gains a false positive, and holdout F1 does not drop. The real
SKILL.md changes only with `--apply`, and a person should still read `skill.diff` before committing it.

## 5. Report honestly

State the model, the number of cases and repeats, the cost and the time; show the spread; say which matches the
judge decided; name ceiling effects (both conditions near 1.0 means the set is too easy to tell them apart) and
what the set does not cover. A skill that does not move the numbers is a result worth publishing too.

## Red flags

- Comparing one run of each condition and calling the difference an improvement.
- Ground truth edited after looking at which condition found what.
- Only broken fixtures: a skill that flags everything scores perfect recall.
- Tuning on all cases and reporting the same cases as the proof.
- A judge used for every match (it should only settle what the rules cannot), or a judge whose decisions are not
  in the results file.
