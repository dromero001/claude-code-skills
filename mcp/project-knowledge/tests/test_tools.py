"""Each tool on the fixture project: answers, citations, argument checking and the optional re-ranker."""
import contextlib
import io
import json
import re
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from helpers import FIXTURE, project, remove
from project_knowledge import tools
from project_knowledge.embeddings import Reranker
from project_knowledge.knowledge import KnowledgeBase

CITATION = re.compile(r"[\w./-]+\.md:\d+(-\d+)?")


def run(kb, name, **arguments):
    return tools.call(kb, name, arguments)


class ToolsOnTheFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kb = KnowledgeBase(FIXTURE)

    def test_the_tool_list_is_complete_and_every_schema_is_strict(self):
        self.assertEqual([t["name"] for t in tools.TOOLS],
                         ["search_knowledge", "get_decision", "list_decisions", "define_term", "check_terms",
                          "project_rules", "what_changed"])
        for tool in tools.TOOLS:
            self.assertEqual(tool["inputSchema"]["type"], "object")
            self.assertFalse(tool["inputSchema"]["additionalProperties"])
            self.assertTrue(tool["annotations"]["readOnlyHint"])
            self.assertGreater(len(tool["description"]), 120, tool["name"])

    def test_search_knowledge_cites_every_passage_and_labels_decisions_with_their_status(self):
        text, data, is_error = run(self.kb, "search_knowledge", query="publish events kafka", k=3)
        self.assertFalse(is_error)
        self.assertIn("[ADR-0002 · superseded by ADR-0005] docs/adr/0002-publish-events-to-kafka.md:", text)
        self.assertEqual(len(data["results"]), 3)
        for result in data["results"]:
            self.assertRegex(result["citation"], CITATION)
            self.assertIn(result["citation"], text)

    def test_search_knowledge_says_so_when_nothing_matches(self):
        text, data, is_error = run(self.kb, "search_knowledge", query="blockchain")
        self.assertEqual((data["results"], is_error), ([], False))
        self.assertIn("No passage matches", text)

    def test_get_decision_by_number_id_file_name_or_title_words(self):
        for ref in ("3", "0003", "ADR-3", "adr-0003", "0003-money-as-integer-cents.md", "integer cents"):
            text, data, is_error = run(self.kb, "get_decision", id=ref)
            self.assertFalse(is_error, ref)
            self.assertEqual(data["id"], "ADR-0003", ref)
        self.assertEqual(data["date"], "2026-09-12")
        self.assertEqual(data["sections"]["consequences"]["citation"], "docs/adr/0003-money-as-integer-cents.md:16-19")
        self.assertIn("Display code must format cents", data["sections"]["consequences"]["text"])
        self.assertIn("Status: accepted · Date: 2026-09-12 · docs/adr/0003-money-as-integer-cents.md:1-19", text)

    def test_get_decision_follows_supersession_both_ways(self):
        text, data, _ = run(self.kb, "get_decision", id="2")
        self.assertEqual(data["superseded_by"], ["ADR-0005"])
        self.assertIn("Superseded by: ADR-0005 (Publish domain events through a transactional outbox)", text)
        self.assertIn("no longer in force", text)
        _, data, _ = run(self.kb, "get_decision", id="5")
        self.assertEqual(data["supersedes"], ["ADR-0002"])

    def test_get_decision_with_an_unknown_reference_is_a_tool_error_with_the_candidates(self):
        text, data, is_error = run(self.kb, "get_decision", id="99")
        self.assertTrue(is_error)
        self.assertEqual(len(data["candidates"]), 6)
        text, data, is_error = run(self.kb, "get_decision", id="publish domain events")
        self.assertTrue(is_error)  # two decisions match equally: ADR-0002 and ADR-0005
        self.assertEqual({c["id"] for c in data["candidates"][:2]}, {"ADR-0002", "ADR-0005"})

    def test_list_decisions_all_and_by_status(self):
        _, data, _ = run(self.kb, "list_decisions")
        self.assertEqual([(d["id"], d["status"]) for d in data["decisions"]],
                         [("ADR-0001", "accepted"), ("ADR-0002", "superseded"), ("ADR-0003", "accepted"),
                          ("ADR-0004", "proposed"), ("ADR-0005", "accepted"), ("ADR-0006", "proposed")])
        text, data, _ = run(self.kb, "list_decisions", status="proposed")
        self.assertEqual([d["id"] for d in data["decisions"]], ["ADR-0004", "ADR-0006"])
        self.assertIn("ADR-0006 [proposed] 2026-12-10 Generar las facturas en PDF en el servidor", text)

    def test_define_term_returns_the_whole_entry(self):
        text, data, _ = run(self.kb, "define_term", term="shipments")
        self.assertEqual((data["term"], data["area"], data["avoid"]), ("Shipment", "Delivery", ["delivery", "parcel"]))
        self.assertEqual(data["citation"], "docs/GLOSSARY.md:30-36")
        self.assertIn("In the code: `Shipment`, table `shipments`", text)

    def test_define_term_redirects_an_avoided_word_to_the_agreed_term(self):
        text, data, _ = run(self.kb, "define_term", term="Client")
        self.assertTrue(data["avoided"])
        self.assertEqual(data["term"], "Customer")
        self.assertTrue(text.startswith('"Client" is a word the glossary avoids. The agreed term is "Customer".'))

    def test_define_term_does_not_invent_an_unknown_word(self):
        text, data, is_error = run(self.kb, "define_term", term="Basket")
        self.assertFalse(data["found"])
        self.assertFalse(is_error)
        self.assertIn("Do not invent a meaning", text)
        self.assertIn("Order", [s["term"] for s in data["suggestions"]])  # mentioned in Order's definition

    def test_check_terms_finds_avoided_words_in_prose_and_identifiers(self):
        draft = "The buyer pays for the booking.\nclass ClientRepository\nCreate a purchase order for the supplier."
        text, data, _ = run(self.kb, "check_terms", text=draft)
        self.assertEqual([(v["line"], v["found"], v["use"]) for v in data["violations"]],
                         [(1, "buyer", "Customer"), (1, "booking", "Order"), (2, "client", "Customer")])
        self.assertIn('line 2: "client" → use "Customer" (docs/GLOSSARY.md:7-12;', text)

    def test_check_terms_on_clean_text(self):
        text, data, _ = run(self.kb, "check_terms", text="The customer's order leaves in one shipment.")
        self.assertEqual(data["violations"], [])
        self.assertIn("No avoided words found (checked against 5 glossary entries, 10 avoided words)", text)

    def test_project_rules_project_wide_and_for_a_path(self):
        _, everything, _ = run(self.kb, "project_rules")
        self.assertEqual([f["path"] for f in everything["files"]],
                         ["AGENTS.md", "CONTRIBUTING.md", "src/payments/AGENTS.md"])
        _, for_web, _ = run(self.kb, "project_rules", path="src/web/Basket.kt")
        self.assertEqual([f["path"] for f in for_web["files"]], ["AGENTS.md", "CONTRIBUTING.md"])
        text, for_payments, _ = run(self.kb, "project_rules", path="src/payments/Gateway.kt")
        self.assertEqual(for_payments["files"][-1]["rules"][0]["citation"], "src/payments/AGENTS.md:3")
        self.assertIn("- [AGENTS.md:4] Money is an integer number of cents", text)

    def test_project_rules_refuses_a_path_outside_the_project(self):
        text, _, is_error = run(self.kb, "project_rules", path="../../secrets")
        self.assertTrue(is_error)
        self.assertIn("outside the project root", text)

    def test_what_changed_since_a_version_a_date_or_by_default(self):
        def versions(**arguments):
            return [r["version"] for r in run(self.kb, "what_changed", **arguments)[1]["releases"]]

        self.assertEqual(versions(), ["Unreleased", "1.2.0"])
        self.assertEqual(versions(since="1.0.0"), ["Unreleased", "1.2.0", "1.1.0"])
        self.assertEqual(versions(since="v1.1.0"), ["Unreleased", "1.2.0"])
        self.assertEqual(versions(since="2026-10-01"), ["Unreleased", "1.2.0", "1.1.0"])
        self.assertEqual(versions(since="unreleased"), ["Unreleased"])
        text, data, _ = run(self.kb, "what_changed", since="1.1.0")
        self.assertIn("[CHANGELOG.md:11-19]", text)

    def test_what_changed_with_an_unknown_version(self):
        text, _, is_error = run(self.kb, "what_changed", since="banana")
        self.assertTrue(is_error)
        self.assertIn("the changelog has: 1.2.0, 1.1.0, 1.0.0", text)


