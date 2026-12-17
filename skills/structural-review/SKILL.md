---
name: structural-review
description: Strict maintainability review of a change (branch, pull request or diff) that judges its structure, not its style. Use for every code review the user asks for, alongside any correctness review, and whenever the user asks for a deep, harsh or structural review of code quality.
---

# Structural review

A change can pass every test and still leave the code harder to change next time. This review looks only at
that: how many ideas a reader must now hold, where they live, and what could have been left out. Correctness,
security and performance belong to other reviews.

## Before reading the diff

1. Read what the change is for: the issue, the commit messages, the PR description.
2. Read the files the diff touches **in full**, not only the hunks. Structure problems sit between hunks.
3. Write down, in one sentence each, the **concepts the change introduces**: new types, modes, flags, branches
   of behaviour, files, configuration keys. This list drives the rest of the review.

## Pass 1 — Subtraction

For each concept on the list, ask whether the same behaviour is reachable without it.

- Could an existing type, function or module absorb it naturally?
- Could the data be shaped so the branch is not needed (a lookup table instead of an `if` chain, a sum type
  instead of a boolean plus a nullable field)?
- Is it a wrapper, adapter or helper that only forwards its arguments?
- Is it a special case that a more general rule already covers?

A finding here names what disappears and estimates the gain ("removes the `legacyMode` flag and both branches
that read it, about 40 lines"). Moving code from one place to another is not a subtraction.

## Pass 2 — Placement

- Does each new piece of logic live in the module that owns its concept, or did it land where it was easiest to
  reach (a controller doing domain work, a shared utility learning about one feature)?
- Did the change copy something the codebase already has? Search for it before claiming it is new.
- Did a file or function grow past a size where it stops being readable in one sitting? As a default threshold:
  a file crossing **800 lines**, a function crossing **60 lines**, nesting deeper than **3 levels**. Crossing one
  needs a reason in the review; staying under one is not a free pass.

## Pass 3 — Contracts

- Are the inputs and outputs of new functions typed as tightly as the domain allows? Flag `any`, casts, optional
  parameters and catch-all maps that hide what the code actually expects.
- What happens when a step fails halfway? Flag sequences that can leave data partly written when one transaction,
  one atomic write or a reordering would not.
- Are errors handled where something can be done about them, or swallowed and logged where nothing can?
- Is independent work done one after another only because it was written that way, when running it together
  would also make the flow simpler?

## Pass 4 — The whole picture

Read the change once more as a newcomer to the codebase. Would the shape of the solution be obvious to them,
or does it depend on knowing the history of this branch? If there is a simpler overall design, describe it in a
short paragraph even if it means redoing part of the work: that is the most valuable finding a review can make.

## Writing findings

Each finding has:

- **Where:** `path/to/file.ext:line`.
- **What:** the structural problem in one sentence, in terms of the concepts list.
- **Instead:** a concrete alternative (a sketch of the code or the new boundary), and what it removes or simplifies.
- **Severity:** `blocker` (makes the codebase measurably worse: a new branch in an unrelated flow, logic in the
  wrong layer, a size threshold crossed without reason, a duplicated helper), `should` (a clear improvement the
  author should make now) or `nit`.

Limit `nit`s to **five** per review; drop the rest. Order findings blocker → should → nit. If there is nothing
structural to say, say so in one line and do not invent findings.

## Verdict

End with one of:

- **Approve** — no blockers.
- **Approve after changes** — blockers exist but each has a clear, local fix.
- **Rethink** — the overall shape is the problem; the Pass 4 paragraph explains the alternative.

A change does not get **Approve** only because it works. It gets it because the code is at least as easy to
change after it as before it.

## Tone

Plain and specific. Name the problem and the alternative; skip praise padding and hedging. Disagreement is about
the code, never the author.
