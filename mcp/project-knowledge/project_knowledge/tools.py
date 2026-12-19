"""The MCP tools: their definitions (name, description, JSON Schema) and handlers.

Every handler refreshes the knowledge base first (a stat of the knowledge files; see ``KnowledgeBase.refresh``) and
returns ``(text, structured, is_error)``. The text is what the model reads, and every fact in it carries a
``path:start-end`` citation; the structured value repeats it as JSON for programmatic clients.
"""
from .documents import STATUSES
from .knowledge import cite
from .markdown import plain
from .sources import KIND_ORDER

EXCERPT_CHARS = 900

_READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}


def _tool(name, title, description, properties=None, required=()):
    schema = {"type": "object", "properties": properties or {}, "additionalProperties": False}
    if required:
        schema["required"] = list(required)
    return {"name": name, "title": title, "description": description, "inputSchema": schema,
            "annotations": dict(_READ_ONLY, title=title)}


TOOLS = [
    _tool("search_knowledge", "Search project knowledge",
          "Search this project's own written knowledge — architecture decision records (ADRs), design documents, "
          "the domain glossary, the binding working rules (CLAUDE.md, AGENTS.md, CONTRIBUTING), READMEs and the "
          "changelog — and get the most relevant passages, each cited as path:lines. Use it BEFORE designing, "
          "choosing a library or pattern, naming something or changing behaviour, to find what the project has "
          "already decided and why. Ranking is keyword-based (BM25, English and Spanish), so use the words the "
          "documents would use; put an exact phrase in double quotes to favour it.",
          {"query": {"type": "string", "minLength": 1, "maxLength": 500,
                     "description": "What you need to know, in keywords: 'money rounding', 'idempotency key retry'."},
           "k": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5,
                 "description": "How many passages to return (default 5)."},
           "kinds": {"type": "array", "items": {"type": "string", "enum": list(KIND_ORDER)}, "uniqueItems": True,
                     "description": "Only these kinds of source. Omit to search everything."}},
          ["query"]),
    _tool("get_decision", "Get an architecture decision",
          "Get one architecture decision record (ADR) in full — status, date, context, decision, consequences, and "
          "which decisions it supersedes or is superseded by — with its path and lines. Use it when a search result, "
          "a code comment or a document mentions an ADR, or before changing something an ADR governs.",
          {"id": {"type": "string", "minLength": 1, "maxLength": 200,
                  "description": "The ADR number ('7', '0007', 'ADR-7'), its file name, or words from its title."}},
          ["id"]),
    _tool("list_decisions", "List architecture decisions",
          "List the project's architecture decision records (ADRs) with id, title, status and date, optionally only "
          "those with one status. Use it to see which decisions are in force ('accepted') before proposing a design, "
          "or which are still open ('proposed').",
          {"status": {"type": "string", "enum": list(STATUSES) + ["unknown"],
                      "description": "Only decisions with this status."}}),
    _tool("define_term", "Define a domain term",
          "Look up a word in the project's domain glossary: what it means, what it is not, the synonyms to avoid "
          "and where it lives in the code. If the word is one the glossary avoids, the answer names the agreed "
          "term instead. Use it before naming a type, table, endpoint or screen, and whenever a word of the domain "
          "is ambiguous.",
          {"term": {"type": "string", "minLength": 1, "maxLength": 200,
                    "description": "The word or phrase to look up: 'customer', 'Shipment', 'purchase order'."}},
          ["term"]),
    _tool("check_terms", "Check text against the glossary",
          "Check a draft — code identifiers, a commit message, documentation, UI text — for words the domain "
          "glossary says to avoid, and get each one with its line, the agreed term to use instead and the "
          "glossary entry it comes from. Use it before committing names or text that other people will read.",
          {"text": {"type": "string", "minLength": 1, "maxLength": 200000,
                    "description": "The text to check; line numbers in the answer refer to it."}},
          ["text"]),
    _tool("project_rules", "Get the project's working rules",
          "Get the binding working rules of this project — CLAUDE.md files, .claude/rules, AGENTS.md and "
          "CONTRIBUTING — rule by rule with path and lines, project-wide rules first. With a path, only the rules "
          "that apply to that file (folder-level CLAUDE.md files and path-scoped rules included). Use it at the "
          "start of a task and before committing.",
          {"path": {"type": "string", "maxLength": 1000,
                    "description": "A file or folder of the project, relative to its root, to get only the rules "
                                   "that apply to it."}}),
    _tool("what_changed", "What changed since",
          "Summarise what changed in the project according to its CHANGELOG: the unreleased changes and the "
          "releases after a given version or date, each cited with path and lines. Use it to catch up after a "
          "break, before writing release notes, or to check whether a behaviour changed recently.",
          {"since": {"type": "string", "maxLength": 50,
                     "description": "A version ('1.2.0'), an ISO date ('2026-11-30') or 'unreleased'. Omit for "
                                    "the unreleased changes plus the latest release."}}),
]

