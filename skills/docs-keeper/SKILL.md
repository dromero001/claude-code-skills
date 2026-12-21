---
name: docs-keeper
description: Keep a project's documentation true to its code, wherever it lives (the repository, Notion, Confluence, a wiki). Maps the existing documentation (READMEs and their translations, docs/, ADRs, changelog, glossary, runbooks, references, external pages) with its stale spots, then, for each change, decides whether any document is worth updating — "no documentation needed" included — proposes the exact edits and asks the user before writing anything. Use after finishing an increment, a feature, a bug fix or any change (before committing or opening a pull request), when the user asks about the documentation (is it up to date, what should be documented, where is X documented), and before a release.
---

# Docs keeper

Documentation rots one change at a time: a renamed option here, a new setting there, a fixed bug still listed under
"Known issues". Each time the cheapest moment to fix it is right after the change, while the diff is in front of you.
This skill makes that moment a habit — and keeps it honest: most changes need **no** documentation, and saying so
is as much a part of the job as writing it. **Nothing is written without the user's yes.**

## 1. Know the documentation — all of it

Documentation is not only in the repository. If the project has a `.docs-keeper.json`, it lists the
**sources**: `repo`, `notion` (root pages, databases), `confluence` (space key, root page), `google-docs`,
`wiki`, `url` — identifiers only, never tokens. If it has none and the user or the README mentions a wiki, a
Notion space or Confluence, ask whether to list it (and write the file only after a yes).

For each source outside the repository:

- **A snapshot folder** named in the config (a Notion Markdown export, a Confluence HTML export) is read by the
  script by itself.
- **Otherwise, read it through whatever connector this session has** — an MCP server or tool for Notion,
  Atlassian/Confluence, Google Drive or the wiki. Look for one among your tools. Read the listed pages (and
  their children when the config gives roots): title, headings, the text, last-edited time, URL. Write them to
  `.docs-keeper/external.json` (or a file passed with `--external`) as
  `{"entries": [{"source": "<name>", "title": "…", "url": "…", "id": "…", "last_edited": "<ISO time>", "text": "<the page as Markdown>"}]}`.
  The script treats them like repository documents: mentions, code they refer to, staleness by last-edited time.
- **No connector and no snapshot:** say so. The summary lists such a source as **NOT SEEN**; tell the user which
  sources you could not check and how to make them visible (connect the tool, or export the pages to a folder
  and add `"snapshot"`). Never present the map as complete when a source was not seen.

```bash
python <this skill>/scripts/doc_map.py <project-root>          # summary; caches .docs-keeper/doc-map.json
python <this skill>/scripts/doc_map.py <project-root> --json -  # the whole map
```

`<this skill>` is the folder this SKILL.md was loaded from: write its full path, because commands run from the project
folder, not from here.

Read the summary before judging anything: which documents exist and what each is for (from its headings), the
languages and the **language counterparts** (README ↔ LEEME, `x.md` ↔ `x.es.md`, `docs/en/` ↔ `docs/es/`), whether
there is a changelog (and whether it has an `Unreleased` section), ADRs, a glossary, runbooks. Note the problems it
reports — broken links and anchors, mentions of paths or identifiers that no longer exist, documents probably stale
(code they refer to changed after their last commit), counterparts out of step — and mention the ones that touch the
change at hand. Do not fix unrelated problems unasked; list them once at the end as an offer.

Learn the house style from the documents themselves: tone, person, heading levels, tables or lists, how options are
written, the changelog format (Keep a Changelog, dated sections), the ADR template, the glossary entry shape.

## 2. Find the change and what it touches

```bash
python <this skill>/scripts/doc_impact.py <project-root>                     # since the last checkpoint (else the last commit), working tree included
python <this skill>/scripts/doc_impact.py <project-root> --range main..HEAD  # a branch
python <this skill>/scripts/doc_impact.py <project-root> --diff change.diff --message "what the change is for"
```

It classifies each changed file — user-visible feature, behaviour change, bug fix, API / CLI / config change, new
dependency, architectural decision, new domain term, operational change, refactor/internal, test-only, docs-only —
and lists candidate documents with reasons and a confidence, or says "no documentation needed" and why. Pass
`--message` with the task or commit message when there are no commits to read: "fix", "add", "rename" change the
classification.

**The script is a first pass, not the decision.** It matches words and patterns; it cannot see what a behaviour
means. Now read **the actual diff** and **each candidate document** (and the README even when it is not a
candidate), and judge:

