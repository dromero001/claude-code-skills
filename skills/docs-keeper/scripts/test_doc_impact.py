"""Tests for doc_impact.py: diffs parsed, changes classified, and whole changes in small git repositories
mapped to the documents they should (or should not) touch. Run: python -m unittest -v"""
import json
import os
import sys
import textwrap
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doc_impact  # noqa: E402
from test_doc_map import Repo  # noqa: E402


def change(path, added=(), removed=(), status="modified"):
    return doc_impact.FileChange(path=path, status=status, added=list(added), removed=list(removed))


def labels_of(fc, root=None):
    doc_impact.classify(fc, {}, root)
    return fc.labels


class ParseDiff(unittest.TestCase):
    GIT_DIFF = textwrap.dedent("""\
        diff --git a/src/cli.py b/src/cli.py
        index 1111111..2222222 100644
        --- a/src/cli.py
        +++ b/src/cli.py
        @@ -1,4 +1,4 @@
         import argparse
        --- a removed line that looks like a header
        +++ an added line that looks like a header
         x = 1
        -y = 2
        +y = 3
        diff --git a/docs/new.md b/docs/new.md
        new file mode 100644
        --- /dev/null
        +++ b/docs/new.md
        @@ -0,0 +1 @@
        +# New
        diff --git a/old.txt b/old.txt
        deleted file mode 100644
        --- a/old.txt
        +++ /dev/null
        @@ -1 +0,0 @@
        -gone
        diff --git a/src/a.py b/src/b.py
        similarity index 100%
        rename from src/a.py
        rename to src/b.py
        diff --git a/logo.png b/logo.png
        Binary files a/logo.png and b/logo.png differ
        """)

    def test_a_git_diff_gives_one_change_per_file_with_its_status_and_lines(self):
        got = {c.path: c for c in doc_impact.parse_diff(self.GIT_DIFF)}
        self.assertEqual({p: c.status for p, c in got.items()},
                         {"src/cli.py": "modified", "docs/new.md": "added", "old.txt": "deleted",
                          "src/b.py": "renamed", "logo.png": "modified"})
        self.assertEqual(got["src/cli.py"].removed, ["-- a removed line that looks like a header", "y = 2"])
        self.assertEqual(got["src/cli.py"].added, ["++ an added line that looks like a header", "y = 3"])
        self.assertEqual(got["src/b.py"].old_path, "src/a.py")
        self.assertTrue(got["logo.png"].binary)

    def test_a_plain_unified_diff_without_git_headers(self):
        text = "--- a/app.py\t2026-01-01\n+++ b/app.py\t2026-01-02\n@@ -1 +1 @@\n-a = 1\n+a = 2\n" \
               "--- a/lib.py\n+++ b/lib.py\n@@ -1,0 +2 @@\n+b = 1\n"
        got = doc_impact.parse_diff(text)
        self.assertEqual([(c.path, c.removed, c.added) for c in got],
                         [("app.py", ["a = 1"], ["a = 2"]), ("lib.py", [], ["b = 1"])])


