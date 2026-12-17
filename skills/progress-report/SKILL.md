---
name: progress-report
description: Keep a daily progress report in the repository so that a dropped session, another person or another agent can pick the work up exactly where it stopped. Use when starting or resuming a working session, after finishing each task, before stopping for the day, and whenever a session might end unexpectedly.
---

# Progress report

Memory inside a session is lost when the session ends. Anything the next session needs — what was done, what is half
done, what was decided, what is blocked — must be in a file in the repository, committed.

## Where it lives

One file per working day in the project's progress folder (`docs/progress/` unless the project already uses another
place), named `<YYYY-MM-DD>.md`, or one per plan if the project prefers. Append to it during the day; never rewrite
earlier entries.

## When to write

- **At the start of a session:** read the latest report first, then add a line saying where you are picking up.
- **After each task:** add its entry before moving to the next task, in the same commit as the task's work.
- **Before stopping:** add the "Next" section even if the work is mid-task.
- **Before anything that might end the session** (a long build, a restart, a risky command): bring the report up to
  date first.

## Entry shape

```markdown
## <HH:MM> — <task or plan step>
- **Done:** <what changed, with the commit>
- **Evidence:** <the command run and the relevant result: tests, build, manual check>
- **Decisions:** <what was decided and by whom, with the source>
- **Open / blocked:** <what is unfinished or waiting, and on what>
- **Extras for the user to decide:** <ideas left out of scope, if any>
```

And at the end of the day:

```markdown
## Next
1. <the exact next step, specific enough to start without re-reading the whole history>
```

## Rules

- **Facts, not intentions:** "added the retry with a 3-attempt limit (abc123)", not "working on retries".
- **Evidence or it did not happen:** a task without a check run is reported as unverified, not done.
- **Half-done work is stated as half-done**, with what is left and how to continue.
- **Commit and push the report with the work** if the project pushes as it goes; an unpushed report is lost with the
  machine.
