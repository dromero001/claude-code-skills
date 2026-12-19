# project-knowledge

**An MCP server that gives Claude Code — or any MCP client — a project's own knowledge: its architecture decisions,
design, domain vocabulary, working rules and history, each answer cited as `path:lines`.** Python standard library
only: `python server.py --root <project>` and nothing to install.

> 🇪🇸 Resumen en español al final.

## Why

A coding agent follows the decisions it can find. The ones it cannot find, it re-decides — usually differently. The
agent that adds a message queue has not read ADR-0005, which says events leave a module only through the outbox; the
one that names a class `ClientRepository` has not seen the glossary entry that says *customer*, and why; the one that
builds on ADR-0002 does not know it was superseded two months ago.

Reading every document at the start of every session does not scale, and `grep` finds words, not decisions. This
server indexes the documents a project already writes for people and answers the questions an agent should ask
before it designs, names or changes something:

- *Has this been decided?* — `search_knowledge`, `get_decision`, `list_decisions`
- *What do we call this?* — `define_term`, `check_terms`
- *What are the rules here?* — `project_rules`
- *What changed?* — `what_changed`

Every answer carries `path:start-end` citations, so the agent can quote its source and a reviewer can check it. A
superseded decision is labelled as such wherever it appears.

## How it works

```mermaid
flowchart LR
    subgraph Project["Project root"]
        ADR["docs/adr/*.md"]
        DES["docs/**, DESIGN.md,<br/>ARCHITECTURE.md, READMEs"]
        GLO["GLOSSARY.md"]
        RUL["CLAUDE.md, .claude/rules,<br/>AGENTS.md, CONTRIBUTING"]
        CHG["CHANGELOG.md"]
    end
    subgraph Server["server.py (stdio)"]
        SCAN["scan: stat only,<br/>re-parse changed files"]
        PARSE["parsers: ADR, glossary,<br/>changelog, rules"]
        CHUNK["chunks by heading<br/>with line ranges"]
        BM25["BM25 + phrase and heading boosts<br/>EN/ES tokenizer and stemmer"]
        EMB["optional embeddings<br/>re-ranking"]
        TOOLS["7 read-only tools"]
    end
    Project --> SCAN --> PARSE --> TOOLS
    SCAN --> CHUNK --> BM25 -.-> EMB -.-> TOOLS
    BM25 --> TOOLS
    TOOLS <-->|"JSON-RPC 2.0<br/>one message per line"| CLIENT["Claude Code<br/>or any MCP client"]
```

On every tool call the server stats the knowledge files (no reads), re-parses only those whose modification time or
size changed, and rebuilds the index only if something changed. There is no background watcher and no cache on disk:
an idle server costs nothing, and an edited ADR is searchable on the next call.

## Tools

All seven are read-only (`readOnlyHint: true`), take strict JSON Schemas (`additionalProperties: false`) and return
text for the model plus the same data as `structuredContent`.

| Tool | Arguments | Returns |
|---|---|---|
| `search_knowledge` | `query`, `k` (1–20, default 5), `kinds` (`decision`, `glossary`, `changelog`, `rules`, `readme`, `design`) | The best passages, each with kind, citation, heading path, score and text; decisions labelled with their id and status |
| `get_decision` | `id`: a number (`7`, `0007`, `ADR-7`), a file name or words from the title | The whole ADR: status (normalised and as written), date, context, decision, consequences, *supersedes* / *superseded by* — both directions, even when only one file says so |
| `list_decisions` | `status` (optional: `proposed`, `accepted`, `rejected`, `deprecated`, `superseded`, `unknown`) | Id, status, date, title and citation of each ADR |
| `define_term` | `term` | The glossary entry (means, not, avoid, in the code, decided); for an avoided word, the agreed term instead; for an unknown word, related entries and a reminder not to invent a meaning |
| `check_terms` | `text` (a draft: identifiers, prose, a commit message) | Each avoided word with its line, the term to use and the entry it comes from; `ClientRepository` counts as *client* |
| `project_rules` | `path` (optional) | Every rule (list item, paragraph or code block) of CLAUDE.md files, `.claude/rules`, AGENTS.md and CONTRIBUTING, project-wide first; with `path`, only the rules that apply to that file |
| `what_changed` | `since` (optional: a version, an ISO date or `unreleased`) | The changelog sections after that point; by default the unreleased changes and the latest release |

