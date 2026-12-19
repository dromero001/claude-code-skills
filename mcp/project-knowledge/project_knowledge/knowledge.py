"""The knowledge base of one project: what is indexed, how it stays fresh and the queries the tools need.

Freshness is checked at call time: ``refresh()`` stats the knowledge files (no reads), re-parses only those whose
modification time or size changed, and rebuilds the search index only when something changed. There is no
background watcher, so an idle server costs nothing.
"""
import difflib
import os
import re
from collections import Counter
from dataclasses import dataclass

from . import documents, markdown
from .bm25 import BM25
from .sources import Sources
from .text import contains_sequence, fold, quoted_phrases, terms, words

HEADING_WEIGHT = 3        # a heading word counts as three body words
PHRASE_BOOST = 1.5        # the whole query (or a quoted phrase) appears as written in the body
HEADING_PHRASE_BOOST = 2.0
MAX_PER_FILE = 2          # passages of one file in a result list, while other files have matches
SNIPPET_CHARS = 220


@dataclass
class FileEntry:
    path: str
    kind: str
    mtime: int
    size: int
    lines: list
    chunks: list
    parsed: object         # Decision | list[Term] | list[Release] | RuleFile | None
    analysed: list         # (body terms, heading terms) per chunk, kept so a re-index only analyses changed files


@dataclass
class Hit:
    chunk: markdown.Chunk
    score: float
    snippet_line: int
    snippet: str

    @property
    def citation(self):
        return f"{self.chunk.path}:{self.chunk.start}-{self.chunk.end}"


@dataclass
class Violation:
    line: int
    found: str             # the avoided word or phrase, as the glossary writes it
    use: str               # the agreed term
    reason: str            # the glossary's own words on why
    excerpt: str
    term: documents.Term
    also_a_term: str = ""  # the avoided word is itself another entry: a homonym the writer must resolve


def cite(path, start, end):
    return f"{path}:{start}-{end}" if end != start else f"{path}:{start}"


