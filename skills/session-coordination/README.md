# session-coordination

**Several Claude Code sessions on one machine, without stepping on each other.** Each session believes it is alone;
this skill gives them a small shared state — claims, a task board and notes — and the habits to use it: look around
on arrival, claim before touching, announce before disruptive actions, hand off before leaving.

> 🇪🇸 Resumen en español al final.

```mermaid
sequenceDiagram
    participant A as Session A (billing-refactor)
    participant C as coord.py<br/>(~/.claude/coordination)
    participant B as Session B (bots-night-check)
    A->>C: status
    A->>C: claim repo:shop/src/billing (45 min)
    C-->>A: granted
    B->>C: claim repo:shop/src/billing
    C-->>B: held by billing-refactor until 14:40 — "splitting InvoiceService"
    B->>C: task take 3 (another part)
    A->>C: note --kind handoff "billing split done; next: PDF rendering"
    A->>C: release repo:shop/src/billing
```

## Why

Collisions between sessions are rare, silent and expensive: a service restarted twice in the middle of a job, an edit
overwritten by another session's write, the same bug fixed twice in two different ways, a migration run while another
session was still reading the schema. They happen most on machines where agents run for hours next to each other —
exactly where nobody is watching.

## What you get

| Piece | What it does |
|---|---|
| **Claims** | "I am using this until HH:MM, because …" on any named resource — a repository area, a service restart, a shared file, migrations. Exclusive, with an expiry so a crashed session never blocks the others for long; renew and release. |
| **Wait** | Claim as soon as a resource is free, with a timeout (`wait`). |
| **Task board** | Split a job between parallel sessions: add, take (only one session gets a task), done with a result note. |
| **Notes** | `announce` before disruptive actions, `handoff` before leaving, `info` for the rest; filtered by age and kind. |
| **The habits** (`SKILL.md`) | When to look, what to claim and how to name it, worktrees instead of shared checkouts, what to do before leaving, and the red flags. |

## The script

`scripts/coord.py` — Python 3, **standard library only**, Windows/macOS/Linux. State in `~/.claude/coordination`
(or `$CLAUDE_COORD_DIR`, or `--dir`): `state.json` for claims and tasks, `notes.jsonl` for notes. Every
read-modify-write happens under an exclusive lock file (`O_CREAT|O_EXCL`), and a lock left by a killed process is
broken after 10 seconds.

```console
$ python scripts/coord.py claim "service:payments-worker restart" --by bots-night-check --minutes 10 --note "config change"
granted: service:payments-worker restart to bots-night-check until 14:15:02

$ python scripts/coord.py claim "service:payments-worker restart" --by billing-refactor
held: service:payments-worker restart by bots-night-check until 14:15:02 (config change)
$ echo $?
2

$ python scripts/coord.py status
claims:
  service:payments-worker restart — bots-night-check until 14:15:02 (config change)
open tasks:
  #3 [taken worker-2] fix the flaky ExportTest
recent notes:
  14:04:11 bots-night-check [announce] restarting payments-worker at 14:05 for the config change
```

| Command | Effect | Exit |
|---|---|---|
| `claim RES --by NAME [--minutes 30] [--note …]` | take or renew | 0 granted · 2 held |
| `renew RES --by NAME [--minutes 30]` | extend your claim | 0 · 2 |
| `wait RES --by NAME [--timeout 600]` | claim when free | 0 · 2 on timeout |
| `release RES --by NAME` | give it back | 0 · 1 if not yours |
| `task add TEXT` · `take ID` · `done ID --note …` · `list` | shared board | 0 · 2 if taken |
| `note TEXT --by NAME --kind announce\|handoff\|info` | record | 0 |
| `notes [--since MIN] [--kind K]` · `status` | read | 0 |

Resource names are free text; the skill suggests `repo:<repo>/<path>`, `service:<name> <action>`,
`file:<absolute path>`, `db:<name> migrations` and `release:<project>` so that two sessions name the same thing the
same way.

### Tested

`scripts/test_coord.py` (14 tests, `python -m unittest -v`): exclusive claims, renewal keeps the start time, expiry
frees the resource, only the holder releases, `wait` succeeds when the holder releases and gives up at the timeout,
**eight processes racing for the same claim get exactly one winner** (repeated runs), a stale lock from a dead
session is broken, tasks can be taken by one session only, finishing a task leaves a handoff note, notes filter by
age and kind, and the command-line exit codes.

## With direct messaging

Some environments let a session list and message other sessions. The skill uses both: the coordination folder is
the shared record (it also covers sessions started later, and agents without messaging), and messages reach the
affected session at once. The skill tells the agent to list peers on arrival and to message the ones an announce
note affects.

## Limits

- It only coordinates sessions that use it; the skill tells each session to look for others by every means the
  environment offers.
- One machine (or a folder every session can reach). It is not a distributed lock service.
- Claims are cooperative: they stop well-behaved agents, not a process that ignores them.

---

### 🇪🇸 En español

**session-coordination** sirve para que varias sesiones de Claude Code (u otros agentes) que trabajan en el mismo
equipo no se pisen. Comparten reservas con caducidad sobre recursos (una zona del repositorio, el reinicio de un
servicio, un fichero compartido, las migraciones), un tablero de tareas en el que cada tarea la coge una sola sesión,
y notas para avisar antes de algo que afecta a otras sesiones y para traspasar el trabajo al terminar. El script
`coord.py` solo usa Python estándar, funciona en Windows, Mac y Linux, y garantiza que de varias sesiones que piden lo
mismo a la vez solo una lo consigue (probado con 8 procesos compitiendo).
