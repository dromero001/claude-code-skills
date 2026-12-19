#!/usr/bin/env python3
"""project-knowledge: an MCP server that gives coding agents a project's own knowledge.

Indexes a project's architecture decision records, design documents, domain glossary, working rules (CLAUDE.md,
AGENTS.md, CONTRIBUTING) and changelog, and serves them over the Model Context Protocol on stdio: search with
citations, decisions by number, glossary look-ups and checks, binding rules and recent changes. Python 3.9+ standard
library only; nothing to install.

    python server.py --root <project>              serve over stdio (what an MCP client runs)
    python server.py --root <project> --index      print what would be indexed, by kind, and exit
    python server.py --root <project> --search "money rounding"   one search from the command line, and exit

The root defaults to $PROJECT_KNOWLEDGE_ROOT, then $CLAUDE_PROJECT_DIR, then the current directory. Sources can be
tuned with a .project-knowledge.json in the root (see project_knowledge/sources.py). Optional embeddings re-ranking:
see project_knowledge/embeddings.py. Logs go to stderr; stdout carries only MCP messages.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from project_knowledge import NAME, VERSION  # noqa: E402
from project_knowledge.embeddings import Reranker  # noqa: E402
from project_knowledge.knowledge import KnowledgeBase  # noqa: E402
from project_knowledge.protocol import Dispatcher  # noqa: E402
from project_knowledge.sources import Sources  # noqa: E402
from project_knowledge.tools import search_knowledge  # noqa: E402


def default_root():
    return os.environ.get("PROJECT_KNOWLEDGE_ROOT") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()


def serve(kb, stdin, stdout, log):
    """Read one JSON-RPC message per line until end of input; write one response per line."""
    dispatcher = Dispatcher(kb, log)
    while True:
        raw = stdin.readline()
        if not raw:
            return  # the client closed our input: the stdio transport's shutdown signal
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        for out in dispatcher.handle_line(line):
            stdout.write(out.encode("utf-8") + b"\n")
            stdout.flush()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="server.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", default=None, help="project root (default: $PROJECT_KNOWLEDGE_ROOT, "
                                                     "$CLAUDE_PROJECT_DIR or the current directory)")
    parser.add_argument("--config", help="sources config (default: <root>/.project-knowledge.json if present)")
    parser.add_argument("--index", action="store_true", help="print the indexed files by kind and exit")
    parser.add_argument("--search", metavar="QUERY", help="run one search, print it and exit")
    parser.add_argument("--version", action="version", version=f"{NAME} {VERSION}")
    args = parser.parse_args(argv)

    root = os.path.abspath(args.root or default_root())
    try:
        kb = KnowledgeBase(root, Sources.load(root, args.config), Reranker.from_env(os.environ))
    except (OSError, ValueError) as error:
        print(f"{NAME}: cannot start: {error}", file=sys.stderr)
        return 2
    kb.refresh()

    if args.index or args.search:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows consoles default to a code page
    if args.index:
        for rel in sorted(kb.files, key=lambda r: (kb.files[r].kind, r)):
            entry = kb.files[rel]
            print(f"{entry.kind:10} {rel}  ({len(entry.chunks)} chunks)")
        print(f"{len(kb.files)} files: " + ", ".join(f"{k}={n}" for k, n in sorted(kb.summary().items())))
        return 0
    if args.search:
        print(search_knowledge(kb, args.search)[0])
        return 0

    counts = ", ".join(f"{k}={n}" for k, n in sorted(kb.summary().items())) or "nothing found"
    print(f"{NAME} {VERSION}: serving {root} ({counts})", file=sys.stderr)
    if kb.reranker:
        print(f"{NAME}: {kb.reranker.describe()}", file=sys.stderr)
    try:
        serve(kb, sys.stdin.buffer, sys.stdout.buffer, sys.stderr)
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