class Classify(unittest.TestCase):
    def test_tests_and_documents(self):
        self.assertEqual(labels_of(change("tests/test_x.py", ["def test_a(): pass"])), ["test-only"])
        self.assertEqual(labels_of(change("src/test/kotlin/AccountTest.kt", ["@Test fun a() {}"])), ["test-only"])
        self.assertEqual(labels_of(change("web/cart.spec.ts", ["it('adds', () => {})"])), ["test-only"])
        self.assertEqual(labels_of(change("docs/usage.md", ["more"])), ["docs-only"])

    def test_dependencies_in_several_ecosystems(self):
        fc = change("requirements.txt", ["requests>=2.31"])
        self.assertEqual(labels_of(fc), ["new dependency"])
        self.assertIn("adds dependency `requests`", fc.evidence[0])
        fc = change("package.json", ['    "zod": "^3.22.0",'])
        labels_of(fc)
        self.assertIn("`zod`", fc.evidence[0])
        fc = change("build.gradle.kts", ['    testImplementation("io.mockk:mockk:1.13.8")'])
        labels_of(fc)
        self.assertTrue(fc.evidence[0].startswith("adds development/test dependency"))

    def test_command_line_options_settings_and_routes(self):
        fc = change("src/tool/cli.py", ['    parser.add_argument("--format", choices=["csv", "json"])'])
        self.assertEqual(labels_of(fc), ["cli change"])
        fc = change("src/tool/settings.py", ['TIMEOUT = int(os.environ.get("TOOL_TIMEOUT", "30"))'])
        self.assertEqual(labels_of(fc), ["config change"])
        self.assertIn("`TOOL_TIMEOUT`", fc.evidence[0])
        fc = change("src/api/routes.py", ['@app.get("/invoices/{id}")', "def get_invoice(id):"])
        self.assertEqual(labels_of(fc), ["api change"])
        fc = change("src/lib.py", removed=["def export_csv(rows):"])
        self.assertEqual(labels_of(fc), ["api change"])

    def test_a_quoted_flag_is_an_option_only_where_the_file_parses_its_own_command_line(self):
        self.assertEqual(labels_of(change("src/runner.py", ['    cmd = ["git", "--no-pager", "log"]'])),
                         ["refactor/internal"])
        self.assertEqual(labels_of(change("src/main.py", ["import sys", 'if "--verbose" in sys.argv:'])),
                         ["cli change"])

    def test_infrastructure_domain_terms_values_and_plain_refactors(self):
        self.assertEqual(labels_of(change("src/store.py", ["import sqlite3"], ["import json"])),
                         ["architectural decision"])
        fc = change("src/shop/domain/hold.py", ["class StockHold:", "    pass"], status="added")
        self.assertIn("new domain term", labels_of(fc))
        self.assertEqual(labels_of(change("src/shop/domain/repo.py", ["class HoldRepository:"])), ["refactor/internal"])
        fc = change("src/retry.py", ["MAX_RETRIES = 5"], ["MAX_RETRIES = 3"])
        self.assertEqual(labels_of(fc), ["behaviour change"])
        self.assertIn("`MAX_RETRIES = 3` → `MAX_RETRIES = 5`", fc.evidence[0])
        self.assertEqual(labels_of(change("src/report.py", ["    return _split_fields(row)"],
                                          ["    return _parse_row(row)"])), ["refactor/internal"])

    def test_ops_and_config_files(self):
        self.assertEqual(labels_of(change("Dockerfile", ["EXPOSE 8080"])), ["operational change"])
        self.assertEqual(labels_of(change(".github/workflows/ci.yml", ["  run: make"])), ["operational change"])
        self.assertEqual(labels_of(change("db/migrations/V3__add_hold.sql", ["CREATE TABLE hold();"])),
                         ["operational change"])
        fc = change("config/app.yaml", ["timeout_seconds: 30"], ["timeout: 30"])
        self.assertEqual(labels_of(fc), ["config change"])
        self.assertIn("new keys `timeout_seconds`", fc.evidence[0])


# A small command-line tool with documentation in two languages, a changelog and a configuration reference.
BASE = {
    "README.md": """\
        # invoicer

        Turns orders into invoices.

        ## Requirements

        Python 3.10 or newer, no third-party packages.

        ## Usage

        ```
        invoicer orders.csv --output invoices/
        ```

        `--output` sets the folder for the invoices.

        ## Known issues

        - Orders dated before 1970 are rejected.
        """,
    "LEEME.md": """\
        # invoicer

        Convierte pedidos en facturas.

        ## Requisitos

        Python 3.10 o posterior, sin paquetes de terceros.

        ## Uso

        ```
        invoicer orders.csv --output invoices/
        ```

        `--output` indica la carpeta de las facturas.
        """,
    "CHANGELOG.md": "# Changelog\n\n## [Unreleased]\n\n## [1.0.0] - 2026-11-01\n\n- First release.\n",
    "docs/configuration.md": """\
        # Configuration

        Settings are read from `invoicer.toml`.

        | Key | Meaning | Default |
        |---|---|---|
        | `timeout` | seconds to wait for the tax service | 30 |
        | `currency` | ISO code used on every invoice | EUR |
        """,
    "docs/GLOSSARY.md": "# Glossary\n\n### Invoice\n**Means:** the document a customer pays.\n",
    "docs/adr/0001-store-invoices-as-json.md": "# 1. Store invoices as JSON files\n\nAccepted.\n",
    "requirements.txt": "",
    "invoicer/cli.py": """\
        import argparse

        from invoicer.render import render_invoice


        def main(argv=None):
            parser = argparse.ArgumentParser()
            parser.add_argument("orders")
            parser.add_argument("--output", default="invoices")
            args = parser.parse_args(argv)
            return render_invoice(args.orders, args.output)
        """,
    "invoicer/render.py": """\
        import json


        def render_invoice(orders, output):
            return json.dumps({"orders": orders, "output": output, "rows": _parse_row(orders)})


        def _parse_row(row):
            return row.split(",")
        """,
    "invoicer/settings.py": """\
        def load(config):
            return {"timeout": config.get("timeout", 30), "currency": config.get("currency", "EUR")}
        """,
    "invoicer/dates.py": """\
        def parse_order_date(text):
            year = int(text[:4])
            if year < 1970:
                raise ValueError("orders before 1970 are not supported")
            return text
        """,
    "invoicer/domain/order.py": "class Order:\n    pass\n",
    "tests/test_render.py": "from invoicer.render import render_invoice\n",
}
BASE = {k: textwrap.dedent(v) for k, v in BASE.items()}