TOOLS_BY_NAME = {tool["name"]: tool for tool in TOOLS}


class ToolInputError(ValueError):
    """Arguments that do not match the tool's schema; reported to the model as a tool error it can correct."""


def _check(value, schema, where):
    kind = schema.get("type")
    checks = {"string": lambda v: isinstance(v, str), "array": lambda v: isinstance(v, list),
              "object": lambda v: isinstance(v, dict), "boolean": lambda v: isinstance(v, bool),
              "integer": lambda v: isinstance(v, int) and not isinstance(v, bool)}
    if kind and not checks[kind](value):
        raise ToolInputError(f"{where} must be of type {kind}")
    if "enum" in schema and value not in schema["enum"]:
        raise ToolInputError(f"{where} must be one of: {', '.join(map(str, schema['enum']))}")
    if kind == "string":
        if len(value.strip()) < schema.get("minLength", 0):
            raise ToolInputError(f"{where} must not be empty")
        if len(value) > schema.get("maxLength", float("inf")):
            raise ToolInputError(f"{where} is longer than {schema['maxLength']} characters")
    if kind == "integer":
        if value < schema.get("minimum", value) or value > schema.get("maximum", value):
            raise ToolInputError(f"{where} must be between {schema['minimum']} and {schema['maximum']}")
    if kind == "array":
        for n, item in enumerate(value):
            _check(item, schema.get("items", {}), f"{where}[{n}]")


def validate(tool, arguments):
    """Check ``arguments`` against the tool's input schema (the subset of JSON Schema the tools use)."""
    schema = tool["inputSchema"]
    if not isinstance(arguments, dict):
        raise ToolInputError("arguments must be an object")
    for name in schema.get("required", []):
        if name not in arguments:
            raise ToolInputError(f"missing required argument '{name}'")
    for name, value in arguments.items():
        if name not in schema["properties"]:
            raise ToolInputError(f"unknown argument '{name}'; expected: {', '.join(schema['properties']) or 'none'}")
        _check(value, schema["properties"][name], f"'{name}'")


# ---------------------------------------------------------------------------------------------------- handlers

def _excerpt(text):
    return text if len(text) <= EXCERPT_CHARS else text[:EXCERPT_CHARS].rstrip() + "\n[…]"


def search_knowledge(kb, query, k=5, kinds=None):
    hits = kb.search(query, k, set(kinds) if kinds else None)
    files = len(kb.files)
    if not hits:
        return (f'No passage matches "{query}" in {files} knowledge files. Try other words (the documents\' own '
                f"vocabulary), fewer words, or list_decisions / project_rules.",
                {"query": query, "results": []}, False)
    ranking = "BM25" + (" + embeddings" if kb.reranker and not kb.reranker.last_error else "")
    out = [f'{len(hits)} passage(s) for "{query}" ({ranking}, {files} knowledge files):']
    decisions = {d.path: d for d in kb.decisions()}
    results = []
    for n, hit in enumerate(hits, start=1):
        heading = " > ".join(hit.chunk.heading) or "(top of file)"
        decision = decisions.get(hit.chunk.path)
        # Say up front whether a decision is in force: a superseded one must not be followed.
        label = f"{decision.id} · {_status_line(decision)}" if decision else hit.chunk.kind
        out.append(f"\n{n}. [{label}] {hit.citation} — {heading}  (score {hit.score})")
        out.append(_excerpt(hit.chunk.text))
        results.append({"citation": hit.citation, "path": hit.chunk.path, "start_line": hit.chunk.start,
                        "end_line": hit.chunk.end, "kind": hit.chunk.kind, "heading": list(hit.chunk.heading),
                        "score": hit.score, "best_line": hit.snippet_line, "snippet": hit.snippet,
                        "decision": _decision_summary(decision) if decision else None})
    return "\n".join(out), {"query": query, "results": results}, False


