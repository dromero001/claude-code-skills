# Claude Code skills

**A small set of [Claude Code](https://code.claude.com) skills I use in my own projects: one that asks before it
assumes, two that keep scope and AI usage honest, and two for reviewing and tidying code.**

> 🇪🇸 **Español:** [LEEME.md](LEEME.md)

| Skill | What it does | Use it when |
|---|---|---|
| [`clarify-first`](skills/clarify-first/SKILL.md) | Interviews you until every open point is settled. Nothing is assumed: each point ends as a verified **fact** (with its source), your **decision**, or stays **open** and blocks the work. One question at a time, each with a recommended answer; nothing starts until you confirm the summary. | Before any non-trivial task, or to stress-test a plan |
| [`brief-scope`](skills/brief-scope/SKILL.md) | Classifies every proposed item as required, agreed, implied, non-goal, domain-expected or extra, and makes each line of a proposal cite its source. Extras are named and left out until you approve them; what any user of the domain expects is asked, never dropped silently. | Projects with a brief or specification, especially when "make it production-like" tempts the agent to add features |
| [`prompt-log`](skills/prompt-log/SKILL.md) | Records each prompt that changed the outcome in a per-session file, at the moment it happens, translated faithfully. | Projects that must document how AI was used (assignments, technical tests, audits) |
| [`structural-review`](skills/structural-review/SKILL.md) | A strict maintainability review in four passes — what could be removed, where each piece should live, contracts and partial failures, and the overall design — with located findings, concrete alternatives, a cap on nits and a clear verdict. | Every code review, next to a correctness review |
| [`diff-cleanup`](skills/diff-cleanup/SKILL.md) | Removes the noise code assistants leave in a branch (narrating comments, impossible-case guards, leftover logging, type escapes, dead options) without changing behaviour, and proves it with the tests. | Before a commit or pull request |

## Reviewer subagents

Three [subagents](https://code.claude.com/docs/en/sub-agents), each answering **one** question — a single reviewer
asked to check everything tends to stop at the first kind of problem it finds. They only read and run commands; they
never edit files, and each ends with `Verdict: APPROVED` or `Verdict: CHANGES REQUIRED`.

| Reviewer | Question it answers | When |
|---|---|---|
| [`functional-reviewer`](agents/functional-reviewer.md) | Does the change deliver what the brief, the specification and the plan ask, with nothing missing and no unapproved extra? | After every task and on the whole plan |
| [`code-reviewer`](agents/code-reviewer.md) | Is the code maintainable (with `structural-review`) and correct, and does it respect the architecture's boundaries? | After every task and on the whole plan |
| [`risk-reviewer`](agents/risk-reviewer.md) | What can go wrong in production: security, data loss, silent failures, half-applied state, concurrency, resilience? | On the whole plan, before a release |

Functional and code review run per task because their problems are local and cheapest to fix early; risk review
runs on the whole plan because operational risks usually live *between* tasks.

## Install

**As a plugin** (all skills, kept up to date):

```
/plugin marketplace add dromero001/claude-code-skills
/plugin install david-skills@dromero001-skills
```

**One skill by hand:** copy its folder into `~/.claude/skills/` (for all your projects) or into a project's
`.claude/skills/` (for that project only), e.g.:

```
git clone https://github.com/dromero001/claude-code-skills
cp -r claude-code-skills/skills/clarify-first ~/.claude/skills/
```

Claude Code picks a skill up from its `description` when the situation matches, or you can ask for it by name
("use clarify-first").

## How they are written

- **One job per skill**, with the trigger in the `description` so the agent loads it at the right moment.
- **Checkable rules over advice:** states a point can be in, an output contract, thresholds, red-flag phrases that
  signal the rule is about to be broken.
- **Project-neutral:** `brief-scope` and `prompt-log` started in a technical test (a flight search aggregator), where
  they kept the scope and the AI-usage record honest under deadline pressure; these versions drop everything
  specific to that project.

## Licence

[MIT](LICENSE) © 2026 David Romero. Claude and Claude Code are products of Anthropic; this personal project is not
affiliated with Anthropic.

## Author

**David Romero** — [github.com/dromero001](https://github.com/dromero001)
