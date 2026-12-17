---
name: task-plan
description: Turn an agreed piece of work into a written plan of small, independently verifiable tasks before implementing it. Use for any change that touches more than a couple of files or will take more than one session, after the requirements are clear (see clarify-first) and before writing code.
---

# Task plan

A plan written down survives a dropped session, lets work be split between people or agents, and makes it obvious when
something was skipped. It is a list of tasks, not an essay.

## Where it lives

One Markdown file per plan in the project's plans folder (`docs/plans/` unless the project already uses another place),
named `<YYYY-MM-DD>-<short-slug>.md`. Commit it before the first task starts.

## Shape

```markdown
# <Plan title>

**Goal:** <one sentence: what is true when the plan is done>
**Source:** <the requirement, issue or decision it implements>
**Out of scope:** <what this plan deliberately does not do>

## Tasks

### 1. <imperative title>
- **Change:** <files or modules touched, and what changes in them>
- **Tests first:** <the behaviours to test, one per line>
- **Done when:** <the command to run and the result that proves it>
- **Depends on:** <task numbers, or "none">

### 2. …
```

## Rules for good tasks

- **Small:** each task fits in one sitting and one commit, and leaves the build green.
- **Verifiable:** "Done when" names a command and its expected result, not a feeling ("works", "is clean").
- **Ordered by dependency:** a task never relies on one that comes after it. Tasks with no dependency between them are
  marked so, because they can run in parallel.
- **Traceable:** every task serves the goal; a task you cannot tie to the source is an extra for the user to decide.
- **Honest about unknowns:** a task whose approach is unclear starts with a short spike ("find out whether the API
  allows batching; record the answer") instead of pretending to know.

## While executing

- Work the tasks in order; tick each one in the plan in the same commit that completes it.
- If reality contradicts the plan (a task is bigger, a dependency was missed, an approach fails), stop, update the plan
  and tell the user before continuing. The plan is a living document, never a fiction.
- When the plan is done, add a closing line: the date, what shipped and anything deferred, with where it is recorded.