class ArgumentChecking(unittest.TestCase):
    def setUp(self):
        self.kb = KnowledgeBase(FIXTURE)

    def assertRejected(self, name, arguments, message):
        with self.assertRaises(tools.ToolInputError) as raised:
            tools.call(self.kb, name, arguments)
        self.assertIn(message, str(raised.exception))

    def test_schema_violations_are_reported_precisely(self):
        self.assertRejected("search_knowledge", {}, "missing required argument 'query'")
        self.assertRejected("search_knowledge", {"query": "  "}, "'query' must not be empty")
        self.assertRejected("search_knowledge", {"query": "x", "k": 0}, "'k' must be between 1 and 20")
        self.assertRejected("search_knowledge", {"query": "x", "k": True}, "'k' must be of type integer")
        self.assertRejected("search_knowledge", {"query": "x", "kinds": ["wiki"]}, "'kinds'[0] must be one of")
        self.assertRejected("list_decisions", {"status": "done"}, "'status' must be one of")
        self.assertRejected("define_term", {"word": "x"}, "missing required argument 'term'")
        self.assertRejected("project_rules", {"path": 3}, "'path' must be of type string")


class ProjectsWithoutKnowledge(unittest.TestCase):
    def test_every_tool_answers_helpfully_on_an_empty_project(self):
        root = project({"src/main.py": "print('hi')\n"})
        try:
            kb = KnowledgeBase(root)
            self.assertIn("no architecture decision records", run(kb, "get_decision", id="1")[0])
            self.assertIn("No architecture decision records", run(kb, "list_decisions")[0])
            self.assertIn("no glossary", run(kb, "define_term", term="x")[0])
            self.assertIn("no glossary", run(kb, "check_terms", text="x")[0])
            self.assertIn("No rules files found", run(kb, "project_rules")[0])
            self.assertIn("no changelog found", run(kb, "what_changed")[0])
        finally:
            remove(root)

    def test_claude_md_files_are_rules_with_their_folder_as_scope(self):
        root = project({"CLAUDE.md": "- Root rule.\n", "src/api/CLAUDE.md": "- API rule.\n",
                        ".claude/rules/web.md": "---\npaths:\n  - src/web/**\n---\n- Web rule.\n"})
        try:
            kb = KnowledgeBase(root)
            text, data, _ = run(kb, "project_rules")
            self.assertEqual([(f["path"], f["scope"]) for f in data["files"]],
                             [("CLAUDE.md", "whole project"), ("src/api/CLAUDE.md", "folder src/api"),
                              (".claude/rules/web.md", "paths: src/web/**")])
            _, data, _ = run(kb, "project_rules", path="src/web/app.ts")
            self.assertEqual([f["path"] for f in data["files"]], ["CLAUDE.md", ".claude/rules/web.md"])
        finally:
            remove(root)


