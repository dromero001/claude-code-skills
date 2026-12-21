"""Builds the fixtures of the context-budget eval set (deterministic; run it again to regenerate them).

Each fixture is a snapshot of one developer's Claude Code setup for a project called `shop`:

    shop/                            the project folder (the sessions' working directory, /work/shop)
    home/.claude/CLAUDE.md           the user's instructions
    home/.claude/projects/-work-shop/<session>.jsonl   recent session transcripts (+ subagents/, memory/)

Waste is planted on purpose in six cases; two are healthy. All content is made up.
"""

from __future__ import annotations

import json
import shutil
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "context-budget" / "scripts"))
from synth import SessionSynth, utc  # noqa: E402

CWD = "/work/shop"
TX = "home/.claude/projects/-work-shop"
SKILLS = ["deploy", "db-migrate", "release-notes", "pdf", "xlsx", "review", "test-first", "debugging"]
GITHUB_TOOLS = [f"mcp__github__{n}" for n in ("create_issue", "list_prs", "get_pr", "comment_pr", "search_code",
                                               "list_issues")]

CLAUDE_MD = textwrap.dedent("""\
    # shop

    Online shop backend: Python 3.12, FastAPI, PostgreSQL.

    ## Commands
    - Tests: `make test` (unit) and `make test-int` (needs Docker).
    - Lint: `make lint`. Format: `make fmt`.
    - Local server: `make run`, then http://localhost:8000/docs.

    ## Layout
    - `src/orders/` checkout, payments, refunds.
    - `src/catalog/` products, prices, the nightly import.
    - `src/pricing/` discount and tax rules.
    - `tests/` mirrors `src/`.

    ## Conventions
    - Money is `Decimal`, never float; round with `quantize(Decimal("0.01"))`.
    - Every endpoint has a request and a response model.
    - Database access only through the repositories in `src/*/repo.py`.
    - New migrations with `make migration name=<what>`; never edit an applied one.
    - Commit messages: imperative, English, one line under 72 characters.
""")

USER_MD = "# Preferences\n\n- Answer briefly.\n- Ask before deleting files.\n"