class KnowledgeBase:
    def __init__(self, root, sources=None, reranker=None):
        self.root = os.path.abspath(root)
        if not os.path.isdir(self.root):
            raise NotADirectoryError(self.root)
        self.sources = sources or Sources.load(self.root)
        self.reranker = reranker
        self.files = {}
        self._index = None
        self.generation = 0

    # ---------------------------------------------------------------------------------------------- freshness

    def refresh(self):
        """Pick up added, changed and deleted files. Returns True when anything changed."""
        found = self.sources.scan(self.root)
        changed = False
        for rel in list(self.files):
            if rel not in found:
                del self.files[rel]
                changed = True
        for rel, (kind, mtime, size) in found.items():
            old = self.files.get(rel)
            if old and (old.mtime, old.size) == (mtime, size):
                continue
            self.files[rel] = self._load(rel, kind, mtime, size)
            changed = True
        if changed:
            self._index = None
            self.generation += 1
        return changed

    def _load(self, rel, kind, mtime, size):
        try:
            with open(os.path.join(self.root, rel), encoding="utf-8-sig", errors="replace") as f:
                lines = f.read().splitlines()
        except OSError:
            lines = []
        meta, first = markdown.split_front_matter(lines)
        file_sections = markdown.sections(lines, first)
        parsed = None
        if kind == "decision":
            parsed = documents.parse_decision(rel, lines, meta, first, file_sections)
            if parsed is None:
                kind = "design"  # an index or README in the ADR folder: searchable, but not a decision
        elif kind == "glossary":
            parsed = documents.parse_glossary(rel, lines, file_sections)
        elif kind == "changelog":
            parsed = documents.parse_changelog(rel, lines, file_sections)
        elif kind == "rules":
            parsed = documents.parse_rules(rel, lines, meta, file_sections)
        file_chunks = markdown.chunks(rel, kind, lines, file_sections)
        analysed = [(terms(c.text), terms(" ".join(c.heading))) for c in file_chunks]
        return FileEntry(rel, kind, mtime, size, lines, file_chunks, parsed, analysed)

    def summary(self):
        """``{kind: number of files}``."""
        return dict(Counter(entry.kind for entry in self.files.values()))

    # ------------------------------------------------------------------------------------------------- search

    def _build_index(self):
        chunks, bags, bodies, headings = [], [], [], []
        for rel in sorted(self.files):
            entry = self.files[rel]
            for chunk, (body, heading) in zip(entry.chunks, entry.analysed):
                bag = Counter(body)
                for term, n in Counter(heading).items():
                    bag[term] += HEADING_WEIGHT * n
                chunks.append(chunk)
                bags.append(bag)
                bodies.append(body)
                headings.append(heading)
        self._index = (chunks, BM25(bags), bodies, headings)

    def search(self, query, k=5, kinds=None):
        """The ``k`` best chunks for ``query``, optionally only of the given kinds."""
        if self._index is None:
            self._build_index()
        chunks, bm25, bodies, headings = self._index
        query_terms = terms(query)
        if not query_terms:
            return []
        phrases = [query_terms] if len(query_terms) > 1 else []
        phrases += [p for p in (terms(q) for q in quoted_phrases(query)) if len(p) > 1 and p != query_terms]
        scored = []
        for i, score in bm25.scores(query_terms).items():
            if kinds and chunks[i].kind not in kinds:
                continue
            for phrase in phrases:
                if contains_sequence(headings[i], phrase):
                    score *= HEADING_PHRASE_BOOST
                elif contains_sequence(bodies[i], phrase):
                    score *= PHRASE_BOOST
            scored.append((score, i))
        scored.sort(key=lambda pair: (-pair[0], chunks[pair[1]].path, chunks[pair[1]].start))
        if self.reranker and scored:
            pool = scored[:max(k, 20)]
            reranked = self.reranker.rerank(
                query, [(s, " > ".join(chunks[i].heading) + "\n" + chunks[i].text, i) for s, i in pool])
            scored = reranked + scored[len(pool):]
        # At most MAX_PER_FILE passages of one file while others compete, so one long document cannot crowd out
        # the rest; its other passages still fill the list when nothing else matches.
        picked, per_file, overflow = [], Counter(), []
        for score, i in scored:
            if len(picked) == k:
                break
            path = chunks[i].path
            if per_file[path] < MAX_PER_FILE:
                per_file[path] += 1
                picked.append((score, i))
            else:
                overflow.append((score, i))
        picked += overflow[:k - len(picked)]
        query_set = set(query_terms)
        return [self._hit(chunks[i], score, query_set) for score, i in picked]

    def _hit(self, chunk, score, query_set):
        best, best_line = -1, chunk.start
        lines = chunk.text.split("\n")
        for offset, line in enumerate(lines):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            overlap = len(query_set & set(terms(line)))
            if overlap > best:
                best, best_line = overlap, chunk.start + offset
        snippet = " ".join(lines[best_line - chunk.start].split()) if lines else ""
        if len(snippet) > SNIPPET_CHARS:
            snippet = snippet[:SNIPPET_CHARS - 1].rstrip() + "…"
        return Hit(chunk, round(score, 3), best_line, snippet)

    # ---------------------------------------------------------------------------------------------- decisions

    def decisions(self, status=None):
        found = [e.parsed for e in self.files.values() if e.kind == "decision"]
        documents.link_decisions(found)
        found.sort(key=lambda d: (d.number is None, d.number or 0, d.path))
        return [d for d in found if not status or d.status == status]

    def find_decision(self, ref):
        """``(decision, candidates)``: the decision ``ref`` names (a number, ``ADR-7``, a file name or words of
        its title), or None and the closest candidates."""
        all_decisions = self.decisions()
        folded = fold(ref).strip()
        number = re.fullmatch(r"(?:adr)?[-\s#]*0*(\d+)", folded)
        if number:
            match = [d for d in all_decisions if d.number == int(number.group(1))]
            return (match[0], []) if len(match) == 1 else (None, match)
        for d in all_decisions:
            if folded in (fold(d.path), fold(os.path.basename(d.path)), fold(os.path.splitext(d.path)[0]),
                          fold(os.path.splitext(os.path.basename(d.path))[0]), fold(d.id), fold(d.title)):
                return d, []
        wanted = set(terms(ref))
        if not wanted:
            return None, []
        ranked = sorted(((len(wanted & set(terms(d.title))) / len(wanted), d) for d in all_decisions),
                        key=lambda pair: -pair[0])
        ranked = [(s, d) for s, d in ranked if s > 0]
        if ranked and ranked[0][0] >= 0.5 and (len(ranked) == 1 or ranked[0][0] > ranked[1][0]):
            return ranked[0][1], []
        if ranked:
            return None, [d for _, d in ranked[:5]]
        hits = self.search(ref, 5, kinds={"decision"})
        by_path = {d.path: d for d in all_decisions}
        candidates = []
        for hit in hits:
            if hit.chunk.path in by_path and by_path[hit.chunk.path] not in candidates:
                candidates.append(by_path[hit.chunk.path])
        return None, candidates

    # ----------------------------------------------------------------------------------------------- glossary

    def glossary(self):
        out = []
        for rel in sorted(self.files):
            if self.files[rel].kind == "glossary":
                out += self.files[rel].parsed
        return out

    def define(self, term):
        """``(entry, kind, suggestions)``: kind is "term" (the agreed word), "avoided" (``term`` is a word the
        glossary avoids; entry is the concept it should name) or "" (not in the glossary)."""
        entries = self.glossary()
        wanted = terms(term) or words(term)
        folded = fold(term).strip()
        for entry in entries:
            if fold(entry.term) == folded or (terms(entry.term) or words(entry.term)) == wanted:
                return entry, "term", []
        for entry in entries:
            if any((terms(a) or words(a)) == wanted for a in entry.avoid):
                return entry, "avoided", []
        names = {fold(e.term): e for e in entries}
        close = difflib.get_close_matches(folded, list(names), n=5, cutoff=0.6)
        suggestions = [names[c] for c in close]
        for entry in entries:
            if entry not in suggestions and wanted and contains_sequence(terms(entry.means + " " + entry.term),
                                                                         wanted):
                suggestions.append(entry)
        return None, "", suggestions[:5]

    def check_terms(self, text):
        """Avoided glossary words used in ``text``, one per (line, avoided word)."""
        entries = self.glossary()
        agreed = [(terms(e.term), e) for e in entries if terms(e.term)]
        avoided = [(terms(a), a, e) for e in entries for a in e.avoid if terms(a)]
        violations = []
        for number, line in enumerate(text.splitlines() or [text], start=1):
            line_terms = terms(line)
            if not line_terms:
                continue
            # Spans of agreed terms: "purchase order" is a term of its own, so its "purchase" is not a violation.
            spans = [(i, i + len(seq)) for seq, _ in agreed
                     for i in range(len(line_terms) - len(seq) + 1) if line_terms[i:i + len(seq)] == seq]
            seen = set()
            for seq, word, entry in avoided:
                for i in range(len(line_terms) - len(seq) + 1):
                    if line_terms[i:i + len(seq)] != seq:
                        continue
                    if any(a <= i and i + len(seq) <= b and b - a > len(seq) for a, b in spans):
                        continue
                    if (fold(word), entry.term) not in seen:
                        seen.add((fold(word), entry.term))
                        homonym = next((e.term for s, e in agreed if s == seq and e is not entry), "")
                        violations.append(Violation(number, word, entry.term, entry.avoid_text,
                                                    " ".join(line.split())[:SNIPPET_CHARS], entry, homonym))
                    break
        return violations

    # -------------------------------------------------------------------------------------------------- rules

    def rule_files(self, path=None):
        """Rule files, project-wide first; with ``path``, only those that apply to it."""
        rel = None
        if path:
            absolute = os.path.abspath(os.path.join(self.root, path))
            if os.path.commonpath([absolute, self.root]) != self.root:
                raise ValueError(f"{path} is outside the project root")
            rel = os.path.relpath(absolute, self.root).replace(os.sep, "/")
        files = [e.parsed for e in self.files.values() if e.kind == "rules"]
        files.sort(key=lambda r: (bool(r.scope), r.path.count("/"), not r.path.lower().endswith("claude.md"),
                                  r.path.lower()))
        return [r for r in files if rel is None or rel == "." or r.applies_to(rel)]

    # ---------------------------------------------------------------------------------------------- changelog

    def changelog(self):
        """The releases of the project's main changelog (the one closest to the root), or None."""
        candidates = sorted((e for e in self.files.values() if e.kind == "changelog"),
                            key=lambda e: (e.path.count("/"), e.path))
        return candidates[0].parsed if candidates else None

    def changes_since(self, since=None):
        """``(releases, note)``: what changed after ``since`` (a version, an ISO date or "unreleased")."""
        releases = self.changelog()
        if releases is None:
            return None, "no changelog found (looked for " + ", ".join(self.sources.patterns["changelog"]) + ")"
        unreleased = [r for r in releases if r.version == "Unreleased"]
        published = [r for r in releases if r.version != "Unreleased"]
        if not since:
            return unreleased + published[:1], "the unreleased changes and the latest release"
        wanted = since.strip()
        if wanted.lower() == "unreleased":
            return unreleased, "changes not yet released"
        if re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", wanted):
            newer = [r for r in published if r.date and r.date > wanted]
            undated = [r for r in published if not r.date]
            note = f"releases dated after {wanted}"
            if undated:
                note += f" ({len(undated)} release(s) without a date were left out)"
            return unreleased + newer, note
        key = documents.version_key(wanted)
        known = [r.version for r in published]
        if wanted.lstrip("vV") not in known and key is None:
            raise LookupError(f"unknown version {since!r}; the changelog has: {', '.join(known) or 'no releases'}")
        if key is not None and all(documents.version_key(r.version) for r in published):
            newer = [r for r in published if documents.version_key(r.version) > key]
        else:
            index = known.index(wanted.lstrip("vV"))
            newer = published[:index]
        return unreleased + newer, f"releases after {wanted.lstrip('vV')}"
