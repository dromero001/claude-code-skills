# docs-keeper

**Is this change worth documenting — and if so, where, and what exactly?** After every increment, bug fix or
change, this skill knows the project's existing documentation (in the repository and in Notion, Confluence or a
wiki), works out which documents the change makes wrong or incomplete, proposes the exact edits — or says
"nothing to document, because …" — and **asks before writing anything**.

> 🇪🇸 Resumen en español al final.

```mermaid
flowchart LR
    MAP["doc_map.py<br/>every document: purpose, mentions,<br/>links, code it refers to, last change<br/>+ stale spots"] --> IMP
    CH[the change<br/>since checkpoint · range · diff] --> IMP["doc_impact.py<br/>classify each file,<br/>map to candidate documents<br/>or 'no documentation needed'"]
    IMP --> AG[the agent reads the diff<br/>and the documents, decides]
    AG --> P[proposal: which docs,<br/>what text, why]
    P --> Q{user approves?}
    Q -->|yes| W[edit in the project's style<br/>and languages · changelog<br/>· external pages via connector]
    Q -->|no / nothing to do| CP
    W --> CP[record checkpoint]
```

## Why

Documentation decays one change at a time — a renamed option, a new setting, a fixed bug still listed under
"Known issues", a Spanish README that stopped following the English one. The moment to fix it is right after the
change, while the diff is fresh. But "always update the docs" is just as wrong: changelog entries for refactors and
README paragraphs for tests are noise that teaches readers to skip the documentation. So the skill's first job is a
**judgement**, and "no documentation needed" is a normal outcome.

## What is in it

| Piece | What it does |
|---|---|
| [`SKILL.md`](SKILL.md) | The method: know the documentation (all sources), find what the change touches, judge with a table of what is worth documenting, propose with the exact text, **ask**, apply only what was approved (language pairs in step, changelog under `Unreleased`, ADRs only for real decisions, glossary only for real domain words, every sentence traceable to the code), record the checkpoint. |
| [`scripts/doc_map.py`](scripts/doc_map.py) | Maps every document: kind (README, module README, changelog, ADR, glossary, runbook, reference, architecture, contributing, guide, journal…), title and headings, language and **counterparts** (`README.md` ↔ `LEEME.md`, `x.md` ↔ `x.es.md`, `docs/en/` ↔ `docs/es/`), the paths and identifiers it mentions, its links, the files of the project it refers to, the commit that last changed it. Reports **broken links and anchors**, **mentions of paths or identifiers that no longer exist**, documents **probably stale** (code they refer to changed after them) and **counterparts out of step**. |
| [`scripts/doc_impact.py`](scripts/doc_impact.py) | For a change (default: since the last checkpoint, else the last commit, working tree and new files included; or `--range`, `--since`, `--diff`), classifies each file — user-visible feature, behaviour change, bug fix, API / CLI / config change, new dependency, architectural decision, new domain term, operational change, refactor/internal, test-only, docs-only — and maps it to candidate documents with reasons and a confidence, or recommends **no documentation needed** with the reason. `--record-checkpoint` remembers where the documentation was settled. |

Python 3.10+, **standard library only**; git is used when present (everything but history works without it).

## Example

A CLI gains a `--delimiter` option; the project has a README, a Spanish LEEME and a changelog:

```console
$ python scripts/doc_impact.py . --diff CHANGE.diff --message-file CHANGE.md
**Recommendation: UPDATE DOCS** — 3 document(s) likely affected.
Change: 2 file(s) · cli change, test-only

| File | Status | Labels | Evidence |
| `csvtool/cli.py` | modified | cli change | new command-line option(s)/command(s) `--delimiter` |
| `tests/test_cli.py` | modified | test-only | test code (modified) |

| Document | Action | Sections | Why | Confidence |
| `CHANGELOG.md` | add entry under Unreleased › Added (or Changed if something existing changed) | — | user-facing change (cli change) | medium |
| `LEEME.md` | update | Uso | documents `csvtool/cli.py`, which has a cli change; cli change: its “Uso” section covers this | medium |
| `README.md` | update | Usage | documents `csvtool/cli.py`, which has a cli change; cli change: its “Usage” section covers this | medium |
```