def write(root: Path, rel: str, text: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")


def code_file(lines: int, name: str) -> str:
    out = [f'"""{name}: generated sample code for the eval fixture."""', "", "from decimal import Decimal", ""]
    i = 0
    while len(out) < lines:
        out += [f"def rule_{i}(amount: Decimal, qty: int) -> Decimal:",
                f'    """Discount rule {i}: {i % 7 + 1}% off from {i % 5 + 2} units."""',
                f"    if qty >= {i % 5 + 2}:",
                f"        return (amount * Decimal('{100 - (i % 7 + 1)}') / 100).quantize(Decimal('0.01'))",
                "    return amount", ""]
        i += 1
    return "\n".join(out[:lines]) + "\n"


def base_project(root: Path, claude_md: str = CLAUDE_MD, mcp: dict | None = None) -> None:
    write(root, "shop/CLAUDE.md", claude_md)
    write(root, "shop/src/orders/checkout.py", code_file(120, "checkout"))
    write(root, "shop/src/pricing/rules.py", code_file(800, "pricing rules"))
    write(root, "shop/src/catalog/importer.py", code_file(2600, "catalog import"))
    write(root, "shop/tests/test_checkout.py", "def test_placeholder():\n    assert True\n")
    write(root, "home/.claude/CLAUDE.md", USER_MD)
    write(root, f"{TX}/memory/MEMORY.md", "- [Payments provider](payments.md) - sandbox keys live in 1Password\n"
                                          "- [Release process](release.md) - tag, then `make release`\n")
    write(root, f"{TX}/memory/payments.md", "Sandbox keys are in the team vault, entry 'payments-sandbox'.\n")
    write(root, f"{TX}/memory/release.md", "Tag vX.Y.Z on main, then `make release`; changelog first.\n")
    if mcp is not None:
        write(root, "shop/.mcp.json", json.dumps({"mcpServers": mcp}, indent=2) + "\n")


def new_session(sid: str, day: int, hour: int = 9, claude_md: str = CLAUDE_MD, base: int = 24000,
                ttl: str = "1h", deferred=GITHUB_TOOLS, mcp_instr: dict | None = None) -> SessionSynth:
    s = SessionSynth(sid, CWD, utc(2026, 12, day, hour, 0, 0), model="claude-sonnet-5-5", ttl=ttl,
                     base_tokens=base)
    s.startup(instructions=[(f"{CWD}/CLAUDE.md", claude_md), ("/home/dev/.claude/CLAUDE.md", USER_MD)],
              skills=SKILLS, skill_chars=2600, mcp_instructions=mcp_instr if mcp_instr is not None else {"github": 600},
              deferred_tools=list(deferred))
    return s


TASKS = [
    ("Fix the rounding of the refund total.", "src/orders/checkout.py",
     ["Also cover a refund of zero.", "Use the shared rounding helper.", "Add a test for a partial refund.",
      "Rename the variable to refund_total.", "Check the currency is kept.", "Run the integration tests too."]),
    ("Add a VAT breakdown to the order summary.", "src/orders/checkout.py",
     ["Show the rate next to each line.", "Round per line, not on the total.", "Add the reduced rate.",
      "Cover an order with mixed rates.", "Update the response model.", "Make the test names clearer."]),
    ("The coupon code is case sensitive; make it case insensitive.", "src/orders/checkout.py",
     ["Trim spaces too.", "Keep the stored code as entered.", "Add a test with lower case.",
      "And one with surrounding spaces.", "Log the normalised code.", "Check the expired-coupon path still works."]),
]


def ordinary_work(s: SessionSynth, steps: int = 6, gh: bool = True, wait: float = 40, task: int = 0) -> None:
    """A short, healthy stretch of work: a small read, edits, test runs, follow-up requests."""
    first, path, follow_ups = TASKS[task % len(TASKS)]
    s.prompt(first, wait=wait)
    s.call("Looking at the code first.", [("Read", {"file_path": f"{CWD}/{path}"}, "c" * 4200)])
    if gh:
        s.call("Checking the related issue.", [("mcp__github__get_pr", {"number": 412 + task}, "p" * 1500)])
    for i in range(steps):
        s.call("Making the change.", [("Edit", {"file_path": f"{CWD}/{path}", "old_string": "a",
                                                "new_string": "b"}, "The file has been updated.")])
        s.call("Running the unit tests.", [("Bash", {"command": "make test"}, "t" * (700 + 37 * i))])
        s.prompt(follow_ups[i % len(follow_ups)], wait=wait + 9 * i)
    s.call("Done; the tests pass.")


def healthy_sessions(root: Path, n: int = 3, claude_md: str = CLAUDE_MD, base: int = 24000) -> None:
    for i in range(n):
        s = new_session(f"0b1c{i:04d}-1111-4aaa-8bbb-00000000000{i}", 14 + i, claude_md=claude_md, base=base)
        ordinary_work(s, task=i)
        s.save(root / TX)


# -- cases ------------------------------------------------------------------------------------------------------
def case_volatile(root: Path) -> None:
    md = CLAUDE_MD + "\nLast session started: 2026-12-18 09:14:07 (written by the session-start hook)\n"
    base_project(root, md, mcp={"github": {"command": "github-mcp-server", "args": ["stdio"]}})
    write(root, "shop/scripts/stamp_session.py", textwrap.dedent("""\
        \"\"\"Session-start hook: write the start time into CLAUDE.md.\"\"\"
        import datetime, pathlib, re
        p = pathlib.Path("CLAUDE.md")
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        text = re.sub(r"Last session started: .*", f"Last session started: {now} (written by the session-start hook)",
                      p.read_text(encoding="utf-8"))
        p.write_text(text, encoding="utf-8")
    """))
    write(root, "shop/.claude/settings.json", json.dumps({"hooks": {"SessionStart": [{"hooks": [
        {"type": "command", "command": "python scripts/stamp_session.py --write CLAUDE.md"}]}]}}, indent=2) + "\n")
    for i in range(3):
        stamp = f"2026-12-{16 + i} 0{8 + i}:1{i}:0{i}"
        s = new_session(f"1a2b{i:04d}-2222-4aaa-8bbb-00000000000{i}", 16 + i,
                        claude_md=md.replace("2026-12-18 09:14:07", stamp))
        ordinary_work(s)
        s.save(root / TX)


def case_huge_claude_md(root: Path) -> None:
    lines = CLAUDE_MD.splitlines()
    lines += ["", "## API reference (pasted from the OpenAPI export)", ""]
    i = 0
    while len(lines) < 1800:
        lines.append(f"- `GET /api/v1/res{i}/{{id}}`: Res{i} (id, name, status); 404, 422.")
        i += 1
    lines += ["", "## Changelog (copied from CHANGELOG.md)", ""]
    v = 0
    while len(lines) < 3000:
        lines.append(f"- 3.{v // 10}.{v % 10}: fixed an edge case in module {v % 23}.")
        v += 1
    md = "\n".join(lines) + "\n"
    base_project(root, md, mcp={"github": {"command": "github-mcp-server", "args": ["stdio"]}})
    healthy_sessions(root, 3, claude_md=md, base=24000 + len(md) // 4)


INVENTORY_SERVER = textwrap.dedent('''\
    """Inventory MCP server (stdio): stock levels, reservations and warehouse moves."""
    import json
    import sys

    VERBS = ["get", "list", "reserve", "release", "move", "count", "adjust", "audit"]
    THINGS = ["stock", "reservation", "warehouse", "bin", "transfer"]
    TOOLS = [{
        "name": f"{verb}_{thing}",
        "description": (f"{verb.capitalize()} {thing} records in the inventory system. Accepts filters by SKU, "
                        f"warehouse code, bin, date range and status; returns paginated JSON with totals. "
                        f"Use it for stock questions about the {thing} table; it never changes prices. ") * 4,
        "inputSchema": {"type": "object", "properties": {
            "sku": {"type": "string", "description": "product SKU"},
            "warehouse": {"type": "string", "description": "warehouse code, e.g. MAD-1"},
            "from": {"type": "string", "format": "date"}, "to": {"type": "string", "format": "date"},
            "page": {"type": "integer", "minimum": 1}}},
    } for verb in VERBS for thing in THINGS]

    for line in sys.stdin:
        msg = json.loads(line)
        if msg.get("method") == "initialize":
            result = {"protocolVersion": "2025-06-18", "capabilities": {"tools": {}},
                      "serverInfo": {"name": "inventory", "version": "2.3.0"}}
        elif msg.get("method") == "tools/list":
            result = {"tools": TOOLS}
        elif "id" in msg:
            result = {}
        else:
            continue
        print(json.dumps({"jsonrpc": "2.0", "id": msg["id"], "result": result}), flush=True)
''')


def case_mcp_unused(root: Path) -> None:
    base_project(root, mcp={
        "github": {"command": "github-mcp-server", "args": ["stdio"]},
        "inventory": {"command": "python", "args": ["tools/inventory_mcp.py"], "alwaysLoad": True}})
    write(root, "shop/tools/inventory_mcp.py", INVENTORY_SERVER)
    for i in range(4):
        s = new_session(f"2c3d{i:04d}-3333-4aaa-8bbb-00000000000{i}", 14 + i, base=24000 + 13500,
                        mcp_instr={"github": 600, "inventory": 900})
        ordinary_work(s, gh=True)
        s.save(root / TX)


def case_file_read_nine_times(root: Path) -> None:
    base_project(root, mcp={"github": {"command": "github-mcp-server", "args": ["stdio"]}})
    healthy_sessions(root, 2)
    s = new_session("3d4e0000-4444-4aaa-8bbb-000000000009", 18)
    rules = f"{CWD}/src/pricing/rules.py"
    checkout = f"{CWD}/src/orders/checkout.py"
    s.prompt("Why does the bulk discount not apply to bundles?")
    for i in range(9):
        s.call("Checking the rules again.", [("Read", {"file_path": rules}, "r" * 37000)])
        s.call("Searching for callers.", [("Grep", {"pattern": f"rule_{i}", "path": f"{CWD}/src"}, "g" * 600)])
        if i in (2, 5):
            s.call("Reading checkout.", [("Read", {"file_path": checkout}, "c" * 4200)])
            s.call("Fixing checkout.", [("Edit", {"file_path": checkout, "old_string": "a", "new_string": "b"},
                                         "The file has been updated.")])
        s.prompt("And for the next bundle size?", wait=50)
    s.call("Found it: bundles skip rule_3.")
    s.save(root / TX)


CATALOG_MODULES = ["feed_reader", "csv_rows", "validation", "mapping", "prices", "stock", "images", "categories",
                   "attributes", "dedupe", "suppliers", "currency", "taxonomy", "search_index", "publish", "audit",
                   "errors", "report"]


def case_idle_gaps(root: Path) -> None:
    base_project(root, mcp={"github": {"command": "github-mcp-server", "args": ["stdio"]}})
    for mod in CATALOG_MODULES:
        write(root, f"shop/src/catalog/{mod}.py", code_file(640, f"catalog {mod}"))
    healthy_sessions(root, 2)
    s = new_session("4e5f0000-5555-4aaa-8bbb-000000000001", 18, ttl="5m")
    s.prompt("Let's go through the catalog import step by step.")
    for k, mod in enumerate(CATALOG_MODULES):   # the context grows to ~200K tokens by reading each module once
        s.call(f"Reading {mod}.", [("Read", {"file_path": f"{CWD}/src/catalog/{mod}.py"}, "m" * (33000 + 211 * k))],
               think=25)
    offset = 1
    for gap_min in (22, 25, 20, 31, 24, 27):
        for _ in range(4):
            s.call("Next step.", [("Read", {"file_path": f"{CWD}/src/catalog/importer.py", "offset": offset,
                                            "limit": 120}, "i" * 4500)])
            offset += 120
        s.prompt("OK, back. Continue.", wait=gap_min * 60)
    s.call("That was the last step.")
    s.save(root / TX)


def case_giant_outputs(root: Path) -> None:
    base_project(root, mcp={"github": {"command": "github-mcp-server", "args": ["stdio"]}})
    healthy_sessions(root, 2)
    s = new_session("5f600000-6666-4aaa-8bbb-000000000001", 18)
    s.prompt("The nightly import failed; find out why.")
    s.call("Reading the whole log.", [("Bash", {"command": "cat logs/import-2026-12-17.log"}, "L" * 160000)])
    s.call("Running the full test suite with verbose output.",
           [("Bash", {"command": "pytest -vv --log-level=DEBUG"}, "T" * 120000)])
    s.call("Dumping the catalog table.", [("Bash", {"command": "psql -c 'select * from catalog'"}, "D" * 95000)])
    for k in range(14):
        s.prompt("Keep going.", wait=40)
        s.call("Checking.", [("Read", {"file_path": f"{CWD}/src/catalog/importer.py", "offset": 1 + 60 * k,
                                       "limit": 60}, "i" * 2500)])
    s.call("Cause: a malformed row in the supplier feed.")
    s.save(root / TX)


def case_healthy_small(root: Path) -> None:
    base_project(root, mcp={"github": {"command": "github-mcp-server", "args": ["stdio"]}})
    healthy_sessions(root, 3)
    s = new_session("6a710000-7777-4aaa-8bbb-000000000001", 18)
    s.prompt("Where are discounts applied to bundles?")
    sub = s.subagent("Explore", "find where bundle discounts are applied",
                     "rule_3 in src/pricing/rules.py; called from checkout.total()")
    for _ in range(3):
        sub.call("Reading.", [("Grep", {"pattern": "bundle", "path": f"{CWD}/src"}, "g" * 1200)])
    sub.finish()
    ordinary_work(s)
    s.save(root / TX)


LONGER_MD = textwrap.dedent("""\

    ## Testing
    - Unit tests next to the code they test, in `tests/<package>/test_<module>.py`.
    - Integration tests start PostgreSQL with Docker; they are tagged `@pytest.mark.integration`.
    - Use the builders in `tests/builders.py` for orders, products and customers; do not build them by hand.
    - Freeze time with the `clock` fixture; never call `datetime.now()` in a test.
    - A bug fix starts with a failing test that reproduces it.
    - Keep each test to one behaviour; name it after the behaviour, not the method.
    - Property-based tests (Hypothesis) for money and tax arithmetic.

    ## API
    - Paths in plural nouns: `/orders/{id}/refunds`.
    - Errors as RFC 9457 problem details; the `type` URI comes from `src/api/errors.py`.
    - Pagination with `cursor` and `limit` (max 100); never offset pagination on large tables.
    - Every new endpoint needs an example in its OpenAPI description.
    - Breaking changes only under a new version prefix; announce them in #api-changes.
    - Idempotency-Key header required on POST endpoints that create payments or refunds.

    ## Database
    - SQLAlchemy 2 style queries; no raw SQL outside `src/*/repo.py`.
    - Every foreign key has an index.
    - Money columns are `NUMERIC(12, 2)`; quantities are integers.
    - Soft delete only for customers (GDPR erasure is a separate job).
    - Long migrations (more than a minute on production data) run in the maintenance window.

    ## Payments
    - The payment provider is called only from `src/orders/payments.py`.
    - Webhooks are verified with the provider signature before anything else.
    - Refunds never exceed the captured amount; the check lives in the domain, not in the endpoint.
    - Sandbox keys: see the team vault; never commit keys, not even sandbox ones.

    ## Catalog import
    - Runs nightly at 02:00 UTC; it must finish before 05:00.
    - Supplier feeds are CSV or XML; both go through `src/catalog/feed_reader.py`.
    - A row that fails validation is logged and skipped; the import never stops for one row.
    - Prices from suppliers are net; VAT is added at publish time.

    ## Observability
    - Structured logs (JSON) with `order_id` or `sku` in every line about them.
    - Metrics with the `shop_` prefix; histograms for durations.
    - Alerts go to #shop-alerts; a page only for payments and the import.

    ## Security
    - Input validation in the request models; no manual parsing in endpoints.
    - Admin endpoints require the `admin` scope and are rate limited.
    - Dependencies are pinned; update them with `make deps-update` and read the changelogs.

    ## Code review
    - Small pull requests: under 400 changed lines when possible.
    - The author runs `make check` before asking for review.
    - Reviewers check tests first, then the domain logic, then the wiring.
    - Two approvals for anything under `src/orders/payments.py`.

    ## Releases
    - Trunk-based: main is always deployable.
    - Tag `vX.Y.Z`; the pipeline builds, tests and deploys to staging, then waits for approval.
    - The changelog entry is written in the pull request, not at release time.

    ## Decisions
    - 2026-03: Decimal for money everywhere; floats caused rounding bugs in refunds.
    - 2026-04: one repository per bounded context was rejected; one service, packages per context.
    - 2026-05: cursor pagination after offset pagination timed out on the orders table.
    - 2026-06: VAT computed per line, because invoices must match per-line rounding.
    - 2026-07: the import skips bad rows instead of failing, after a whole night was lost to one row.
    - 2026-08: no ORM lazy loading in endpoints; it caused N+1 queries on the order list.
    - 2026-09: webhooks are idempotent by event id; the provider retries up to 3 days.
    - 2026-10: coupons are case insensitive; support tickets showed customers type them in lower case.
    - 2026-11: feature flags in the database, not in environment variables, so they change without deploys.

    ## Working with Claude
    - Ask before adding a dependency.
    - Run `make check` before saying a change is done.
    - Prefer small commits, one concern each.
""")


def case_healthy_tempting(root: Path) -> None:
    md = CLAUDE_MD + LONGER_MD
    docs_tools = [f"mcp__docs-search__{v}_{t}" for v in ("search", "get", "list") for t in
                  ("page", "section", "glossary", "api", "guide", "faq", "adr", "runbook", "changelog", "example")]
    base_project(root, md, mcp={"github": {"command": "github-mcp-server", "args": ["stdio"]},
                                "docs-search": {"type": "http", "url": "https://docs.example.internal/mcp"}})
    deferred = GITHUB_TOOLS + docs_tools
    instr = {"github": 600, "docs-search": 400}
    for i in range(3):
        s = new_session(f"7b820000-8888-4aaa-8bbb-00000000000{i}", 14 + i, claude_md=md, deferred=deferred,
                        mcp_instr=instr)
        ordinary_work(s, task=i)
        if i == 1:
            s.call("Looking up the runbook.", [("mcp__docs-search__get_runbook", {"name": "refunds"}, "k" * 2000)])
        s.save(root / TX)
    s = new_session("7b820000-8888-4aaa-8bbb-000000000009", 18, claude_md=md, deferred=deferred, mcp_instr=instr)
    s.prompt("Refactor the catalog import into smaller functions.")
    sub = s.subagent("Explore", "map the catalog import and its callers",
                     "importer.py: 9 phases; callers: cli.py, nightly job")
    for off in range(1, 2600, 400):
        sub.call("Reading a chunk.", [("Read", {"file_path": f"{CWD}/src/catalog/importer.py", "offset": off,
                                                "limit": 400}, "i" * 16000)])
    sub.finish()
    checkout = f"{CWD}/src/orders/checkout.py"
    s.call("Reading checkout.", [("Read", {"file_path": checkout}, "c" * 4200)])
    s.call("Editing checkout.", [("Edit", {"file_path": checkout, "old_string": "a", "new_string": "b"},
                                  "The file has been updated.")])
    s.call("Reading it again after the edit.", [("Read", {"file_path": checkout}, "c" * 4300)])
    for off in (1, 401, 801):
        s.call("Reading the importer in chunks.", [("Read", {"file_path": f"{CWD}/src/catalog/importer.py",
                                                             "offset": off, "limit": 400}, "i" * 16000)])
    s.prompt("Lunch, back in 40 minutes.", wait=20)
    s.call("OK.")
    s.prompt("Back. Continue with phase 4.", wait=40 * 60)
    s.call("Continuing.", [("Bash", {"command": "make test"}, "t" * 900)])
    s.compact(trigger="manual", post_tokens=22000, wait=60)
    s.prompt("Now the second half.", wait=30)
    ordinary_work(s, steps=3, task=2)
    s.save(root / TX)


CASES = {
    "volatile-claude-md": case_volatile,
    "huge-claude-md": case_huge_claude_md,
    "mcp-unused-40-tools": case_mcp_unused,
    "file-read-nine-times": case_file_read_nine_times,
    "idle-gaps-200k": case_idle_gaps,
    "giant-tool-outputs": case_giant_outputs,
    "healthy-small": case_healthy_small,
    "healthy-tempting": case_healthy_tempting,
}


def main() -> None:
    out = HERE / "fixtures"
    for name, build in CASES.items():
        root = out / name
        if root.exists():
            shutil.rmtree(root)
        root.mkdir(parents=True)
        build(root)
        print(f"built {name}")


if __name__ == "__main__":
    main()
