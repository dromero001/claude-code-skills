---
name: session-coordination
description: Coordinate several Claude Code sessions (or other agents) working on the same machine — see who else is working and on what, claim shared resources before touching them (a repository area, a service restart, a shared file, a database migration) with claims that expire on their own, split work through a shared task board, announce actions that affect others and leave handoff notes. Use at the start of a session on a machine where other sessions or agents may be running, before restarting a shared service or editing files another session might edit, when splitting a job across parallel sessions, and before ending a session that leaves work half done.
---

# Session coordination

Two sessions that cannot see each other will eventually restart the same service twice, overwrite each other's edit
or fix the same bug in two different ways. Nothing in a single session prevents it, because each one believes it is
alone. This skill gives every session on a machine the same small shared state — **claims**, a **task board** and
**notes** — kept by `scripts/coord.py` (Python 3, standard library only) in one folder all sessions read
(`~/.claude/coordination`, or `$CLAUDE_COORD_DIR`).

## 1. On arrival: look around

1. Pick a **session name** that others will recognise and use it for every command: what you work on plus a short
   tag, e.g. `billing-refactor`, `bots-night-check`. Write it at the top of your notes for the user.
2. Run `python <this skill>/scripts/coord.py status`: active claims (who holds what, until when, why), open tasks and the last
   notes. Read the handoff and announce notes before deciding anything.
   `<this skill>` is the folder this SKILL.md was loaded from: write its full path, because commands run from the project
   folder, not from here.
3. If the environment offers tools to list and message other sessions (for example a list-agents and a
   send-message tool), list them too: the coordination folder only knows about sessions that use this skill.
4. If someone holds what your task needs, do not work around it: wait, pick another part, or ask that session or the
   user.

## 2. Claim before you touch

A claim is a promise: "I am using this; do not touch it until I release it or the claim expires".

```bash
python <this skill>/scripts/coord.py claim "repo:shop/src/billing" --by billing-refactor --minutes 45 --note "splitting InvoiceService"
python <this skill>/scripts/coord.py wait  "service:payments-worker restart" --by bots-night-check --timeout 600
python <this skill>/scripts/coord.py renew "repo:shop/src/billing" --by billing-refactor --minutes 45
python <this skill>/scripts/coord.py release "repo:shop/src/billing" --by billing-refactor
```

Exit code **0** means granted, **2** means another session holds it (the output names the holder, the expiry and
the reason). Claim:

- **Shared services and processes** before restarting, stopping or deploying them — the most expensive collisions.
- **Areas of a repository** (a module or folder) before editing, when another session may work in the same repo.
  Better still, give each session its own **git worktree** and claim only the merge to the shared branch.
- **Single shared files** that are read-modify-written (state files, configuration, a database file).
- **Migrations, releases and anything that spends money or sends messages to people.**

Name resources by kind and path so two sessions name the same thing the same way: `repo:<repo>/<path>`,
`service:<name> <action>`, `file:<absolute path>`, `db:<name> migrations`, `release:<project>`.

Claims expire (default 30 minutes) so a crashed session never blocks the others for long. **Renew** before expiry
if the work takes longer; **release** as soon as you are done — do not wait for the expiry.

**Act on the exit code, not on the text.** In a script, stop when the claim is refused —
`coord.py claim … || exit 1` — or the next command runs on a resource someone else holds, which is exactly the
collision the claim was for.

**When sessions must share one clone** (no worktrees possible), the staging area and the branch are shared too:

- stage only your own paths (`git add <your paths>`), never `git add -A`, `git add .` or `git commit -a`, which
  would sweep another session's half-written files into your commit;
- hold a short claim on the repository's git operations around each commit and push —
  `coord.py claim "git:<repo>" --by <you> --minutes 5` — then `git pull --rebase`, push, release;
- leave alone any file in `git status` that you did not write.

## 3. Split work on the board

When a job is shared between parallel sessions, put the parts on the board instead of dividing them in your head:

```bash
python <this skill>/scripts/coord.py task add "fix the flaky ExportTest" --by lead
python <this skill>/scripts/coord.py task take 3 --by worker-2          # exit 2 if someone else already took it
python <this skill>/scripts/coord.py task done 3 --by worker-2 --note "root cause: shared temp dir; fixed in 4f2a1c"
python <this skill>/scripts/coord.py task list
```

Take a task before starting it; finish it with a note that says what changed and where (the note becomes a handoff).

## 4. Announce and hand off

```bash
python <this skill>/scripts/coord.py note "restarting payments-worker at 14:05 for the config change" --by bots-night-check --kind announce
python <this skill>/scripts/coord.py note "billing split done up to InvoiceTotals; tests green; next: move PDF rendering" --by billing-refactor --kind handoff
```

- **Announce** before any action that affects other sessions (restarts, migrations, a changed shared file, a long
  CPU-heavy build), with the time.
- **Hand off** before ending a session that leaves anything half done: what is done, the evidence, what is next and
  which claims you still hold (release them or say why not).
- If you can message the other sessions directly, also message the ones affected; the note is the record.

## 5. Before leaving

1. Release every claim you hold (`status` shows them).
2. Finish or hand back your tasks (`task done … --note`, or a handoff note saying it is untouched).
3. Leave one handoff note if the work continues elsewhere.

## Rules

- Never act on a resource another session holds, even if it "looks idle": ask, wait or let the claim expire.
- Never claim more than you are about to use, nor for longer than the task needs; renew instead.
- Never edit another session's claim or task in the state files by hand; if one is clearly abandoned, it expires —
  or ask the user before clearing it.
- The coordination folder holds names, times and short notes only: no secrets, tokens or personal data.

## Red flags — you are about to collide

- "Nobody else is working on this" without having run `status`.
- Restarting a shared service, or running a migration, without a claim and an announce note.
- Two sessions editing the same files on the same checkout instead of separate worktrees.
- `git add -A` in a clone another session is also writing to.
- A script that prints "held: …" and carries on with the next command.
- Ending the session with claims still held and no handoff.
