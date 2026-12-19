"""The MCP protocol: message validation and version negotiation in-process, then the real server over stdio."""
import io
import json
import subprocess
import sys
import unittest

from helpers import FIXTURE, SERVER_DIR
from client import McpClient, McpError
from project_knowledge.knowledge import KnowledgeBase
from project_knowledge.protocol import (CAPABILITIES_KEY, INVALID_PARAMS, INVALID_REQUEST, METHOD_NOT_FOUND,
                                        PARSE_ERROR, SUPPORTED_VERSIONS, UNSUPPORTED_PROTOCOL_VERSION, VERSION_KEY,
                                        Dispatcher)

MODERN_META = {VERSION_KEY: "2026-07-28", CAPABILITIES_KEY: {}}


class Messages(unittest.TestCase):
    def setUp(self):
        self.dispatcher = Dispatcher(KnowledgeBase(FIXTURE), log=io.StringIO())

    def send(self, message):
        lines = self.dispatcher.handle_line(json.dumps(message) if not isinstance(message, str) else message)
        return json.loads(lines[0]) if lines else None

    def request(self, method, params=None, request_id=1):
        message = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params is not None:
            message["params"] = params
        return self.send(message)

    def assertError(self, response, code):
        self.assertEqual(response["error"]["code"], code, response)

    def test_malformed_input(self):
        self.assertError(self.send("{not json"), PARSE_ERROR)
        self.assertError(self.send([{"jsonrpc": "2.0", "id": 1, "method": "ping"}]), INVALID_REQUEST)
        self.assertError(self.send({"id": 1, "method": "ping"}), INVALID_REQUEST)
        self.assertError(self.send({"jsonrpc": "2.0", "id": None, "method": "ping"}), INVALID_REQUEST)
        self.assertError(self.send({"jsonrpc": "2.0", "id": 1, "method": "ping", "params": [1]}), INVALID_PARAMS)

    def test_notifications_and_client_responses_get_no_answer(self):
        self.assertIsNone(self.send({"jsonrpc": "2.0", "method": "notifications/initialized"}))
        self.assertIsNone(self.send({"jsonrpc": "2.0", "method": "notifications/cancelled",
                                     "params": {"requestId": 3}}))
        self.assertIsNone(self.send({"jsonrpc": "2.0", "id": 9, "result": {}}))

    def test_legacy_initialize_negotiates_a_version(self):
        response = self.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                               "clientInfo": {"name": "t", "version": "1"}})
        result = response["result"]
        self.assertEqual(result["protocolVersion"], "2025-06-18")
        self.assertEqual(result["capabilities"], {"tools": {"listChanged": False}})
        self.assertEqual(result["serverInfo"]["name"], "project-knowledge")
        self.assertIn("search_knowledge", result["instructions"])
        self.assertNotIn("resultType", result)
        newer = self.request("initialize", {"protocolVersion": "2099-01-01", "capabilities": {}})
        self.assertEqual(newer["result"]["protocolVersion"], "2025-11-25")  # the latest legacy version we speak
        self.assertError(self.request("initialize", {"capabilities": {}}), INVALID_PARAMS)

    def test_legacy_requests_need_initialize_first_except_ping(self):
        self.assertEqual(self.request("ping")["result"], {})
        refused = self.request("tools/list")
        self.assertError(refused, INVALID_PARAMS)
        self.assertEqual(refused["error"]["data"]["supported"], list(SUPPORTED_VERSIONS))
        self.request("initialize", {"protocolVersion": "2025-11-25", "capabilities": {}})
        self.assertEqual(len(self.request("tools/list")["result"]["tools"]), 7)

    def test_modern_requests_carry_their_version_and_get_complete_results(self):
        discovered = self.request("server/discover", {"_meta": MODERN_META})["result"]
        self.assertEqual(discovered["resultType"], "complete")
        self.assertEqual(discovered["supportedVersions"], list(SUPPORTED_VERSIONS))
        self.assertEqual(discovered["capabilities"], {"tools": {"listChanged": False}})
        self.assertEqual(discovered["_meta"]["io.modelcontextprotocol/serverInfo"]["name"], "project-knowledge")
        listed = self.request("tools/list", {"_meta": MODERN_META})["result"]
        self.assertEqual((listed["resultType"], len(listed["tools"])), ("complete", 7))

    def test_modern_version_errors(self):
        unsupported = self.request("tools/list", {"_meta": {VERSION_KEY: "1900-01-01", CAPABILITIES_KEY: {}}})
        self.assertError(unsupported, UNSUPPORTED_PROTOCOL_VERSION)
        self.assertEqual(unsupported["error"]["data"], {"supported": list(SUPPORTED_VERSIONS),
                                                        "requested": "1900-01-01"})
        self.assertError(self.request("tools/list", {"_meta": {VERSION_KEY: "2026-07-28"}}), INVALID_PARAMS)

    def test_unknown_methods_tools_and_bad_call_params(self):
        meta = {"_meta": MODERN_META}
        self.assertError(self.request("resources/list", meta), METHOD_NOT_FOUND)
        unknown = self.request("tools/call", dict(meta, name="drop_tables", arguments={}))
        self.assertError(unknown, INVALID_PARAMS)
        self.assertIn("search_knowledge", unknown["error"]["data"]["tools"])
        self.assertError(self.request("tools/call", dict(meta, arguments={})), INVALID_PARAMS)
        self.assertError(self.request("tools/call", dict(meta, name="list_decisions", arguments=[])), INVALID_PARAMS)
        self.assertError(self.request("tools/list", dict(meta, cursor="abc")), INVALID_PARAMS)

    def test_invalid_tool_arguments_are_a_tool_error_the_model_can_correct(self):
        result = self.request("tools/call", {"_meta": MODERN_META, "name": "search_knowledge",
                                             "arguments": {"query": "x", "k": 50}})["result"]
        self.assertTrue(result["isError"])
        self.assertEqual(result["content"][0]["text"],
                         "Invalid arguments for search_knowledge: 'k' must be between 1 and 20")

    def test_a_tool_result_has_text_and_structured_content(self):
        result = self.request("tools/call", {"_meta": MODERN_META, "name": "get_decision",
                                             "arguments": {"id": "5"}})["result"]
        self.assertEqual((result["resultType"], result["isError"]), ("complete", False))
        self.assertEqual(result["content"][0]["type"], "text")
        self.assertEqual(result["structuredContent"]["id"], "ADR-0005")

    def test_a_bug_in_a_tool_is_an_internal_error_and_the_server_keeps_going(self):
        self.dispatcher.kb.find_decision = lambda ref: 1 / 0
        response = self.request("tools/call", {"_meta": MODERN_META, "name": "get_decision",
                                               "arguments": {"id": "5"}})
        self.assertEqual(response["error"]["code"], -32603)
        self.assertIn("ZeroDivisionError", self.dispatcher.log.getvalue())
        self.assertEqual(self.request("ping", {"_meta": MODERN_META}, 2)["result"]["resultType"], "complete")