def _decision_summary(d):
    return {"id": d.id, "title": d.title, "status": d.status, "date": d.date,
            "citation": cite(d.path, d.start, d.end), "supersedes": d.supersedes, "superseded_by": d.superseded_by}


def _status_line(d):
    """``accepted``; ``superseded by ADR-0005``; ``proposed (propuesta)`` when written in other words."""
    written = " ".join(plain(d.status_text).split())
    if not written or written.lower() == d.status:
        return d.status
    return written if written.lower().startswith(d.status) else f"{d.status} ({written})"


def get_decision(kb, id):
    decision, candidates = kb.find_decision(id)
    if decision is None:
        known = kb.decisions()
        if not known:
            return "This project has no architecture decision records (looked for docs/adr/ and similar).", \
                {"found": False, "candidates": []}, True
        listing = candidates or known[:10]
        lines = [f'No single decision matches "{id}". ' + ("Did you mean:" if candidates else "Decisions:")]
        lines += [f"- {d.id} {d.title} ({d.status}) — {cite(d.path, d.start, d.end)}" for d in listing]
        return "\n".join(lines), {"found": False, "candidates": [_decision_summary(d) for d in listing]}, True
    titles = {d.id: d.title for d in kb.decisions()}
    header = [f"{decision.id} · {decision.title}",
              f"Status: {_status_line(decision)} · Date: {decision.date or 'not stated'} · "
              f"{cite(decision.path, decision.start, decision.end)}"]
    for label, ids in (("Superseded by", decision.superseded_by), ("Supersedes", decision.supersedes)):
        if ids:
            header.append(f"{label}: " + ", ".join(f"{i} ({titles[i]})" if i in titles else i for i in ids))
    if decision.status == "superseded":
        header.append("This decision is no longer in force: read the one that supersedes it.")
    sections = {key: {"title": title, "citation": cite(decision.path, start, end), "text": text}
                for key, (title, start, end, text) in decision.sections.items()}
    structured = dict(_decision_summary(decision), status_text=decision.status_text, sections=sections,
                      text=decision.text)
    return "\n".join(header) + "\n\n" + decision.text, structured, False


def list_decisions(kb, status=None):
    found = kb.decisions(status)
    if not found:
        what = f"with status '{status}'" if status else "at all"
        return f"No architecture decision records {what}.", {"decisions": []}, False
    lines = [f"{len(found)} decision(s)" + (f" with status '{status}'" if status else "") + ":"]
    for d in found:
        extra = f" → superseded by {', '.join(d.superseded_by)}" if d.superseded_by else ""
        lines.append(f"- {d.id} [{d.status}] {d.date or '----------'} {d.title}{extra} — "
                     f"{cite(d.path, d.start, d.end)}")
    return "\n".join(lines), {"decisions": [_decision_summary(d) for d in found]}, False


def _entry_dict(e):
    return {"term": e.term, "area": e.area, "means": e.means, "not": e.not_, "avoid": e.avoid,
            "avoid_reasons": e.avoid_text, "in_code": e.in_code, "decided": e.decided,
            "citation": cite(e.path, e.start, e.end)}


def _entry_text(e):
    lines = [f"{e.term}" + (f" ({e.area})" if e.area else "") + f" — {cite(e.path, e.start, e.end)}"]
    for label, value in (("Means", e.means), ("Not", e.not_), ("Avoid", e.avoid_text), ("In the code", e.in_code),
                         ("Decided", e.decided)):
        if value:
            lines.append(f"{label}: {value}")
    return "\n".join(lines)