| The change… | Worth documenting? |
|---|---|
| adds or changes something a user, operator or caller does or sees (option, command, setting, endpoint, output, default, error message they act on) | **Yes**: where that thing is documented, in every language counterpart; changelog if kept |
| removes or renames something a document mentions | **Yes**: every mention, even when the change was "only a refactor" |
| fixes a bug | Changelog (`Fixed`) if the project keeps one; the document that described the wrong behaviour, a workaround or a known issue — **otherwise nothing** |
| adds a runtime dependency or a requirement (a version, a service, an environment variable) | **Yes**: requirements / installation / configuration |
| changes how it is deployed, migrated, monitored or run | **Yes**: runbook or operations section |
| makes an architectural decision with alternatives and consequences (new storage, new framework, a boundary) | **Propose an ADR** — only for a real decision, never for a library bump |
| introduces a word of the business that is not in the glossary | **Propose a glossary entry** — the user defines it (see `domain-glossary`) |
| refactors, renames private code, tidies, changes tests, formatting, CI internals with no visible effect | **No documentation needed** |

When in doubt, ask yourself: *would a reader of this document now be misled, or miss something they need?* If not,
the honest answer is "nothing to document".

## 3. Propose, then ask — always

Before editing **any** file (documentation, changelog, ADR, glossary, the checkpoint), show a short proposal:

```markdown
**Documentation for <change in one line>**
1. `README.md` › Usage — add `--format csv|json` after `--output` (new option in `invoicer/cli.py:12`).
   Text: "`--format csv|json` — output format (default `json`)."
2. `LEEME.md` › Uso — the same, in Spanish.
3. `CHANGELOG.md` › Unreleased › Added — "`--format` option to write invoices as CSV."
4. Confluence › ENG › "Invoicing runbook" (https://wiki.example.com/x/AbC) › Nightly run — the command line
   becomes `invoicer orders.csv --format csv`. Text: "…" (I'll update it through the Confluence tool.)
Not touched: `docs/configuration.md` (the option is not a setting), no ADR (no decision with alternatives).
Not checked: the Notion space "team-wiki" (no connector in this session, no snapshot).
```

or

```markdown
**Nothing to document for <change>**, because <it renames a private helper; no document mentions it>.
```

Then ask. Use the AskUserQuestion tool when it is available (options such as *Apply all*, *Apply some — I'll say
which*, *Change the proposal*, *Skip*), otherwise a plain question — and **stop until the user answers**. A
"nothing to document" verdict is confirmed the same way (one short question), because recording the checkpoint
writes a file too. Silence, a previous approval for another change, or "the user would obviously agree" are not a
yes. In a headless run where nobody can answer, return the proposal and edit nothing.

## 4. Apply what was approved

- **Only what was approved**, in the project's own style and language. Edit language counterparts in the same
  change, saying the same thing — a translation, not a summary.
- **Pages outside the repository** (Notion, Confluence, a wiki) are an outward-facing change: the proposal names
  the exact page (title and link) and shows the exact text before you ask. On a yes, write through the
  connector; if there is none, or it cannot write, give the user the ready-to-paste text and the page's link
  instead. Keep every document where it lives — never move or copy documentation from one system to another
  unless the user asks.
- **Every sentence traceable** to the diff or the code you read: names, defaults, values and behaviour copied from
  the code, not remembered or inferred. If you cannot point to the line that makes a sentence true, leave the
  sentence out or ask.
- **Changelog:** an entry under `Unreleased` (create the section if the format has one), in the right group
  (`Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`), written for users, not as a commit message.
- **ADR:** only for a decision that was actually made, with its context, the alternatives and consequences you can
  source; if the decision's reasons are not known, ask instead of writing them. Never edit an accepted ADR except to
  mark it superseded.
- **Glossary:** only real domain words, with the meaning the user gave.
- Do not touch history: dated progress reports, prompt logs, released changelog sections, measured results.
- Then check: run `doc_map.py` again (no new broken links or missing mentions), and show the diff of the documents.

## 5. Record the checkpoint

```bash
python <this skill>/scripts/doc_impact.py <project-root> --record-checkpoint   # after the documentation is committed (or settled)
```

It stores the commit in `.docs-keeper/checkpoint.json`, so the next run starts from there. Record it after the
change and its documentation are committed; if the user commits later, record it then.

## Red flags

- Editing a document before the user said yes.
- Documenting what the code "probably" does, a default you did not read, or behaviour from the commit message alone.
- A changelog entry, ADR or README paragraph for an internal refactor or a test — that is noise, and noise teaches
  readers to skip the docs.
- Updating `README.md` and forgetting `LEEME.md` (or the other way round).
- Writing to Notion, Confluence or any external page without showing the exact text and getting a yes; or
  moving a page from the wiki into the repository (or back) because it seemed tidier.
- Saying "the documentation is up to date" when a listed source was not seen.
- Taking `doc_impact.py`'s list as the answer without reading the diff and the documents.
- "Fixing" unrelated documentation problems in the same edit without being asked.
