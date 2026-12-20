"""Tests for documentation that lives outside the repository: the sources configuration, pages read through
a connector (entry files) and exported snapshots (Notion Markdown, Confluence HTML). Run: python -m unittest -v"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doc_impact  # noqa: E402
import doc_map  # noqa: E402
from test_doc_map import Repo  # noqa: E402

CODE = {
    "src/billing/invoice.py": "def render_invoice(order):\n    return order\n",
    "README.md": "# Billing\n\nSee the team wiki for operations.\n",
}
NOTION = {"sources": [{"type": "repo"}, {"type": "notion", "name": "team-wiki", "roots": ["8a1f0c2e"]}]}


def entries_file(repo, entries, name=".docs-keeper/external.json"):
    path = repo.root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"entries": entries}), encoding="utf-8")
    return path


def page(**kw):
    base = {"source": "team-wiki", "title": "Billing runbook", "url": "https://www.notion.so/Billing-runbook-8a1f",
            "id": "8a1f", "last_edited": "2026-01-01T10:00:00Z",
            "text": "## Rendering\n\nInvoices come from `render_invoice` in `src/billing/invoice.py`; totals from "
                    "`compute_totals`.\n"}
    return {**base, **kw}


class Config(unittest.TestCase):
    def test_without_a_config_the_repository_is_the_only_source(self):
        r = Repo(CODE, git=False)
        self.addCleanup(r.cleanup)
        m = doc_map.build(r.root)
        self.assertEqual([(s["name"], s["status"], s["pages"]) for s in m["sources"]], [("repo", "read", 1)])
        self.assertNotIn("Sources:", doc_map.markdown(m))

    def test_credentials_in_the_config_are_refused(self):
        for bad in ({"sources": [{"type": "notion", "token": "x"}]},
                    {"sources": [{"type": "confluence", "space": "ENG", "auth": {"api_key": "x"}}]},
                    {"sources": [{"type": "notion", "roots": ["ntn_1234567890abcdef"]}]},
                    {"sources": [{"type": "sharepoint"}]}):
            r = Repo({**CODE, ".docs-keeper.json": json.dumps(bad)}, git=False)
            self.addCleanup(r.cleanup)
            with self.assertRaises(doc_map.ConfigError, msg=bad):
                doc_map.build(r.root)

    def test_a_listed_source_with_no_pages_is_reported_as_not_seen(self):
        r = Repo({**CODE, ".docs-keeper.json": json.dumps(NOTION)}, git=False)
        self.addCleanup(r.cleanup)
        m = doc_map.build(r.root)
        self.assertEqual([(s["name"], s["status"]) for s in m["sources"]],
                         [("repo", "read"), ("team-wiki", "not seen")])
        text = doc_map.markdown(m)
        self.assertIn("team-wiki (notion, roots=['8a1f0c2e']): **NOT SEEN**", text)
        self.assertIn("Not in this map: team-wiki (notion)", text)

    def test_a_config_without_repo_leaves_repository_files_out(self):
        r = Repo({**CODE, ".docs-keeper.json": json.dumps({"sources": [{"type": "confluence", "space": "ENG"}]})},
                 git=False)
        self.addCleanup(r.cleanup)
        self.assertEqual(doc_map.build(r.root)["docs"], [])


class EntriesFromAConnector(unittest.TestCase):
    def setUp(self):
        self.r = Repo()
        self.addCleanup(self.r.cleanup)
        self.r.commit("code", {**CODE, ".docs-keeper.json": json.dumps(NOTION)})

    def test_pages_are_merged_with_their_mentions_and_link(self):
        entries_file(self.r, [page()])
        m = doc_map.build(self.r.root)
        d = next(d for d in m["docs"] if d["location"] == "notion")
        self.assertEqual((d["path"], d["kind"], d["title"]), ("team-wiki:Billing runbook", "runbook", "Billing runbook"))
        self.assertEqual(d["code_refs"], ["src/billing/invoice.py"])
        self.assertEqual(d["external"]["url"], "https://www.notion.so/Billing-runbook-8a1f")
        self.assertEqual([(s["name"], s["pages"]) for s in m["sources"]], [("repo", 1), ("team-wiki", 1)])
        self.assertIn(("team-wiki:Billing runbook", "compute_totals"),
                      [(p["doc"], p["detail"]) for p in m["problems"] if p["type"] == "missing-identifier"])

    def test_a_page_edited_before_its_code_changed_is_probably_stale(self):
        entries_file(self.r, [page()])
        stale = [p for p in doc_map.build(self.r.root)["problems"] if p["type"] == "stale"]
        self.assertEqual([p["doc"] for p in stale], ["team-wiki:Billing runbook"])
        self.assertIn("last edited (2026-01-01T10:00:00Z, from the connector)", stale[0]["detail"])
        entries_file(self.r, [page(last_edited="2999-01-01")])
        self.assertEqual([p for p in doc_map.build(self.r.root)["problems"] if p["type"] == "stale"], [])

    def test_an_entry_from_an_unlisted_source_is_refused(self):
        entries_file(self.r, [page(source="confluence")])
        with self.assertRaises(doc_map.ConfigError):
            doc_map.build(self.r.root)

    def test_extra_entry_files_on_the_command_line_and_the_cache_notices_them(self):
        extra = entries_file(self.r, [page(title="Billing FAQ")], name="pages.json")
        m, _ = doc_map.load_or_build(self.r.root, external_files=[extra])
        self.assertIn("team-wiki:Billing FAQ", [d["path"] for d in m["docs"]])
        _, reused = doc_map.load_or_build(self.r.root, external_files=[extra])
        self.assertTrue(reused)
        entries_file(self.r, [page()])  # the default entry file appears: rebuild
        m, reused = doc_map.load_or_build(self.r.root, external_files=[extra])
        self.assertFalse(reused)
        self.assertEqual(sum(1 for d in m["docs"] if d["location"] == "notion"), 2)

    def test_a_change_maps_to_the_external_page_that_mentions_what_it_renames(self):
        entries_file(self.r, [page()])
        self.r.commit("rename", {"src/billing/invoice.py": "def render_pdf_invoice(order):\n    return order\n"})
        result = doc_impact.analyse(self.r.root, write_cache=False)
        c = next(c for c in result["candidates"] if c["doc"] == "team-wiki:Billing runbook")
        self.assertEqual((c["location"], c["url"]), ("notion", "https://www.notion.so/Billing-runbook-8a1f"))
        self.assertIn("mentions `render_invoice`", c["reasons"][0])
        self.assertIn("ask; then write it through the connector", c["action"])
        self.assertEqual(result["sources_not_seen"], [])


class Snapshots(unittest.TestCase):
    CONFIG = {"sources": [{"type": "repo"},
                          {"type": "notion", "name": "notion", "snapshot": "wiki-export/notion"},
                          {"type": "confluence", "name": "eng-space", "space": "ENG", "snapshot": "wiki-export/confluence"}]}
    FILES = {
        **CODE,
        "wiki-export/notion/Billing runbook 3f2a9c1d4e5b6a7f8091a2b3c4d5e6f7.md":
            "# Billing runbook\n\nLast edited time: 2026-02-03T09:00:00Z\n\nRun `render_invoice` nightly.\n",
        "wiki-export/confluence/ENG/Payments-runbook_12345.html": """\
            <html><head><title>ENG : Payments runbook</title><style>h1{color:red}</style></head><body>
            <h1 id="title">Payments runbook</h1>
            <p>Last updated: 2026-11-30</p>
            <h2>Health checks</h2>
            <p>The load balancer probes <code>/health</code> every 10 s; see
            <a href="https://wiki.example.com/x">monitoring</a>.</p>
            <pre>curl https://pay.example.com/health</pre>
            <table><tr><th>Setting</th><td><code>render_invoice</code></td></tr></table>
            </body></html>""",
    }

    def setUp(self):
        self.r = Repo({**self.FILES, ".docs-keeper.json": json.dumps(self.CONFIG)}, git=False)
        self.addCleanup(self.r.cleanup)
        self.m = doc_map.build(self.r.root)
        self.docs = {d["path"]: d for d in self.m["docs"]}

    def test_exported_pages_become_external_entries_not_repository_documents(self):
        self.assertEqual(sorted(self.docs), [
            "README.md", "eng-space:ENG/Payments-runbook_12345.html",
            "notion:Billing runbook 3f2a9c1d4e5b6a7f8091a2b3c4d5e6f7.md"])
        self.assertEqual([(s["name"], s["status"], s["pages"]) for s in self.m["sources"]],
                         [("repo", "read", 1), ("notion", "snapshot wiki-export/notion", 1),
                          ("eng-space", "snapshot wiki-export/confluence", 1)])

    def test_html_exports_keep_headings_code_and_the_last_edited_line(self):
        d = self.docs["eng-space:ENG/Payments-runbook_12345.html"]
        self.assertEqual((d["title"], d["headings"], d["location"]),
                         ("Payments runbook", ["Payments runbook", "Health checks"], "confluence"))
        self.assertIn("`/health`", d["text"])
        self.assertIn("```\ncurl https://pay.example.com/health\n```", d["text"])
        self.assertEqual(d["code_refs"], ["src/billing/invoice.py"])
        self.assertEqual(d["external"]["last_edited"][:10], "2026-11-30")
        self.assertEqual(d["external"]["snapshot_file"], "wiki-export/confluence/ENG/Payments-runbook_12345.html")

    def test_markdown_exports_and_their_last_edited_time(self):
        d = self.docs["notion:Billing runbook 3f2a9c1d4e5b6a7f8091a2b3c4d5e6f7.md"]
        self.assertEqual((d["title"], d["kind"]), ("Billing runbook", "runbook"))
        self.assertEqual(d["external"]["last_edited"], "2026-02-03T09:00:00+00:00")
        self.assertEqual(d["external"]["last_edited_from"], "the page's own 'last edited' line")

    def test_a_missing_snapshot_folder_is_reported(self):
        cfg = {"sources": [{"type": "repo"}, {"type": "wiki", "snapshot": "nowhere"}]}
        (self.r.root / ".docs-keeper.json").write_text(json.dumps(cfg), encoding="utf-8")
        m = doc_map.build(self.r.root)
        self.assertEqual(m["sources"][1]["status"], "snapshot folder not found: nowhere")
        self.assertIn("Not in this map: wiki (wiki)", doc_map.markdown(m))


if __name__ == "__main__":
    unittest.main()