The descriptions tell the agent *when* to use each tool ("before designing, choosing a library or pattern, naming
something…"), which is what makes it reach for them unprompted. The server also sends short usage `instructions` at
connection time.

## Example session

The tests' fixture project, [`tests/fixtures/corner-shop`](tests/fixtures/corner-shop) — a small web shop with six
ADRs (one superseded, one in Spanish, one in MADR format), a design document, a glossary, rules and a changelog —
through the protocol test client:

```console
$ python client.py --root tests/fixtures/corner-shop search_knowledge '{"query": "can an event be lost", "k": 3}' ...
# connected: protocol 2026-07-28, server project-knowledge 1.0.0

$ search_knowledge {"query": "can an event be lost", "k": 3}
3 passage(s) for "can an event be lost" (BM25, 14 knowledge files):

1. [ADR-0005 · accepted] docs/adr/0005-transactional-outbox.md:17-20 — 5. Publish domain events through a transactional outbox > Consequences  (score 8.6)
## Consequences

- No event is lost: if the transaction commits, the event will be published.
- Events can arrive twice and a few seconds late.

2. [ADR-0002 · superseded by ADR-0005] docs/adr/0002-publish-events-to-kafka.md:15-18 — 2. Publish domain events directly to Kafka > Consequences  (score 8.268)
## Consequences

- Simple to build: one call after the commit.
- If the process dies between the commit and the publish, the event is lost.

3. [ADR-0005 · accepted] docs/adr/0005-transactional-outbox.md:12-15 — 5. Publish domain events through a transactional outbox > Decision  (score 2.609)
…

$ get_decision {"id": "2"}
ADR-0002 · Publish domain events directly to Kafka
Status: superseded by ADR-0005 · Date: 2026-09-10 · docs/adr/0002-publish-events-to-kafka.md:1-18
Superseded by: ADR-0005 (Publish domain events through a transactional outbox)
This decision is no longer in force: read the one that supersedes it.

# 2. Publish domain events directly to Kafka
…

$ define_term {"term": "parcel"}
"parcel" is a word the glossary avoids. The agreed term is "Shipment".

Shipment (Delivery) — docs/GLOSSARY.md:30-36
Means: The parcels that carry one order, or part of it, from the shop to the customer with one courier and one tracking number.
Not: An *order* can be split into several shipments.
Avoid: delivery (that is the moment the shipment is handed over), parcel
In the code: `Shipment`, table `shipments`
Decided: 2026-09-01, kick-off with the shop owner

$ check_terms {"text": "When the client cancels a booking, refund the parcel.\nCreate a purchase order for the supplier."}
3 glossary violation(s):
- line 1: "client" → use "Customer" (docs/GLOSSARY.md:7-12; avoid: client (in our integrations that is the API consumer), buyer)
    When the client cancels a booking, refund the parcel.
- line 1: "booking" → use "Order" (docs/GLOSSARY.md:14-19; avoid: purchase, booking — a booking reserves a time slot, which the shop does not do)
    When the client cancels a booking, refund the parcel.
- line 1: "parcel" → use "Shipment" (docs/GLOSSARY.md:30-36; avoid: delivery (that is the moment the shipment is handed over), parcel)
    When the client cancels a booking, refund the parcel.

$ project_rules {"path": "src/payments/Gateway.kt"}
10 rule(s) from 3 file(s) that apply to src/payments/Gateway.kt:

## AGENTS.md (whole project)
- [AGENTS.md:3] Every change starts with a failing test; no production code without a test that would fail without it.
- [AGENTS.md:4] Money is an integer number of cents (`Money`), never a floating-point number. See ADR-0003.
…
## src/payments/AGENTS.md (folder src/payments)
- [src/payments/AGENTS.md:3] Every call to the payment provider carries the order's idempotency key; a retry reuses the same key.
- [src/payments/AGENTS.md:4] Never log card data or the provider's raw responses.

$ what_changed {"since": "1.1.0"}
2 changelog section(s) — releases after 1.1.0:

[CHANGELOG.md:5-9]
## [Unreleased]
…
[CHANGELOG.md:11-19]
## [1.2.0] - 2026-11-20
…

$ list_decisions {"status": "proposed"}
2 decision(s) with status 'proposed':
- ADR-0004 [proposed] 2026-12-01 Detect missed payment webhooks — docs/adr/0004-detect-missed-payment-webhooks.md:7-27
- ADR-0006 [proposed] 2026-12-10 Generar las facturas en PDF en el servidor — docs/adr/0006-facturas-en-pdf.md:1-17
```

Note line 2 of the `check_terms` draft: *purchase* is an avoided word for *Order*, but *purchase order* is a glossary
term of its own, so it is not flagged.

On the wire, each of those calls is one line of JSON-RPC each way (abridged):

```text
→ {"jsonrpc":"2.0","id":1,"method":"server/discover","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientInfo":{"name":"project-knowledge-client","version":"1.0.0"},"io.modelcontextprotocol/clientCapabilities":{}}}}
← {"jsonrpc":"2.0","id":1,"result":{"supportedVersions":["2026-07-28","2025-11-25","2025-06-18","2025-03-26","2024-11-05"],"capabilities":{"tools":{"listChanged":false}},"instructions":"This server answers from the project's own documents: …","resultType":"complete","_meta":{"io.modelcontextprotocol/serverInfo":{"name":"project-knowledge","title":"Project knowledge","version":"1.0.0"}}}}
→ {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"define_term","arguments":{"term":"refund"},"_meta":{…}}}
← {"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":"Refund (Payments) — docs/GLOSSARY.md:40-45\nMeans: Money returned to a customer for an order, …"}],"isError":false,"structuredContent":{"term":"Refund","area":"Payments",…,"citation":"docs/GLOSSARY.md:40-45"},"resultType":"complete","_meta":{…}}}
```

## On a real project

The author's `sepa-ledger` (a Kotlin desktop ledger for SEPA credit transfers, with seven ADRs and a design
document), this time through the 2025-11-25 `initialize` handshake. A
question in plain words finds the decision that answers it:

