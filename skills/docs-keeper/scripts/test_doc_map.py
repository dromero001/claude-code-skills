"""Tests for doc_map.py: small projects built in temporary folders, most of them git repositories with a
history. Run: python -m unittest -v"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doc_map  # noqa: E402

GIT_ENV = {**os.environ, "GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.com",
           "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.com"}


class Repo:
    """A throw-away project folder, optionally a git repository."""

    def __init__(self, files: dict[str, str] | None = None, git: bool = True):
        self.root = Path(tempfile.mkdtemp(prefix="docs-keeper-"))
        self.git_enabled = git
        if git:
            self.git("init", "-q", "-b", "main")
            self.git("config", "core.autocrlf", "false")
        if files:
            self.write(files)

    def git(self, *args: str) -> str:
        p = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, text=True, env=GIT_ENV,
                           encoding="utf-8")
        if p.returncode != 0:
            raise RuntimeError(p.stderr)
        return p.stdout

    def write(self, files: dict[str, str | None]) -> None:
        for rel, text in files.items():
            path = self.root / rel
            if text is None:
                path.unlink()
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(text), encoding="utf-8")

    def commit(self, message: str, files: dict[str, str | None] | None = None) -> str:
        if files:
            self.write(files)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD").strip()

    def cleanup(self):
        shutil.rmtree(self.root, ignore_errors=True)


def problems(m, kind):
    return sorted((p["doc"], p["detail"]) for p in m["problems"] if p["type"] == kind)


class Discovery(unittest.TestCase):
    def test_documents_are_found_and_classified_by_kind(self):
        r = Repo({
            "README.md": "# Tool\n", "LEEME.md": "# Herramienta\n", "CHANGELOG.md": "# Changelog\n",
            "CONTRIBUTING.md": "# Contributing\n", "LICENSE": "MIT\n", "requirements.txt": "requests\n",
            "docs/adr/0001-use-json-files.md": "# 1. Use JSON files\n", "docs/GLOSSARY.md": "# Glossary\n",
            "docs/runbook.md": "# Runbook\n", "docs/configuration.md": "# Configuration\n",
            "docs/architecture.md": "# Architecture\n", "docs/howto.md": "# How to\n",
            "docs/progress/2026-12-01.md": "# Progress\n", "src/billing/README.md": "# Billing\n",
            "CLAUDE.md": "# Rules\n", "tests/fixtures/sample/README.md": "# Sample\n", "src/app.py": "x = 1\n",
        }, git=False)
        self.addCleanup(r.cleanup)
        kinds = {d["path"]: d["kind"] for d in doc_map.build(r.root)["docs"]}
        self.assertEqual(kinds, {
            "README.md": "readme", "LEEME.md": "readme", "CHANGELOG.md": "changelog",
            "CONTRIBUTING.md": "contributing", "docs/adr/0001-use-json-files.md": "adr",
            "docs/GLOSSARY.md": "glossary", "docs/runbook.md": "runbook", "docs/configuration.md": "reference",
            "docs/architecture.md": "architecture", "docs/howto.md": "guide",
            "docs/progress/2026-12-01.md": "journal", "src/billing/README.md": "module-readme",
            "CLAUDE.md": "agent-instructions"})

    def test_language_counterparts_by_name_suffix_and_folder(self):
        r = Repo({"README.md": "# A\n", "LEEME.md": "# A\n", "docs/guide.md": "# G\n", "docs/guide.es.md": "# G\n",
                  "docs/en/setup.md": "# S\n", "docs/es/setup.md": "# S\n", "docs/alone.md": "# Alone\n"}, git=False)
        self.addCleanup(r.cleanup)
        docs = {d["path"]: d for d in doc_map.build(r.root)["docs"]}
        self.assertEqual(docs["README.md"]["counterparts"], ["LEEME.md"])
        self.assertEqual(docs["docs/guide.es.md"]["counterparts"], ["docs/guide.md"])
        self.assertEqual(docs["docs/en/setup.md"]["counterparts"], ["docs/es/setup.md"])
        self.assertEqual(docs["docs/alone.md"]["counterparts"], [])
        self.assertEqual((docs["LEEME.md"]["lang"], docs["docs/es/setup.md"]["lang"]), ("es", "es"))

    def test_language_is_detected_from_the_text_when_the_name_does_not_say(self):
        en = "This tool reads the files of the project and it writes a report that is easy to read for the team. " * 3
        es = "Esta herramienta lee los ficheros del proyecto y escribe un informe que es fácil de leer para el equipo. " * 3
        r = Repo({"docs/a.md": "# A\n\n" + en, "docs/b.md": "# B\n\n" + es}, git=False)
        self.addCleanup(r.cleanup)
        langs = {d["path"]: d["lang"] for d in doc_map.build(r.root)["docs"]}
        self.assertEqual(langs, {"docs/a.md": "en", "docs/b.md": "es"})

    def test_purpose_comes_from_the_headings(self):
        r = Repo({"README.md": "# Invoice tool\n\nText.\n\n## Usage\n\n```\n# not a heading\n```\n\n## Configuration\n"},
                 git=False)
        self.addCleanup(r.cleanup)
        d = doc_map.build(r.root)["docs"][0]
        self.assertEqual((d["title"], d["headings"]), ("Invoice tool", ["Invoice tool", "Usage", "Configuration"]))


class Problems(unittest.TestCase):
    def test_broken_links_and_anchors_are_reported_and_good_ones_are_not(self):
        r = Repo({
            "README.md": """\
                # Tool
                See [setup](docs/setup.md#first-steps), [missing](docs/nope.md), [bad anchor](docs/setup.md#nowhere),
                [site](https://example.com) and [top](#tool).

                [ref]: docs/gone.md
                """,
            "docs/setup.md": "# Setup\n\n## First steps\n",
        }, git=False)
        self.addCleanup(r.cleanup)
        m = doc_map.build(r.root)
        self.assertEqual(problems(m, "broken-link"), [("README.md", "docs/gone.md"), ("README.md", "docs/nope.md")])
        self.assertEqual(problems(m, "broken-anchor"), [("README.md", "docs/setup.md#nowhere")])

    def test_mentions_of_paths_and_identifiers_that_no_longer_exist(self):
        r = Repo({
            "src/billing/invoice.py": "def render_invoice(order):\n    return order\n",
            "docs/billing.md": """\
                # Billing
                `render_invoice()` lives in `src/billing/invoice.py`; totals come from `compute_totals` in
                `src/billing/totals.py`. Run it with `tool --dry-run`. Plain words like `invoice` are not checked.
                """,
            "CHANGELOG.md": "# Changelog\n\n- Removed `old_function` from `src/billing/legacy.py`.\n",
        }, git=False)
        self.addCleanup(r.cleanup)
        m = doc_map.build(r.root)
        self.assertEqual(problems(m, "missing-path"), [("docs/billing.md", "src/billing/totals.py")])
        self.assertEqual(problems(m, "missing-identifier"),
                         [("docs/billing.md", "--dry-run"), ("docs/billing.md", "compute_totals")])
        doc = next(d for d in m["docs"] if d["path"] == "docs/billing.md")
        self.assertEqual(doc["code_refs"], ["src/billing/invoice.py"])

    def test_without_git_there_is_no_history_and_a_note_says_so(self):
        r = Repo({"README.md": "# A\n"}, git=False)
        self.addCleanup(r.cleanup)
        m = doc_map.build(r.root)
        self.assertFalse(m["git"])
        self.assertIsNone(m["docs"][0]["last_commit"])
        self.assertTrue(any("not a git repository" in n for n in m["notes"]))


class History(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.addCleanup(self.r.cleanup)
        self.r.commit("first", {
            "src/report.py": "def build_report(rows):\n    return rows\n",
            "tests/test_report.py": "from src.report import build_report\n",
            "docs/report.md": "# Report\n\n`build_report` turns rows into a report.\n",
            "README.md": "# Tool\n", "LEEME.md": "# Herramienta\n",
        })

    def stale(self):
        return [p for p in doc_map.build(self.r.root)["problems"] if p["type"] == "stale"]

    def test_a_document_whose_code_changed_after_it_is_probably_stale(self):
        sha = self.r.commit("sort the report", {"src/report.py": "def build_report(rows):\n    return sorted(rows)\n"})
        [p] = self.stale()
        self.assertEqual(p["doc"], "docs/report.md")
        self.assertEqual([(c["file"], c["commits"], c["last"]) for c in p["changed"]],
                         [("src/report.py", 1, sha[:10] + " sort the report")])

    def test_updating_the_document_clears_it_and_test_changes_never_stale_anything(self):
        self.r.commit("sort", {"src/report.py": "def build_report(rows):\n    return sorted(rows)\n"})
        self.r.commit("docs", {"docs/report.md": "# Report\n\n`build_report` returns the rows sorted.\n"})
        self.r.commit("more tests", {"tests/test_report.py": "from src.report import build_report\n# more\n"})
        self.assertEqual(self.stale(), [])

    def test_uncommitted_code_changes_count_too(self):
        self.r.write({"src/report.py": "def build_report(rows):\n    return list(reversed(rows))\n"})
        [p] = self.stale()
        self.assertTrue(p["changed"][0]["uncommitted"])

    def test_the_last_commit_of_each_document_is_recorded(self):
        sha = self.r.commit("docs: explain", {"docs/report.md": "# Report\n\nMore.\n"})
        doc = next(d for d in doc_map.build(self.r.root)["docs"] if d["path"] == "docs/report.md")
        self.assertEqual((doc["last_commit"]["sha"], doc["last_commit"]["subject"]), (sha[:10], "docs: explain"))

    def test_a_counterpart_left_behind_is_reported(self):
        self.r.commit("readme: usage", {"README.md": "# Tool\n\n## Usage\n"})
        self.assertEqual(problems(doc_map.build(self.r.root), "pair-drift"),
                         [("LEEME.md", "README.md changed after it (1 commit(s))")])
        self.r.commit("leeme: uso", {"LEEME.md": "# Herramienta\n\n## Uso\n"})
        self.assertEqual(problems(doc_map.build(self.r.root), "pair-drift"), [])


class Cache(unittest.TestCase):
    def test_the_cache_is_reused_until_head_or_the_working_tree_changes(self):
        r = Repo()
        self.addCleanup(r.cleanup)
        r.commit("first", {"README.md": "# A\n", "src/a.py": "x = 1\n"})
        m1, reused1 = doc_map.load_or_build(r.root)
        self.assertFalse(reused1)
        self.assertTrue((r.root / ".docs-keeper" / "doc-map.json").is_file())
        _, reused2 = doc_map.load_or_build(r.root)
        self.assertTrue(reused2, "writing the cache must not invalidate it")
        r.write({"src/a.py": "x = 2\n"})
        _, reused3 = doc_map.load_or_build(r.root)
        self.assertFalse(reused3)
        r.commit("second")
        m4, reused4 = doc_map.load_or_build(r.root)
        self.assertFalse(reused4)
        self.assertNotEqual(m1["head"], m4["head"])

    def test_the_cache_folder_is_not_documentation_or_code(self):
        r = Repo()
        self.addCleanup(r.cleanup)
        r.commit("first", {"README.md": "# A\n"})
        doc_map.load_or_build(r.root)
        m, _ = doc_map.load_or_build(r.root, refresh=True)
        self.assertEqual([d["path"] for d in m["docs"]], ["README.md"])


class Cli(unittest.TestCase):
    def test_the_summary_and_the_json(self):
        r = Repo({"README.md": "# Tool\n\nSee [x](missing.md).\n", "LEEME.md": "# Herramienta\n"}, git=False)
        self.addCleanup(r.cleanup)
        out = Path(r.root / "map.json")
        summary = doc_map.markdown(doc_map.build(r.root))
        self.assertIn("# Documentation map", summary)
        self.assertIn("LEEME.md ↔ README.md", summary)
        self.assertIn("## Broken links (1)", summary)
        self.assertEqual(doc_map.main([str(r.root), "--json", str(out), "--no-write"]), 0)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["schema"], doc_map.SCHEMA)
        self.assertFalse((r.root / ".docs-keeper").exists())


if __name__ == "__main__":
    unittest.main()