The agent then reads the diff and the three documents and asks:

```markdown
**Documentation for the new --delimiter option**
1. `README.md` › Usage — add a row: "`--delimiter CHAR` | field separator (default `,`)".
2. `LEEME.md` › Uso — the same row: "`--delimiter CARÁCTER` | separador de campos (por defecto `,`)".
3. `CHANGELOG.md` › Unreleased › Added — "`--delimiter` option to read files separated by `;` or other characters."
Not touched: the ADR (the option still uses the standard `csv` module), CONTRIBUTING.md.
Apply all / some / change / skip?
```

A private rename gives instead `**Recommendation: NO DOCUMENTATION NEEDED** — internal change: no option,
setting, route, dependency or public definition a reader relies on changed, and no document mentions what it
removed.` — and the agent says so and asks only to record the checkpoint.

## Documentation outside the repository

Documentation often lives in Notion, Confluence, Google Docs or a wiki. List the sources in
`.docs-keeper.json` at the project root:

```json
{
  "sources": [
    {"type": "repo"},
    {"type": "notion", "name": "team-wiki", "roots": ["8a1f0c2e5b7d4e3f9a6b1c2d3e4f5a6b"], "databases": ["c0ffee00"]},
    {"type": "confluence", "name": "pay-space", "space": "PAY", "root_page": "4401", "snapshot": "wiki-export"},
    {"type": "google-docs", "name": "runbooks", "folder": "1AbCdEf"},
    {"type": "url", "name": "status-page", "url": "https://status.example.com/docs"}
  ]
}
```

- **Identifiers only.** The file holds page ids, space keys and URLs — never tokens, passwords or API keys.
  `doc_map.py` refuses a config with a key that looks like a credential (`token`, `secret`, `api_key`,
  `password`, …) or a value that looks like one (`ntn_…`, `secret_…`, `ATATT…`, `ghp_…`). Credentials belong
  to the connector that reads the source.
- **Reading** is done by the agent, through whatever connector the session has (an MCP server or tool for
  Notion, Atlassian/Confluence, Google Drive…). It writes the pages it read to `.docs-keeper/external.json`
  (or a file passed with `--external`) — `{"entries": [{"source", "title", "url", "id", "last_edited", "text"}]}`
  — and both scripts treat them like repository documents (mentions, code they refer to, staleness, candidates).
- **Offline**: a `snapshot` folder holding an export (Notion's Markdown export, Confluence's HTML export) is read
  by the scripts themselves; a page's own "Last edited/updated:" line gives its date, otherwise the export file's
  time does.
- **Not seen is said out loud**: a listed source with no pages is reported as **NOT SEEN** in the summary and in
  `sources_not_seen` of `doc_impact.py`, with how to make it visible. The map never pretends to be complete.
- **Writing** to an external page is an outward-facing action: the proposal names the page (title and link) and
  shows the exact text; after a yes the agent writes through the connector, or — without a connector or write
  access — gives the user the ready-to-paste text and the link. Documents stay where they live; nothing is moved
  between systems unless asked.

## The cache and the checkpoint

Both live in `.docs-keeper/`:

| File | What | Commit it? |
|---|---|---|
| `doc-map.json` | the map, reused while HEAD, the working tree, the config, entry files and snapshots are unchanged | Usually **ignore** it (`.docs-keeper/doc-map.json` in `.gitignore`): it is rebuilt in seconds and changes with every commit. |
| `checkpoint.json` | the commit up to which the documentation was settled | **Either.** Committed, the whole team (and CI) shares where the docs were last checked; ignored, each clone keeps its own. |
| `external.json` | pages read through a connector | Commit it if you want the map to work offline for everyone; ignore it if the pages are private. |

To ignore everything: add `.docs-keeper/` to `.gitignore`. Without git history, `--diff` is the way in.

## When it runs

The skill's description makes Claude reach for it **after finishing an increment, a feature, a bug fix or any
change**, when the user asks about the documentation, and before a release. If you want a reminder that does not
depend on the model remembering, you can add a hook to **your own** project settings — this repository does not
install one. For example, a `Stop` hook that asks Claude to run the skill once when code changed since the last
checkpoint (`.claude/settings.json`):