def define_term(kb, term):
    entries = kb.glossary()
    if not entries:
        return ("This project has no glossary (looked for GLOSSARY.md, docs/GLOSSARY.md and similar). If the word "
                "names a domain concept, propose an entry and ask the user what it means.",
                {"found": False, "suggestions": []}, False)
    entry, kind, suggestions = kb.define(term)
    if entry is None:
        lines = [f'"{term}" is not in the glossary ({len(entries)} entries). Do not invent a meaning: propose an '
                 f"entry and ask the user."]
        if suggestions:
            lines.append("Related entries:")
            lines += [f"- {e.term} — {cite(e.path, e.start, e.end)}: {e.means[:160]}" for e in suggestions]
        return "\n".join(lines), {"found": False, "suggestions": [_entry_dict(e) for e in suggestions]}, False
    prefix = ""
    if kind == "avoided":
        prefix = f'"{term}" is a word the glossary avoids. The agreed term is "{entry.term}".\n\n'
    return prefix + _entry_text(entry), dict(_entry_dict(entry), found=True, avoided=kind == "avoided"), False


def check_terms(kb, text):
    entries = kb.glossary()
    if not entries:
        return "This project has no glossary, so there is nothing to check against.", {"violations": []}, False
    violations = kb.check_terms(text)
    avoided = sum(len(e.avoid) for e in entries)
    if not violations:
        return (f"No avoided words found (checked against {len(entries)} glossary entries, {avoided} avoided words).",
                {"violations": []}, False)
    lines = [f"{len(violations)} glossary violation(s):"]
    out = []
    for v in violations:
        where = cite(v.term.path, v.term.start, v.term.end)
        note = f" — careful: \"{v.found}\" is also the glossary term {v.also_a_term}; check which concept is meant" \
            if v.also_a_term else ""
        lines.append(f'- line {v.line}: "{v.found}" → use "{v.use}" ({where}; avoid: {v.reason}){note}')
        lines.append(f"    {v.excerpt}")
        out.append({"line": v.line, "found": v.found, "use": v.use, "reason": v.reason, "excerpt": v.excerpt,
                    "citation": where, "also_a_term": v.also_a_term})
    return "\n".join(lines), {"violations": out}, False


def project_rules(kb, path=None):
    try:
        files = kb.rule_files(path)
    except ValueError as error:
        return str(error), {"files": []}, True
    if not files:
        return ("No rules files found (CLAUDE.md, .claude/rules/, AGENTS.md, CONTRIBUTING.md)"
                + (f" that apply to {path}" if path else "") + ".", {"files": []}, False)
    total = sum(len(f.rules) for f in files)
    lines = [f"{total} rule(s) from {len(files)} file(s)" + (f" that apply to {path}" if path else "") + ":"]
    out = []
    for f in files:
        scope = "whole project" if not f.scope else ("folder " + f.scope if not f.globs else f.scope)
        lines.append(f"\n## {f.path} ({scope})")
        last_heading = None
        for rule in f.rules:
            heading = " > ".join(rule.heading[1:] if len(rule.heading) > 1 else ())
            if heading and heading != last_heading:
                lines.append(f"### {heading}")
                last_heading = heading
            body = rule.text.replace("\n", "\n  ")
            lines.append(f"- [{cite(f.path, rule.start, rule.end)}] {body}")
        out.append({"path": f.path, "scope": scope, "rules": [
            {"text": r.text, "heading": list(r.heading), "citation": cite(f.path, r.start, r.end)}
            for r in f.rules]})
    return "\n".join(lines), {"files": out}, False


def what_changed(kb, since=None):
    try:
        releases, note = kb.changes_since(since)
    except LookupError as error:
        return str(error), {"releases": []}, True
    if releases is None:
        return f"Cannot tell what changed: {note}.", {"releases": []}, False
    if not releases:
        return f"Nothing in the changelog matches: {note}.", {"releases": [], "note": note}, False
    lines = [f"{len(releases)} changelog section(s) — {note}:"]
    for r in releases:
        lines.append(f"\n[{cite(r.path, r.start, r.end)}]\n{r.text}")
    return "\n".join(lines), {"note": note, "releases": [
        {"version": r.version, "date": r.date, "citation": cite(r.path, r.start, r.end), "text": r.text}
        for r in releases]}, False


HANDLERS = {"search_knowledge": search_knowledge, "get_decision": get_decision, "list_decisions": list_decisions,
            "define_term": define_term, "check_terms": check_terms, "project_rules": project_rules,
            "what_changed": what_changed}


def call(kb, name, arguments):
    """Run a known tool. Raises ToolInputError when the arguments do not match its schema."""
    tool = TOOLS_BY_NAME[name]
    validate(tool, arguments)
    kb.refresh()
    return HANDLERS[name](kb, **arguments)