class WholeChanges(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.addCleanup(self.r.cleanup)
        self.r.commit("1.0.0", BASE)

    def analyse(self, message, files, **kw):
        self.r.commit(message, files)
        return doc_impact.analyse(self.r.root, write_cache=False, **kw)

    def docs(self, result):
        return {c["doc"]: c for c in result["candidates"]}

    def test_a_new_option_points_at_the_usage_sections_of_both_languages_and_the_changelog(self):
        cli = BASE["invoicer/cli.py"].replace(
            '    parser.add_argument("--output", default="invoices")\n',
            '    parser.add_argument("--output", default="invoices")\n'
            '    parser.add_argument("--format", choices=["json", "csv"], default="json")\n')
        r = self.analyse("Add --format to choose csv output", {"invoicer/cli.py": cli})
        self.assertEqual(r["recommendation"], "update docs")
        self.assertIn("cli change", r["labels"])
        docs = self.docs(r)
        self.assertEqual(sorted(docs), ["CHANGELOG.md", "LEEME.md", "README.md"])
        self.assertIn("Usage", docs["README.md"]["sections"])
        self.assertIn("Uso", docs["LEEME.md"]["sections"])
        self.assertTrue(docs["CHANGELOG.md"]["action"].startswith("add entry under Unreleased › Added"))

    def test_a_renamed_setting_flags_the_reference_that_names_the_old_key(self):
        settings = BASE["invoicer/settings.py"].replace('config.get("timeout", 30)', 'config.get("timeout_seconds", 30)')
        r = self.analyse("Rename timeout to timeout_seconds", {"invoicer/settings.py": settings})
        docs = self.docs(r)
        self.assertEqual(docs["docs/configuration.md"]["confidence"], "high")
        self.assertIn("mentions `timeout`", docs["docs/configuration.md"]["reasons"][0])
        self.assertIn("CHANGELOG.md", docs)

    def test_a_private_refactor_needs_no_documentation(self):
        render = BASE["invoicer/render.py"].replace("_parse_row", "_split_fields")
        r = self.analyse("Rename a private helper", {"invoicer/render.py": render})
        self.assertEqual(r["recommendation"], "no documentation needed")
        self.assertEqual(r["candidates"], [])
        self.assertIn("internal change", r["why"])

    def test_tests_alone_need_no_documentation(self):
        r = self.analyse("More tests", {"tests/test_render.py": BASE["tests/test_render.py"] + "\n\ndef test_x():\n    pass\n"})
        self.assertEqual((r["recommendation"], r["why"]), ("no documentation needed", "only tests changed"))

    def test_a_runtime_dependency_points_at_the_requirements_section(self):
        r = self.analyse("Fetch tax rates over HTTP", {"requirements.txt": "requests>=2.31\n"})
        docs = self.docs(r)
        self.assertIn("Requirements", docs["README.md"]["sections"])
        self.assertIn("LEEME.md", docs)

    def test_a_new_domain_type_is_proposed_for_the_glossary_with_a_question(self):
        r = self.analyse("Credit notes", {"invoicer/domain/credit_note.py": "class CreditNote:\n    pass\n"})
        docs = self.docs(r)
        self.assertEqual(docs["docs/GLOSSARY.md"]["action"], "add entry (ask the user for the meaning)")
        self.assertIn("`CreditNote`", docs["docs/GLOSSARY.md"]["reasons"][0])

    def test_new_infrastructure_suggests_an_adr_only_as_an_option(self):
        render = BASE["invoicer/render.py"].replace("import json", "import sqlite3")
        r = self.analyse("Store invoices in SQLite", {"invoicer/render.py": render})
        docs = self.docs(r)
        self.assertEqual(docs["docs/adr/"]["action"], "new ADR (only if this is a real decision)")
        self.assertIn("sqlite3", docs["docs/adr/"]["reasons"][0])

    def test_a_bug_fix_points_at_the_known_issue_it_resolves_and_the_changelog(self):
        dates = BASE["invoicer/dates.py"].replace(
            '    if year < 1970:\n        raise ValueError("orders before 1970 are not supported")\n', "")
        r = self.analyse("fix: accept orders dated before 1970", {"invoicer/dates.py": dates})
        self.assertIn("bug fix", r["labels"])
        docs = self.docs(r)
        self.assertIn("Known issues", docs["README.md"]["sections"])
        self.assertIn("› Fixed", docs["CHANGELOG.md"]["action"])

    def test_a_changed_default_finds_the_line_that_states_the_old_value(self):
        settings = BASE["invoicer/settings.py"].replace('config.get("timeout", 30)', 'config.get("timeout", 60)')
        r = self.analyse("Wait longer for the tax service", {"invoicer/settings.py": settings})
        docs = self.docs(r)
        self.assertIn("states `30` (now `60`)", " ".join(docs["docs/configuration.md"]["reasons"]))

    def test_a_document_already_changed_in_the_same_change_is_marked(self):
        settings = BASE["invoicer/settings.py"].replace('config.get("timeout", 30)', 'config.get("timeout_seconds", 30)')
        conf = BASE["docs/configuration.md"].replace("`timeout`", "`timeout_seconds`")
        r = self.analyse("Rename timeout", {"invoicer/settings.py": settings, "docs/configuration.md": conf})
        conf_doc = self.docs(r)["docs/configuration.md"]
        self.assertTrue(conf_doc["already_changed"])
        self.assertNotIn("high", conf_doc["confidence"])
        self.assertFalse(self.docs(r)["CHANGELOG.md"]["already_changed"])


class Ranges(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.addCleanup(self.r.cleanup)
        self.r.commit("1.0.0", BASE)

    def test_the_default_is_the_last_commit_then_everything_since_the_checkpoint(self):
        self.r.commit("tests", {"tests/test_a.py": "def test_a():\n    pass\n"})
        r = doc_impact.analyse(self.r.root, write_cache=False)
        self.assertEqual(r["source"], "last commit (no checkpoint yet) + working tree")
        self.assertEqual([c["file"] for c in r["changes"]], ["tests/test_a.py"])

        doc_impact.record_checkpoint(self.r.root, note="docs settled")
        self.assertEqual(doc_impact.analyse(self.r.root, write_cache=False)["recommendation"], "nothing to judge")

        self.r.commit("one", {"tests/test_b.py": "def test_b():\n    pass\n"})
        self.r.commit("two", {"requirements.txt": "requests\n"})
        self.r.write({"notes.py": "TODO = 1\n"})  # untracked files are part of the change too
        r = doc_impact.analyse(self.r.root, write_cache=False)
        self.assertTrue(r["source"].startswith("since checkpoint "))
        self.assertEqual(sorted(c["file"] for c in r["changes"]), ["notes.py", "requirements.txt", "tests/test_b.py"])
        self.assertIn("one", r["messages"])

    def test_an_explicit_range_and_a_diff_file(self):
        self.r.commit("tests", {"tests/test_a.py": "def test_a():\n    pass\n"})
        r = doc_impact.analyse(self.r.root, rev_range="HEAD~1..HEAD", write_cache=False)
        self.assertEqual([c["file"] for c in r["changes"]], ["tests/test_a.py"])
        diff = self.r.root / "change.diff"
        diff.write_text(self.r.git("diff", "HEAD~1", "HEAD"), encoding="utf-8")
        r = doc_impact.analyse(self.r.root, diff_file=str(diff), message="tests only", write_cache=False)
        self.assertEqual(r["recommendation"], "no documentation needed")

    def test_the_files_the_change_was_handed_in_are_never_candidates(self):
        r = Repo({**BASE, "invoicer/settings.py": BASE["invoicer/settings.py"].replace('"timeout"', '"timeout_s"')},
                 git=False)
        self.addCleanup(r.cleanup)
        (r.root / "CHANGE.md").write_text("# Change\n\nRenames `timeout`.\n", encoding="utf-8")
        (r.root / "CHANGE.diff").write_text(
            '--- a/invoicer/settings.py\n+++ b/invoicer/settings.py\n@@ -1,2 +1,2 @@\n def load(config):\n'
            '-    return {"timeout": config.get("timeout", 30)}\n+    return {"timeout_s": config.get("timeout_s", 30)}\n',
            encoding="utf-8")
        result = doc_impact.analyse(r.root, diff_file=str(r.root / "CHANGE.diff"),
                                    message_file=str(r.root / "CHANGE.md"), write_cache=False)
        docs = {c["doc"] for c in result["candidates"]}
        self.assertIn("docs/configuration.md", docs)
        self.assertNotIn("CHANGE.md", docs)

    def test_development_tool_bumps_are_not_news_for_users(self):
        r = Repo({**BASE, "requirements-dev.txt": "pytest==8.3.4\n"}, git=False)
        self.addCleanup(r.cleanup)
        diff = r.root / "dev.diff"
        diff.write_text("--- a/requirements-dev.txt\n+++ b/requirements-dev.txt\n@@ -1 +1 @@\n-pytest==8.2.0\n"
                        "+pytest==8.3.4\n", encoding="utf-8")
        result = doc_impact.analyse(r.root, diff_file=str(diff), write_cache=False)
        self.assertEqual((result["recommendation"], result["candidates"]), ("no documentation needed", []))

    def test_a_diff_file_kept_in_the_project_does_not_count_as_code(self):
        r = Repo({**BASE, "invoicer/render.py": BASE["invoicer/render.py"].replace("render_invoice", "render_pdf")},
                 git=False)
        self.addCleanup(r.cleanup)
        r.write({"docs/howto.md": "# How to\n\nCall `render_invoice(orders, output)`.\n"})
        diff = r.root / "CHANGE.diff"
        diff.write_text("--- a/invoicer/render.py\n+++ b/invoicer/render.py\n@@ -1 +1 @@\n"
                        "-def render_invoice(orders, output):\n+def render_pdf(orders, output):\n", encoding="utf-8")
        for rel in ("invoicer/cli.py", "tests/test_render.py"):
            (r.root / rel).write_text("from invoicer.render import render_pdf\n", encoding="utf-8")
        result = doc_impact.analyse(r.root, diff_file=str(diff), write_cache=False)
        docs = {c["doc"]: c for c in result["candidates"]}
        self.assertIn("mentions `render_invoice`", docs["docs/howto.md"]["reasons"][0])

    def test_a_bug_fix_with_no_changelog_or_known_issue_is_left_to_judgement(self):
        r = Repo({"README.md": "# calc\n\nAdds numbers.\n", "calc.py": "def add(a, b):\n    return a - b\n"}, git=False)
        self.addCleanup(r.cleanup)
        diff = r.root / "fix.diff"
        diff.write_text("--- a/calc.py\n+++ b/calc.py\n@@ -1,2 +1,2 @@\n def add(a, b):\n-    return a - b\n"
                        "+    return a + b\n", encoding="utf-8")
        result = doc_impact.analyse(r.root, diff_file=str(diff), message="fix: add subtracted", write_cache=False)
        self.assertEqual(result["recommendation"], "review")
        self.assertIn("usually nothing to document", result["why"])

    def test_a_diff_file_works_without_git(self):
        r = Repo(BASE, git=False)
        self.addCleanup(r.cleanup)
        diff = r.root / "change.diff"
        diff.write_text("--- a/requirements.txt\n+++ b/requirements.txt\n@@ -0,0 +1 @@\n+requests>=2\n", encoding="utf-8")
        result = doc_impact.analyse(r.root, diff_file=str(diff), write_cache=False)
        self.assertIn("README.md", {c["doc"] for c in result["candidates"]})


class Cli(unittest.TestCase):
    def test_record_checkpoint_json_and_markdown(self):
        r = Repo()
        self.addCleanup(r.cleanup)
        r.commit("1.0.0", BASE)
        self.assertEqual(doc_impact.main([str(r.root), "--record-checkpoint", "--note", "first"]), 0)
        cp = json.loads((r.root / ".docs-keeper" / "checkpoint.json").read_text(encoding="utf-8"))
        self.assertEqual((cp["commit"], cp["note"]), (r.git("rev-parse", "HEAD").strip(), "first"))
        r.commit("dep", {"requirements.txt": "requests\n"})
        out = r.root / "impact.json"
        self.assertEqual(doc_impact.main([str(r.root), "--json", str(out), "--no-write"]), 0)
        result = json.loads(out.read_text(encoding="utf-8"))
        text = doc_impact.markdown(result)
        self.assertIn("**Recommendation: UPDATE DOCS**", text)
        self.assertIn("| `README.md` |", text)


if __name__ == "__main__":
    unittest.main()