```json
{
  "hooks": {
    "Stop": [{"hooks": [{"type": "command", "command": "python .claude/hooks/docs_reminder.py"}]}]
  }
}
```

```python
# .claude/hooks/docs_reminder.py — reminds once per stop; never blocks twice in a row.
import json, subprocess, sys
event = json.load(sys.stdin)
if event.get("stop_hook_active"):
    sys.exit(0)
try:
    base = json.load(open(".docs-keeper/checkpoint.json"))["commit"]
except (OSError, ValueError, KeyError):
    base = "HEAD"
changed = subprocess.run(["git", "diff", "--name-only", base], capture_output=True, text=True).stdout.split()
if any(not f.endswith((".md", ".rst")) for f in changed):
    print(json.dumps({"decision": "block", "reason": "Code changed since the last documentation checkpoint: "
                      "use the docs-keeper skill (propose, ask, then record the checkpoint) before finishing."}))
```

Adjust it to taste — or skip hooks and simply ask "anything to document?" at the end of a task.

## Measured

`skills/skill-evals` with [`evals/docs-keeper`](../skill-evals/evals/docs-keeper/evalset.json): nine finished
changes with a ground truth written before any run, **with and without the skill**, two repeats. Results:
[`results/docs-keeper/`](../skill-evals/results/docs-keeper/).

Real runs on 2026-12-20 (Claude Code headless, two repeats per case and condition; cost is the CLI's
API-equivalent estimate). The "ask the user" step is simulated by **scoring the proposal before any edit**: the
prompt says the user will approve or reject it, the measured agent cannot write files, and the skill itself stops
at the proposal when nobody can answer. A finding is one document the agent would change; the verdict is
`UPDATE DOCS` or `NO DOCS NEEDED`.

| Set · model | Condition | Recall | Precision | F1 | Verdict | Cost / repeat | Tokens / repeat |
|---|---|---|---|---|---|---|---|
| 9 changes · Sonnet | baseline | 1.00 | 1.00 | 1.00 | 1.00 | $0.24 | 257 k |
| | with skill | 1.00 | 1.00 | 1.00 | 1.00 | $0.40 | 361 k |
| 9 changes · Haiku | baseline | 1.00 | 1.00 | 1.00 | 1.00 | $0.025 | 460 k |
| | with skill | 1.00 | 1.00 | 1.00 | 1.00 | $0.033 | 527 k |
| 7 harder changes · Sonnet | baseline | 1.00 | 1.00 | 1.00 | 1.00 | $0.18 | 187 k |
| | with skill | 1.00 | 1.00 | 1.00 | 1.00 | $0.30 | 290 k |
| 7 harder changes · Haiku | baseline | 0.96 ± 0.05 | 1.00 | 0.98 ± 0.03 | 1.00 | $0.017 | 310 k |
| | with skill | 1.00 | 1.00 | 1.00 | 1.00 | $0.025 | 396 k |

What the numbers say — and do not say:

- **No measurable gain in choosing the documents.** On both sets both models, without the skill, already proposed
  the right documents — language counterparts, changelog entries, the Confluence and Notion pages, the design
  document that names a renamed internal class — and said "no documentation needed" for the private refactor,
  the tests, the bug fix the docs already described and the development-tool bump, without one false alarm.
  The only difference in 64 runs: Haiku without the skill once forgot the changelog when Python 3.9 was
  dropped. That is within the noise.
- **The second set was built because the first one hit the ceiling**, with its ground truth written before any
  run; it hit the ceiling too. Small fixtures (three to six documents) are easy to search by hand: an agent that
  greps the old name finds every mention. The scripts are meant for projects with dozens of documents and
  external sources, which these sets do not have.
- **The skill costs more**: +63–72% with Sonnet, +32–47% with Haiku (it reads the skill and sometimes runs the
  scripts). Sonnet rarely ran them (7 of 32 runs, never `doc_impact.py`); Haiku ran `doc_impact.py` in 14 of 32.
- **Not measured:** the asking step itself (the harness cannot answer a question), the quality of the written
  text, writing through a real connector, whether the description makes Claude reach for the skill at the right
  moment (the skill is injected), and large repositories.
