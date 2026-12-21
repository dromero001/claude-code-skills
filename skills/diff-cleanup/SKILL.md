---
name: diff-cleanup
description: Final pass over your own branch before a commit or pull request that removes the noise code assistants tend to leave behind — narrating comments, impossible-case guards, leftover logging, type escapes, dead options — without changing behaviour. Use when the user asks to clean up, tidy or polish a diff, or before handing a branch to review.
---

# Diff cleanup

Generated code works but often carries things a careful human would not have written. This pass removes them
from **the lines your branch changed**, and nothing else.

## Steps

1. **Get the whole change**, uncommitted work included: `git diff --merge-base <base>` (`<base>...HEAD` would miss
   what is not committed yet) plus the new files in `git status --short`. Only these hunks are in scope; untouched
   code stays as it is, however tempting. Run the tests now: a suite that is already red cannot prove step 5.
2. **Read the neighbourhood** of each hunk: how does the surrounding file comment, name things, handle errors?
   The local style is the standard, not your preference.
3. **Classify every hunk** with one of:
   - **keep** — it belongs as written;
   - **trim** — it belongs, but carries noise (see the list below);
   - **revert** — it is not needed for the change at all (debug code, stray formatting, an unrelated rename).
4. **Apply the trims and reverts**, one kind of noise at a time so each edit is easy to check.
5. **Prove nothing changed:** run the tests and the linters that cover the touched files. If a trim breaks a
   test, the "noise" was behaviour: restore it.
6. **Report** in two or three sentences: how many hunks were trimmed or reverted and the main kinds of noise.

## Noise to look for

| Kind | Example | Usually |
|---|---|---|
| Comments that narrate the code | `// increment the counter` above `count++` | delete |
| Comments addressed to the reviewer or the chat | `// updated to fix the issue`, `// as requested` | delete |
| Guards for cases the types or callers already exclude | `if (user == null)` right after a non-null lookup | delete |
| `try`/`catch` that only logs and rethrows, or swallows | `catch (e) { console.log(e); throw e; }` | delete or let it propagate |
| Type escapes | `as any`, `!`, `@ts-ignore`, unchecked casts | replace with the real type, or explain why not |
| Leftover diagnostics | `print`, `console.log`, temporary flags, commented-out code | delete |
| Options nobody passes | a parameter with one caller that always sends the default | inline it |
| Nesting that early returns would flatten | `if (ok) { … long block … }` | invert and return early |
| Names that describe the implementation, not the meaning | `dataList2`, `handleStuff` | rename to the local convention |

## Do not

- Change behaviour, public signatures or error messages that callers or tests rely on.
- Reformat lines the branch did not touch.
- Remove comments that explain **why** (a constraint, a workaround with a link, a non-obvious invariant).
- Turn the pass into a refactor. Structural problems go to a review (see the `structural-review` skill), not here.
