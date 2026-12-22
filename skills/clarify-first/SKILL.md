---
name: clarify-first
description: Interview the user until every open point of a task, plan or idea is settled, asking instead of assuming. Use before starting any non-trivial piece of work, when the request leaves room for interpretation, when the user says "ask me", "question me", "don't assume", "grill me" or wants to stress-test a plan, and whenever a new doubt appears in the middle of the work.
---

# Clarify first

## Rule

**Nothing is assumed.** Every point the work depends on ends up in one of three states, and only these:

| State | Means | How it gets there |
|---|---|---|
| **Fact** | Verified, with its source | You looked it up: files, code, documentation, tools, data. Record where (`config/app.yaml:12`, "the API answered 404") |
| **Decision** | The user said so | You asked and the user answered. Record the answer in their words |
| **Open** | Not settled yet | Everything else. An open point blocks the work that depends on it |

A guess, a "usually", a default you find reasonable or something you remember from another project is **Open**,
not Fact. If a lookup gives an ambiguous or surprising result, the point stays Open and becomes a question.

## 1. Build the list of open points

Before asking anything, go through the task and write down every point the result depends on. Check at least:

- **Goal:** what problem it solves, for whom, how the user will know it worked.
- **Scope:** what is in, what is explicitly out, what "done" means.
- **Inputs and data:** where they come from, their format, volume, quality, edge cases (empty, duplicated, wrong).
- **Behaviour:** the main flow, each alternative flow, every error and what the user should see when it happens.
- **Constraints:** technology, deadlines, budget, permissions, privacy, compatibility, what must not change.
- **Integration:** what it touches, who else uses it, what could break.
- **Delivery:** where it runs, how it is tested, documented and handed over.

Then read the request once more, word by word, for a second ordinary meaning: a period, a quantity, "all", "new". Two
readings that give different results are an Open point, even when one of them seems the natural one.

Resolve every point you can by looking it up and mark it **Fact** with its source. What remains is the question list,
once you have taken out what is not the user's to settle: a question belongs there only if they could answer it without
reading the code **and** two answers would give them something visibly different. How it is built inside is yours. Code or
data that you were not given is a limitation to mention once, not a question.

## 2. Ask, one question at a time

- One question per message, so each answer can change the next question. Order them so the ones that settle many
  others come first.
- Give each question its context: why it matters and what depends on it.
- Offer your **recommended answer** with its reason, and the realistic alternatives. The user can accept,
  pick another or answer something else.
- Ask about one thing only. If a question needs "and", split it.
- Never answer a question for the user, never treat silence or a vague reply as a yes, and never move on with a
  provisional assumption "to be confirmed later". A vague answer gets a follow-up question.
- If the user hands the choice back ("you decide", "whatever is best"), that is an answer: take your recommended
  option, record it as a **Decision** delegated by the user with its reason, and show it in the summary. It covers
  that point only, not the ones still Open.
- After each answer, update the list: the point becomes a **Decision**, and new points it raises are added as **Open**.

Keep going until there are no Open points left, however many questions that takes. Do not stop early to save the
user's time: an unasked question costs more later.

## 3. Confirm before acting

When the list has no Open points, show the summary:

- **Decisions:** each one in a line, in the user's words.
- **Facts:** each one with its source.
- **Out of scope:** what was explicitly left out.

Ask the user to confirm it. Do not start the work until they do. If they correct something, update it and show the
summary again.

## 4. While working

If anything new comes up that the summary does not settle — an unexpected result, a second way to read a decision,
a missing detail — stop that part of the work and ask, with the same rules. Do not pick the option that looks most
likely and carry on. Record the answer as a new Decision so it is not asked twice.

## When nobody can answer

In a subagent or an unattended run, do the lookups, then return the summary so far and the Open points as questions,
each with its recommended answer and what it blocks. Do only the work that no Open point affects.

## Red flags — you are assuming

- "Probably they want…", "I'll go with the usual…", "It's obvious that…"
- "I'll mention the assumption at the end."
- "This question is too small to bother them with."
- A default value chosen without the user's word or a source that states it.
- Starting to build while a point is still Open.

Each of these means: stop, turn it into a question, and ask.