```console
$ python client.py --root ../sepa-ledger --era legacy search_knowledge '{"query": "what happens if a transfer request is sent twice", "k": 2}' get_decision '{"id": "money"}'
# connected: protocol 2025-11-25, server project-knowledge 1.0.0

$ search_knowledge {"query": "what happens if a transfer request is sent twice", "k": 2}
2 passage(s) for "what happens if a transfer request is sent twice" (BM25, 12 knowledge files):

1. [ADR-0004 · accepted] docs/adr/0004-idempotency-keys.md:6-9 — 4. Idempotency keys for creating transfers > Context  (score 9.06)
## Context

A request to create a transfer can be sent twice: a double click, a retry after a timeout, a crash between sending
and receiving the answer. Creating two transfers means paying twice.

2. [ADR-0004 · accepted] docs/adr/0004-idempotency-keys.md:22-29 — 4. Idempotency keys for creating transfers > Consequences  (score 6.236)
## Consequences

- Retrying is always safe for the client.
…

$ get_decision {"id": "money"}
ADR-0002 · Money as BigDecimal at the currency's scale, stored as minor units
Status: accepted · Date: 2026-12-19 · docs/adr/0002-money-as-bigdecimal.md:1-31
…
```

Indexing it from cold takes about 30 ms; a call when nothing changed spends about 15 ms checking the files. A larger
documentation set (47 Markdown files, 982 passages) indexes in about 0.6 s and answers a query in about 12 ms.

## Add it to a project

**In a project's `.mcp.json`** (copy this folder into the project, for example as `tools/project-knowledge/`):

```json
{
  "mcpServers": {
    "project-knowledge": {
      "command": "python3",
      "args": ["tools/project-knowledge/server.py", "--root", "."]
    }
  }
}
```

**From this plugin** ([example](examples/plugin.mcp.json)) — the server lives in the plugin and indexes whichever
project Claude Code is working in:

```json
"project-knowledge": {
  "command": "python3",
  "args": ["${CLAUDE_PLUGIN_ROOT}/mcp/project-knowledge/server.py"]
}
```

Without `--root`, the server indexes `$PROJECT_KNOWLEDGE_ROOT`, then `$CLAUDE_PROJECT_DIR`, then its working
directory. On Windows use `"command": "python"` (or `"py"`); `python3` is the usual name on macOS and Linux. Python
3.9 or later (developed and tested on 3.12).

