"""BM25, source discovery, ranking on the fixture project, and re-indexing when files change."""
import json
import os
import time
import unittest
from collections import Counter

from helpers import FIXTURE, SERVER_DIR, copy_of_fixture, project, remove, write
from project_knowledge.bm25 import BM25
from project_knowledge.knowledge import KnowledgeBase
from project_knowledge.sources import Sources
from project_knowledge.text import terms


class Bm25(unittest.TestCase):
    def index(self, *texts):
        return BM25([Counter(terms(t)) for t in texts])

    def test_a_rare_term_weighs_more_than_a_common_one(self):
        index = self.index("ledger entry", "ledger balance", "ledger idempotency")
        self.assertGreater(index.idf["idempotency"], index.idf["ledger"])

    def test_a_shorter_document_wins_at_equal_term_frequency(self):
        index = self.index("outbox relay", "outbox relay with many other words about unrelated things entirely")
        scores = index.scores(terms("outbox"))
        self.assertGreater(scores[0], scores[1])

    def test_documents_without_any_query_term_are_not_scored(self):
        self.assertEqual(self.index("alpha", "beta").scores(terms("gamma")), {})


class SourceDiscovery(unittest.TestCase):
    def test_kinds_by_path(self):
        sources = Sources()
        cases = {"docs/adr/0001-x.md": "decision", "doc/decisions/a.md": "decision", "docs/GLOSSARY.md": "glossary",
                 "CHANGELOG.md": "changelog", "CLAUDE.md": "rules", "src/api/CLAUDE.md": "rules",
                 ".claude/rules/web.md": "rules", "CONTRIBUTING.md": "rules", "README.md": "readme",
                 "LEEME.md": "readme", "docs/DESIGN.md": "design", "ARCHITECTURE.md": "design",
                 "docs/guides/setup.md": "design", "src/main.py": None, "notes.md": None,
                 "docs/adr/template.md": None, "tests/fixtures/x/docs/DESIGN.md": None}
        for path, kind in cases.items():
            self.assertEqual(sources.kind_of(path), kind, path)

    def test_a_config_file_replaces_the_patterns_of_a_kind_and_adds_exclusions(self):
        root = project({".project-knowledge.json": '{"sources": {"decision": ["architecture/records/**"]},'
                                                   ' "exclude": ["docs/archive/**"]}',
                        "architecture/records/1-a.md": "# 1. A\n\n- Status: accepted\n",
                        "docs/adr/0002-b.md": "# 2. B\n",
                        "docs/archive/old.md": "# Old\n"})
        try:
            found = Sources.load(root).scan(root)
            self.assertEqual(found["architecture/records/1-a.md"][0], "decision")
            self.assertEqual(found["docs/adr/0002-b.md"][0], "design")
            self.assertNotIn("docs/archive/old.md", found)
        finally:
            remove(root)

    def test_the_shipped_examples_are_valid(self):
        examples = os.path.join(SERVER_DIR, "examples")
        sources = Sources.load(FIXTURE, os.path.join(examples, "project-knowledge.json"))
        self.assertEqual(sources.kind_of("architecture/decisions/0001-a.md"), "decision")
        self.assertIsNone(sources.kind_of("docs/archive/old.md"))
        for name in ("plugin.mcp.json", "project.mcp.json"):
            with open(os.path.join(examples, name), encoding="utf-8") as f:
                server = json.load(f)["mcpServers"]["project-knowledge"]
            self.assertTrue(server["args"][0].endswith("project-knowledge/server.py"), name)

    def test_build_output_and_hidden_folders_are_skipped(self):
        root = project({"README.md": "# A\n", "node_modules/x/README.md": "# B\n", "build/docs/a.md": "# C\n",
                        ".idea/docs/a.md": "# D\n", ".github/CONTRIBUTING.md": "# E\n"})
        try:
            self.assertEqual(sorted(Sources().scan(root)), [".github/CONTRIBUTING.md", "README.md"])
        finally:
            remove(root)


class RankingOnTheFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(FIXTURE)
        cls.kb.refresh()

    def top(self, query, k=1, kinds=None):
        return [h.citation for h in self.kb.search(query, k, kinds)]

    def test_the_decision_that_answers_the_question_comes_first(self):
        self.assertEqual(self.top("rounding money"), ["docs/adr/0003-money-as-integer-cents.md:11-14"])

    def test_both_the_old_decision_and_the_one_that_replaced_it_are_found(self):
        top = self.top("events lost between commit and publish", 3)
        self.assertEqual(top[0], "docs/adr/0002-publish-events-to-kafka.md:15-18")  # the problem, as first written
        self.assertIn("docs/adr/0005-transactional-outbox.md:7-10", top)          # and the decision that fixed it

    def test_scoped_rules_and_design_answer_an_operational_question(self):
        self.assertEqual(self.top("idempotency key retry", 2),
                         ["src/payments/AGENTS.md:1-4", "docs/DESIGN.md:21-25"])

    def test_a_heading_match_beats_a_passing_mention(self):
        self.assertEqual(self.top("order lifecycle"), ["docs/DESIGN.md:13-19"])

    def test_a_quoted_phrase_is_favoured(self):
        def score(query):
            return {h.citation: h.score for h in self.kb.search(query, 20)}["docs/adr/0005-transactional-outbox.md:1-5"]

        self.assertGreater(score('"transactional outbox" kafka'), score("transactional outbox kafka"))

    def test_spanish_queries_find_spanish_documents_through_the_stemmer(self):
        self.assertEqual(self.top("factura del pedido"), ["docs/adr/0006-facturas-en-pdf.md:6-8"])

    def test_kinds_filter(self):
        self.assertTrue(all(c.startswith("docs/GLOSSARY.md") for c in self.top("order", 3, {"glossary"})))

    def test_one_file_cannot_crowd_out_the_others(self):
        paths = [h.chunk.path for h in self.kb.search("events published twice", 5)]
        self.assertLessEqual(paths[:4].count("docs/adr/0005-transactional-outbox.md"), 2)
        self.assertIn("docs/adr/0002-publish-events-to-kafka.md", paths)

    def test_a_query_of_stop_words_returns_nothing(self):
        self.assertEqual(self.kb.search("the of and"), [])

    def test_every_hit_has_a_snippet_line_inside_its_chunk(self):
        for hit in self.kb.search("customer pays twice", 5):
            self.assertTrue(hit.chunk.start <= hit.snippet_line <= hit.chunk.end)
            self.assertTrue(hit.snippet)


class Freshness(unittest.TestCase):
    def setUp(self):
        self.root = copy_of_fixture()
        self.kb = KnowledgeBase(self.root)
        self.kb.refresh()

    def tearDown(self):
        remove(os.path.dirname(self.root))

    def test_nothing_changes_when_no_file_changed(self):
        generation = self.kb.generation
        self.assertFalse(self.kb.refresh())
        self.assertEqual(self.kb.generation, generation)

    def test_an_added_file_is_searchable_at_the_next_call(self):
        write(self.root, "docs/adr/0007-feature-flags.md", "# 7. Feature flags in config\n\n- Status: accepted\n")
        self.assertTrue(self.kb.refresh())
        self.assertEqual(self.kb.search("feature flags", 1)[0].chunk.path, "docs/adr/0007-feature-flags.md")
        self.assertEqual(self.kb.find_decision("7")[0].title, "Feature flags in config")

    def test_an_edited_file_is_parsed_again(self):
        path = os.path.join(self.root, "docs", "adr", "0004-detect-missed-payment-webhooks.md")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace("status: proposed", "status: accepted"))
        os.utime(path, ns=(time.time_ns(), time.time_ns() + 1_000_000_000))  # coarse file-system clocks
        self.assertTrue(self.kb.refresh())
        self.assertEqual(self.kb.find_decision("4")[0].status, "accepted")

    def test_a_supersession_inferred_from_a_deleted_record_disappears_with_it(self):
        write(self.root, "docs/adr/0008-b.md", "# 8. B\n\n- Status: accepted\n- Supersedes: ADR-0003\n")
        self.kb.refresh()
        self.assertEqual(self.kb.find_decision("3")[0].superseded_by, ["ADR-0008"])
        os.remove(os.path.join(self.root, "docs", "adr", "0008-b.md"))
        self.kb.refresh()
        self.assertEqual(self.kb.find_decision("3")[0].superseded_by, [])

    def test_a_deleted_file_disappears(self):
        os.remove(os.path.join(self.root, "docs", "adr", "0006-facturas-en-pdf.md"))
        self.assertTrue(self.kb.refresh())
        self.assertEqual(self.kb.find_decision("6"), (None, []))


if __name__ == "__main__":
    unittest.main()