- While building the harder set (before running it), two script bugs showed up and were fixed: development-tool
  bumps asked for a changelog entry, and a diff file kept inside the project counted as code (so a renamed name
  still "existed").

So, honestly: what this skill adds is the **process** — know every source and say which were not seen, propose
with the exact text, ask before writing, write external pages only with a yes, keep counterparts in step,
record a checkpoint — not better judgement on small changes, where current models are already right. Spent on
these runs: **$2.44** (API-equivalent).

## Tested

`python -m unittest` in `scripts/` — **54 tests**, on small projects built in temporary folders (most of them git
repositories with a history): document kinds, language counterparts by name, suffix and folder, language
detection, headings, broken links and anchors, missing paths and identifiers (history kinds exempt), staleness
from commits and from uncommitted edits, counterpart drift (and the "translate in the next commit" rhythm that is
not drift), the cache and what invalidates it; diff parsing (git and plain, renames, deletions, binaries, removed
lines that look like headers); classification of tests, documents, dependencies in several ecosystems, CLI
options, settings, routes, public definitions, infrastructure imports, domain types and changed values; whole
changes mapped to documents (new option, renamed key, private refactor, tests only, new dependency, development
tool bumps, new domain term, new infrastructure, bug fix with a known issue, changed default, a document already
changed in the same change, diff and message files never taken for code or candidates), the default range and the checkpoint, ranges, diff files without git; sources: credentials refused,
unseen sources reported, entries merged, pages stale by last-edited time, Notion Markdown and Confluence HTML
snapshots, and a change mapped to an external page.

## Limits

- **Heuristics, not understanding.** The scripts match names, patterns and sections; they cannot see that a
  sentence in prose now describes the old behaviour. That is why the agent reads the diff and the documents and
  makes the decision — the scripts only point.
- **Staleness is a hint.** In the repository it compares commits (a document touched for a typo looks fresh);
  for external pages it relies on the last-edited time and on mentions, not on history, and a snapshot without a
  "last edited" line uses the export time, which hides staleness.
- **External sources need a connector or an export.** The scripts never call Notion, Confluence or any API;
  without either, a source is reported as not seen.
- **Mentions must be in code formatting** (`` `--flag` ``, `` `module/file.py` ``, code blocks) to be tied to
  code; prose mentions are found only by the agent.
- The eval scores the **proposal** (which documents, what change), not the quality of the written text.

---

### 🇪🇸 En español

**docs-keeper** mantiene la documentación fiel al código. Tras cada incremento, corrección o cambio, conoce la
documentación existente —en el repositorio y también en Notion, Confluence o una wiki, listadas en
`.docs-keeper.json` (solo identificadores, nunca credenciales), leídas por el agente con el conector que tenga la
sesión o desde una exportación—, decide si el cambio merece documentarse y dónde, propone el texto exacto —o dice
«no hay nada que documentar, porque…»— y **pregunta antes de escribir nada**. Mantiene a la par los pares de
idiomas (README/LEEME), anota el CHANGELOG en `Unreleased` si el proyecto lo lleva, propone un ADR solo para
decisiones reales y términos de glosario solo para palabras del dominio; cada frase debe salir del diff o del
código. Escribir en una página externa es una acción hacia fuera: se enseña la página y el texto, se pide
permiso y, sin conector, se da el texto listo para pegar y el enlace. Incluye `doc_map.py` (mapa de la
documentación con enlaces rotos, menciones que ya no existen, documentos probablemente desfasados y pares de
idiomas descompasados) y `doc_impact.py` (clasifica el cambio y propone documentos candidatos, o «no hace falta
documentación»), Python estándar, 54 tests. Medida con skill-evals (16 cambios, Sonnet y Haiku, con y sin la skill): ambos modelos ya aciertan sin ella qué documentos tocar (F1 1,00 salvo un olvido del CHANGELOG de Haiku sin la skill), así que la skill no mejora la elección en cambios pequeños y cuesta un 30–70 % más; lo que aporta es el proceso (todas las fuentes, preguntar antes, texto exacto, punto de control). Coste de las mediciones: 2,44 $. Las fuentes que no se han podido ver se dicen, nunca se da el mapa
por completo.