Check what it sees before wiring it in:

```console
$ python server.py --root ../sepa-ledger --index
changelog  CHANGELOG.md  (2 chunks)
decision   docs/adr/0001-hexagonal-modules.md  (4 chunks)
…
design     docs/DESIGN.md  (5 chunks)
readme     README.md  (6 chunks)
rules      CLAUDE.md  (1 chunks)
12 files: changelog=1, decision=7, design=1, readme=2, rules=1

$ python server.py --root ../sepa-ledger --search "money rounding"
$ python client.py --root ../sepa-ledger tools/list list_decisions     # the full protocol, as a client sees it
```

## What it indexes

Markdown files (`.md`, `.markdown`, `.mdx`), each classified as the first kind that matches:

| Kind | Default locations | Parsed as |
|---|---|---|
| `decision` | `docs/adr/`, `docs/adrs/`, `docs/decisions/`, `docs/architecture/decisions/`, `doc/adr/`, `adr/`, `decisions/`… | ADRs: Michael Nygard's template (`## Status` section), bullet metadata (`- Status: accepted`), MADR front matter and sections (`## Decision Outcome` / `### Consequences`), in English or Spanish (`Estado: Aceptada`, `Reemplazada por ADR-9`). An index or README in the folder stays searchable as `design`; templates are skipped. |
| `glossary` | `**/GLOSSARY.md`, `**/GLOSARIO.md`, `**/ubiquitous-language.md` | The [`domain-glossary`](../../skills/domain-glossary/SKILL.md) skill's entries (`### Term` + **Means / Not / Avoid / In the code / Decided**, also with Spanish labels), tables with a term column, `- **Term**: definition` lists, or plain `### Term` + definition |
| `changelog` | `CHANGELOG.md`, `CHANGES.md`, `HISTORY.md`, `docs/CHANGELOG.md` | [Keep a Changelog](https://keepachangelog.com) releases (`## [1.2.0] - 2026-05-01`) or `## 1.2.0 (2026-05-01)` |
| `rules` | `**/CLAUDE.md`, `.claude/rules/**`, `**/AGENTS.md`, `CONTRIBUTING.md` (also in `docs/` and `.github/`) | One rule per list item, paragraph or code block. A folder's `CLAUDE.md` applies to that folder; `.claude/rules` files honour a `paths:` front matter |
| `readme` | `**/README.md`, `**/LEEME.md` | Searchable passages |
| `design` | `docs/**`, `doc/**`, `rfcs/**`, `**/DESIGN.md`, `**/ARCHITECTURE.md` | Searchable passages |

Skipped: `node_modules`, build output (`build`, `dist`, `target`, `out`, `bin`, `obj`…), virtual environments, hidden
folders other than `.github` and `.claude`, test fixtures, files over 1 MB. A `.project-knowledge.json` in the root
replaces the patterns of any kind and adds exclusions ([example](examples/project-knowledge.json)):

```json
{"sources": {"decision": ["architecture/decisions/**"]}, "exclude": ["docs/archive/**"]}
```

## Search

- **Passages, not files.** Each document is split at its headings (ATX and setext, ignoring code blocks); a long
  section is split again at blank lines. A passage keeps its heading path (`ADR title > Consequences`) and its exact
  line range.
- **BM25** (k1 = 1.2, b = 0.75) over the passage's terms, with the heading's terms counted three times — the usual
  single-field approximation of BM25F. A passage that contains the whole query as a phrase scores ×1.5 (×2 in a
  heading); a `"quoted phrase"` in the query is favoured the same way. At most two passages of one file appear while
  other files still have matches.
- **Analysis for English and Spanish**: accents folded (`decisión` → `decision`), `camelCase` and `snake_case` split
  (`ClientRepository` → `client repository`), leading zeros dropped (`ADR-0002` meets `ADR 2`), link targets ignored,
  ~200 stop words of both languages removed, and a small suffix stripper that conflates the forms that matter in
  technical writing: `transfers`/`transfer`, `validated`/`validation`/`validate`, `decisiones`/`decisión`,
  `cuentas`/`cuenta`, `transferencias`/`transfers`. It is deliberately not Porter or Snowball: the same function
  runs on documents and queries, so it only has to be consistent, and it fits in a few dozen lines.
- **Optional embeddings re-ranking**, off by default. When `PROJECT_KNOWLEDGE_EMBEDDINGS_URL` points to an
  OpenAI-compatible `/embeddings` endpoint, the top 20 BM25 candidates are re-ordered by a mix of BM25 and cosine
  similarity; chunk vectors are cached in memory, so a query costs one request. Any failure is logged to stderr and
  the BM25 order stands.

| Variable | Meaning |
|---|---|
| `PROJECT_KNOWLEDGE_EMBEDDINGS_URL` | e.g. `http://localhost:11434/v1/embeddings` (Ollama) or `https://api.openai.com/v1/embeddings` |
| `PROJECT_KNOWLEDGE_EMBEDDINGS_MODEL` | e.g. `nomic-embed-text`, `text-embedding-3-small` |
| `PROJECT_KNOWLEDGE_EMBEDDINGS_API_KEY` | optional, sent as `Authorization: Bearer …` |
| `PROJECT_KNOWLEDGE_EMBEDDINGS_WEIGHT` | share of the semantic score, 0–1 (default 0.5) |

With an external provider, the query and the candidate passages leave the machine; with a local one (Ollama), they do
not. Nothing is sent anywhere unless the URL is set.

## Protocol

Implemented directly on JSON-RPC 2.0 over stdio (one message per line, UTF-8, logs on stderr only), checked against
the specification at [modelcontextprotocol.io](https://modelcontextprotocol.io/specification) — revision
**2026-07-28**, read on 19 December 2026. The server is *dual-era* in that revision's terms:

- **Modern clients (2026-07-28)** send no handshake: every request carries `_meta` with
  `io.modelcontextprotocol/protocolVersion` and `io.modelcontextprotocol/clientCapabilities`. Results carry
  `resultType: "complete"` and the server's identity in `_meta`. `server/discover` returns the supported versions,
  capabilities and instructions.
- **Legacy clients (2025-11-25, 2025-06-18, 2025-03-26, 2024-11-05)** open with `initialize`; the server answers with
  the requested version when it supports it, or its latest legacy version, and serves the rest of the stream under
  it. `notifications/initialized` and `notifications/cancelled` get no answer, as notifications never do. `ping` is
  answered before `initialize` too.

| Situation | Answer |
|---|---|
| Not JSON | `-32700` Parse error |
| Not a JSON-RPC 2.0 object, `id: null`, or a batch (removed from MCP in 2025-06-18) | `-32600` Invalid request |
| Unknown method | `-32601` Method not found |
| Missing `_meta` fields, unknown tool, malformed `tools/call`, a pagination cursor (all tools come in one page) | `-32602` Invalid params |
| A modern request with an unsupported version | `-32022` UnsupportedProtocolVersion, with `data.supported` and `data.requested` |
| A bug in a tool | `-32603` Internal error; the traceback goes to stderr and the server keeps serving |
| Arguments that break the tool's schema (`k: 50`) | A tool result with `isError: true` and a precise message, so the model can correct itself |
| An ADR that does not exist, a path outside the project | `isError: true`, with the candidates or the reason |

The server exits when its input closes, the stdio transport's shutdown signal.

## Tested

`python -m unittest discover -s tests` — 92 tests, about 3 seconds, standard library only.

| File | Tests | What |
|---|---|---|
| `test_text.py` | 12 | Accent folding, identifier splitting, stop words, English and Spanish stemming, phrases |
| `test_markdown.py` | 6 | Front matter (with lists), ATX/setext headings, code fences, line ranges, long-section chunking |
| `test_documents.py` | 16 | ADRs in four templates and two languages, status words, supersession links, glossaries in five shapes, avoided-word parsing, changelogs, rules and their scopes |
| `test_search.py` | 22 | BM25 properties, source discovery and config, ranking on the fixture (heading and phrase boosts, Spanish queries, per-file cap), re-indexing on add, edit and delete |
| `test_tools.py` | 22 | Every tool on the fixture with its citations, argument validation, empty projects, CLAUDE.md scopes, embeddings re-ranking against a local fake endpoint and its failure path |
| `test_protocol.py` | 14 | Every error code and both version eras in-process; then the real server as a subprocess over stdio: discover → `tools/list` → `tools/call`, `initialize` → `tools/list` → `tools/call`, stdout carrying only protocol lines, clean exit |

## Limits

- **Keyword search.** BM25 matches words, not meaning: *"duplicate payment"* will not find a passage that only says
  *"paying twice"* (the stemmer joins *pay*/*paying*, not synonyms). The tool descriptions tell the agent to use the
  documents' vocabulary; the embeddings re-ranker helps when configured, but only re-orders what BM25 found.
- **Markdown only.** reStructuredText, AsciiDoc, wikis, issue trackers and code comments are not read. Decisions that
  were never written down cannot be found.
- **A light stemmer.** It covers common English and Spanish inflections; irregular forms (*went*/*go*,
  *hice*/*hacer*) and other languages fall back to exact words.
- **Conventions over configuration.** ADR status, dates and supersession links are read from the common templates; a
  custom format may need its status line to look like `Status: …` (or `Estado: …`). `what_changed` reads a
  changelog, not the git history.
- **`check_terms` is lexical.** It flags avoided words, not wrong meanings, and a word that is both avoided for one
  concept and a term of its own is reported with a note to check which is meant.
- **One project per server process**, in memory; nothing is persisted, so a very large documentation set is indexed
  again at each start (about a second per thousand passages).
- **Tools only.** No MCP resources or prompts, no list-change notifications, no JSON-RPC batches.

## Files

```text
server.py                    entry point: CLI and the stdio loop
client.py                    minimal MCP client (dual-era), used by the tests and for trying the server
project_knowledge/
  protocol.py                JSON-RPC validation, version negotiation, method dispatch
  tools.py                   tool definitions (schemas, descriptions) and handlers
  knowledge.py               the index: freshness, search, decisions, glossary, rules, changes
  sources.py                 which files are knowledge, of which kind; config file
  markdown.py                front matter, sections, chunks with line ranges
  documents.py               ADR, glossary, changelog and rules parsers
  text.py                    tokenizer, stop words, stemmer
  bm25.py                    Okapi BM25
  embeddings.py              optional re-ranking through an embeddings endpoint
tests/                       unittest suites and the corner-shop fixture project
examples/                    .mcp.json snippets and a sources config
```

---

### 🇪🇸 En español

**project-knowledge** es un servidor MCP que da a Claude Code (o a cualquier cliente MCP) el conocimiento propio de un
proyecto: sus decisiones de arquitectura (ADR), su diseño, su glosario, sus reglas de trabajo (CLAUDE.md, AGENTS.md,
CONTRIBUTING) y su historial de cambios. Un agente sigue las decisiones que encuentra y vuelve a decidir —a menudo
distinto— las que no; este servidor se las pone delante antes de diseñar, nombrar o cambiar algo, y cada respuesta
cita `fichero:líneas`. Una decisión reemplazada aparece marcada como tal allí donde salga.

Tiene siete herramientas de solo lectura: `search_knowledge` (búsqueda BM25 con impulso por frase y por título, y un
analizador para inglés y español con eliminación de acentos, palabras vacías y un stemmer ligero), `get_decision` y
`list_decisions` (ADR con estado, fecha, consecuencias y qué reemplaza o la reemplaza), `define_term` y `check_terms`
(el glosario de la skill `domain-glossary`: significado, palabras que evitar y comprobación de borradores, también en
identificadores como `ClientRepository`), `project_rules` (las reglas que se aplican a un fichero concreto) y
`what_changed` (el CHANGELOG desde una versión o una fecha). Reindexa al vuelo cuando cambia un fichero, sin vigilante
en segundo plano, y puede reordenar con embeddings si se configura un proveedor (apagado por defecto).

Implementa el protocolo directamente con la biblioteca estándar de Python (JSON-RPC 2.0 por stdio), comprobado contra
la especificación 2026-07-28, y atiende tanto a clientes modernos (metadatos por petición, `server/discover`) como a
los que usan el `initialize` de 2025-11-25 y anteriores. Se arranca con `python server.py --root <proyecto>`, sin
instalar nada, y tiene 92 tests con `unittest`, incluido uno que habla con el servidor como subproceso por stdio.