class OverStdio(unittest.TestCase):
    """The server as a client runs it: a subprocess speaking newline-delimited JSON-RPC on stdin/stdout."""

    def test_modern_client_discover_list_and_call(self):
        with McpClient(FIXTURE) as client:
            discovered = client.connect()
            self.assertEqual(client.version, "2026-07-28")
            self.assertIn("2025-11-25", discovered["supportedVersions"])
            self.assertEqual(len(client.list_tools()), 7)
            result = client.call_tool("search_knowledge", {"query": "money rounding", "k": 1})
            self.assertFalse(result["isError"])
            self.assertIn("docs/adr/0003-money-as-integer-cents.md:11-14", result["content"][0]["text"])
        self.assertEqual(client.process.returncode, 0)

    def test_legacy_client_initialize_list_and_call(self):
        with McpClient(FIXTURE, era="legacy") as client:
            initialized = client.connect()
            self.assertEqual(initialized["protocolVersion"], "2025-11-25")
            self.assertEqual([t["name"] for t in client.list_tools()][0], "search_knowledge")
            result = client.call_tool("define_term", {"term": "parcel"})
            self.assertIn('The agreed term is "Shipment"', result["content"][0]["text"])
            with self.assertRaises(McpError) as raised:
                client.call_tool("no_such_tool")
            self.assertEqual(raised.exception.code, INVALID_PARAMS)
        self.assertEqual(client.process.returncode, 0)

    def test_stdout_carries_only_protocol_messages_and_logs_go_to_stderr(self):
        lines = [json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                             "params": {"protocolVersion": "2025-11-25", "capabilities": {}}}),
                 json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                 json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                             "params": {"name": "what_changed", "arguments": {}}}),
                 json.dumps({"jsonrpc": "2.0", "id": 3, "method": "ping"})]
        done = subprocess.run([sys.executable, f"{SERVER_DIR}/server.py", "--root", FIXTURE],
                              input=("\n".join(lines) + "\n").encode(), capture_output=True, timeout=30)
        out = done.stdout.decode("utf-8").splitlines()
        self.assertEqual(done.returncode, 0)
        self.assertEqual([json.loads(line)["id"] for line in out], [1, 2, 3])
        self.assertNotIn(b"\r\n", done.stdout)
        self.assertIn("serving", done.stderr.decode("utf-8"))

    def test_an_unusable_root_fails_fast_with_a_message(self):
        done = subprocess.run([sys.executable, f"{SERVER_DIR}/server.py", "--root", f"{FIXTURE}/no-such-folder"],
                              input=b"", capture_output=True, timeout=30)
        self.assertEqual(done.returncode, 2)
        self.assertIn("cannot start", done.stderr.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