class FakeEmbeddings(BaseHTTPRequestHandler):
    """An OpenAI-compatible /embeddings endpoint with a two-dimensional "meaning": messaging and money.

    A message broker is close to Kafka here although the words differ, which is what embeddings add to BM25.
    """
    requests = []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        FakeEmbeddings.requests.append((self.headers.get("Authorization"), body))
        def vector(text):
            text = text.lower()
            return [text.count("kafka") + text.count("broker") + 0.01, text.count("cents") + 0.01]

        data = [{"index": i, "embedding": vector(text)} for i, text in enumerate(body["input"])]
        payload = json.dumps({"data": data}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *args):
        pass


class EmbeddingsReranking(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.http = HTTPServer(("127.0.0.1", 0), FakeEmbeddings)
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.http.server_port}/v1/embeddings"

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()

    def test_off_unless_configured(self):
        self.assertIsNone(Reranker.from_env({}))

    def test_semantic_scores_reorder_the_bm25_candidates_and_vectors_are_cached(self):
        env = {"PROJECT_KNOWLEDGE_EMBEDDINGS_URL": self.url, "PROJECT_KNOWLEDGE_EMBEDDINGS_MODEL": "fake",
               "PROJECT_KNOWLEDGE_EMBEDDINGS_API_KEY": "secret", "PROJECT_KNOWLEDGE_EMBEDDINGS_WEIGHT": "0.9"}
        kb = KnowledgeBase(FIXTURE, reranker=Reranker.from_env(env))
        kb.refresh()
        FakeEmbeddings.requests.clear()
        plain = KnowledgeBase(FIXTURE)
        plain.refresh()
        query = "message broker decision"
        self.assertNotEqual(plain.search(query, 1)[0].chunk.path, "docs/adr/0002-publish-events-to-kafka.md")
        self.assertEqual(kb.search(query, 1)[0].chunk.path, "docs/adr/0002-publish-events-to-kafka.md")
        authorization, body = FakeEmbeddings.requests[0]
        self.assertEqual((authorization, body["model"], body["input"][0]), ("Bearer secret", "fake", query))
        kb.search(query, 1)
        self.assertEqual(len(FakeEmbeddings.requests[1][1]["input"]), 1)  # only the query: chunks are cached
        text, _, _ = run(kb, "search_knowledge", query=query, k=1)
        self.assertIn("(BM25 + embeddings,", text)

    def test_a_failing_endpoint_leaves_the_bm25_order(self):
        kb = KnowledgeBase(FIXTURE, reranker=Reranker("http://127.0.0.1:9/unreachable", timeout=0.5))
        plain = KnowledgeBase(FIXTURE)
        for base in (kb, plain):
            base.refresh()
        with contextlib.redirect_stderr(io.StringIO()) as log:
            reranked = kb.search("money", 3)
        self.assertEqual([h.citation for h in reranked], [h.citation for h in plain.search("money", 3)])
        self.assertIn("embeddings re-ranking skipped", log.getvalue())
        self.assertTrue(kb.reranker.last_error)


if __name__ == "__main__":
    unittest.main()
