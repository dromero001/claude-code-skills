---
name: brief-scope
description: Use when proposing, designing, planning or building anything for a project that has a brief, a specification or recorded requirements — especially when asked to make it "production-like" or "like the real thing", or when tempted to add a parameter, field, screen, state, metric, alert, endpoint, tool or service that the brief does not name.
---

# Brief scope

## Core principle

The brief and the user's recorded decisions define the scope. Everything else is the user's call: name it as an
**EXTRA**, never slip it in. "Production-like" or "a real product does this" is a reason to *propose* an extra,
never a licence to include it.

## Find the sources first

Before classifying anything, locate in the project (ask the user if you cannot find them):

- **The brief:** the assignment, ticket or requirements document, and any summary of it (a design spec's goals).
- **Recorded decisions:** decision logs, spec sections marked as decided, meeting or session notes.
- **Declared non-goals:** what the brief or the spec explicitly leaves out.

## Classes

| Class | Means |
|---|---|
| **REQUIRED** | Stated in the brief |
| **AGREED** | A decision the user has recorded |
| **IMPLIED** | Something a REQUIRED or AGREED item cannot work without at all (e.g. a cursor parameter for keyset pagination). If the item could ship without it, it is an EXTRA |
| **NON-GOAL** | Declared out of scope. Never propose these |
| **DOMAIN-EXPECTED** | Not named in the brief, but any user of the domain expects it without being told (the travel date in a flight search, the total in a shopping cart). Never settle it yourself as a NON-GOAL or an EXTRA: it is a question for whoever owns the requirements |
| **EXTRA** | Anything you cannot trace to one of the rows above, including what you consider standard practice |

**Goals named in one word** ("observability", "CI", "security"): only their **minimum** is REQUIRED — the
smallest set that lets a reviewer see the goal working. List that minimum with the source `(minimum for <goal>)`.
Every further metric, dashboard, alert, panel, service or tool is an EXTRA.

## Output contract for every proposal

Every proposal to the user has exactly these parts, in this order:

1. **Proposal** — only REQUIRED, AGREED and IMPLIED items, one per line, and **every line ends with its source in
   brackets**: `(brief)`, `(decision 2025-03-04)`, `(implied by keyset pagination)`, `(minimum for observability)`.
   A line you cannot give a source goes to Extras.
2. **⚠ Extras — your call** — one entry per extra: what it is, the value it adds, its cost (code, tests, time),
   and the words "left out unless you approve". When there are none, write `Extras: none.`
3. **❓ Domain-expected — to ask** — one entry per domain-expected omission: what a user of the domain would expect,
   why the brief may have left it out, and the question to put to whoever owns the requirements. When no one can be
   asked any more, record it as an explicit assumption where the reviewer will read it (the README or the solution
   notes), with its reason, how the design supports it and its cost to add. When there are none, write
   `Domain-expected: none.`

This shape is for the proposals **you** write. When you check somebody else's, judge its items against the sources, not
its layout: missing brackets or sections are not findings.

Judge the **item**, not its details. An item with a source carries what it needs to work (an internal table, an index)
and the small choices of carrying it out (a delay, a picture next to a name); none of them is an extra unless it gives
the user something new or costs them something. In the same way, raise as DOMAIN-EXPECTED only what would leave the
result useless or wrong for its users, not every question of detail.

The default for every extra is **out**. Do not build it, describe it as decided, or design other parts around it
until the user approves it.

## When implementing (main session or subagent)

- Build only REQUIRED, AGREED and IMPLIED items.
- If you discover a worthwhile extra mid-task, write it down as pending wherever the project tracks progress, under
  "Extras for the user to decide", and carry on without it.

## Domain-expected omissions

A guard against extras needs a counterpart. Before you class an item as a NON-GOAL or an EXTRA, ask: would a user
of this domain expect it without being told? If yes, it is DOMAIN-EXPECTED: asking does not widen the scope,
deciding it silently does. An omission settled internally as a non-goal, and recorded only where the evaluator will
not look, reads as an oversight.

## Red flags — stop and move the item to Extras

- "A real product / production system always has this."
- "It's cheap, just one more parameter / panel / badge."
- A preference question about an extra mixed in among required items.
- Any item in your proposal without a source in brackets.

## Red flags — stop and ask instead

- "It is not in the brief, so it is a non-goal" — for something any user of the domain expects.
- A non-goal recorded with no reason, or only in internal planning documents.
