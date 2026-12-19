"""MCP over JSON-RPC 2.0, without an SDK: message validation, version negotiation and method dispatch.

The server is *dual-era* in the terms of the MCP specification (revision 2026-07-28, "Versioning and
Compatibility"):

* **Modern** clients (2026-07-28) send no handshake. Every request carries ``_meta`` with
  ``io.modelcontextprotocol/protocolVersion`` and ``io.modelcontextprotocol/clientCapabilities``; results carry
  ``resultType: "complete"`` and the server's identity in ``_meta``. ``server/discover`` reports the supported
  versions, capabilities and instructions. An unknown version gets ``UnsupportedProtocolVersionError`` (-32022)
  listing the supported ones.
* **Legacy** clients (2025-11-25 and earlier) open with ``initialize``; the server answers with the version the
  client asked for when it supports it and its latest legacy version otherwise, then serves the requests that follow
  under that version (``notifications/initialized`` needs no answer).

``Dispatcher.handle_line`` takes one line of the stdio stream and returns the lines to write back (none for a
notification), so the whole protocol is testable without a subprocess.
"""
import json
import sys
import traceback

from . import NAME, VERSION
from .tools import TOOLS, TOOLS_BY_NAME, ToolInputError, call

MODERN_VERSIONS = ("2026-07-28",)
LEGACY_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
SUPPORTED_VERSIONS = MODERN_VERSIONS + LEGACY_VERSIONS

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
UNSUPPORTED_PROTOCOL_VERSION = -32022

VERSION_KEY = "io.modelcontextprotocol/protocolVersion"
CAPABILITIES_KEY = "io.modelcontextprotocol/clientCapabilities"
SERVER_INFO_KEY = "io.modelcontextprotocol/serverInfo"

SERVER_INFO = {"name": NAME, "title": "Project knowledge", "version": VERSION}
CAPABILITIES = {"tools": {"listChanged": False}}
INSTRUCTIONS = (
    "This server answers from the project's own documents: architecture decision records, design docs, the domain "
    "glossary, the working rules (CLAUDE.md, AGENTS.md, CONTRIBUTING) and the changelog. Before designing, choosing "
    "a pattern or naming something, search_knowledge for what was already decided; read a decision in full with "
    "get_decision; use define_term before naming domain concepts and check_terms on drafts; read project_rules at "
    "the start of a task. Every answer cites path:lines — quote those citations when you rely on them."
)


class ProtocolError(Exception):
    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.code, self.message, self.data = code, message, data


def _error(request_id, code, message, data=None):
    error = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


class Dispatcher:
    def __init__(self, kb, log=None):
        self.kb = kb
        self.log = log or sys.stderr
        self.legacy_version = None  # set by `initialize`; None until a legacy client has opened the stream

    # ---------------------------------------------------------------------------------------------- framing

    def handle_line(self, line):
        """One line from the client -> the lines to send back (zero or one)."""
        try:
            message = json.loads(line)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            return [self._encode(_error(None, PARSE_ERROR, f"Parse error: {error}"))]
        response = self.handle(message)
        return [self._encode(response)] if response is not None else []

    @staticmethod
    def _encode(message):
        # json.dumps escapes newlines inside strings, so one message is always exactly one line.
        return json.dumps(message, ensure_ascii=False, separators=(",", ":"))

    def handle(self, message):
        """A decoded JSON-RPC message -> the response object, or None for notifications and client responses."""
        if isinstance(message, list):
            return _error(None, INVALID_REQUEST, "JSON-RPC batches are not supported; send one message per line")
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return _error(message.get("id") if isinstance(message, dict) else None, INVALID_REQUEST,
                          "Invalid request: expected a JSON-RPC 2.0 object")
        if "method" not in message:
            return None  # a response from the client; this server never sends requests, so nothing to match
        method = message["method"]
        if "id" not in message:
            return None  # notification: initialized, cancelled, ... — never answered
        request_id = message["id"]
        if request_id is None or isinstance(request_id, bool) or not isinstance(request_id, (str, int)):
            return _error(None, INVALID_REQUEST, "Invalid request: id must be a string or an integer, not null")
        if not isinstance(method, str):
            return _error(request_id, INVALID_REQUEST, "Invalid request: method must be a string")
        params = message.get("params", {})
        if not isinstance(params, dict):
            return _error(request_id, INVALID_PARAMS, "Invalid params: params must be an object")
        try:
            result = self._dispatch(method, params)
        except ProtocolError as error:
            return _error(request_id, error.code, error.message, error.data)
        except Exception as error:  # a bug: report it without killing the server
            traceback.print_exc(file=self.log)
            return _error(request_id, INTERNAL_ERROR, f"Internal error: {type(error).__name__}: {error}")
        return {"jsonrpc": "2.0", "id": request_id, "result": result}

    # ----------------------------------------------------------------------------------------- negotiation

    def _dispatch(self, method, params):
        meta = params.get("_meta") if isinstance(params.get("_meta"), dict) else {}
        if method == "initialize":
            return self._initialize(params)
        if VERSION_KEY in meta:
            return self._modern(method, params, meta)
        if self.legacy_version:
            return self._serve(method, params)
        if method == "ping":
            return {}
        raise ProtocolError(
            INVALID_PARAMS,
            f"Missing _meta['{VERSION_KEY}']: send it on every request (protocol {', '.join(MODERN_VERSIONS)}) "
            f"or open with initialize (protocol {', '.join(LEGACY_VERSIONS)})",
            {"supported": list(SUPPORTED_VERSIONS)})

    def _initialize(self, params):
        requested = params.get("protocolVersion")
        if not isinstance(requested, str):
            raise ProtocolError(INVALID_PARAMS, "initialize: protocolVersion (string) is required",
                                {"supported": list(LEGACY_VERSIONS)})
        self.legacy_version = requested if requested in LEGACY_VERSIONS else LEGACY_VERSIONS[0]
        client = params.get("clientInfo") or {}
        print(f"{NAME}: {client.get('name', 'client')} {client.get('version', '')} asked for {requested}, "
              f"serving {self.legacy_version}", file=self.log)
        return {"protocolVersion": self.legacy_version, "capabilities": CAPABILITIES, "serverInfo": SERVER_INFO,
                "instructions": INSTRUCTIONS}

    def _modern(self, method, params, meta):
        version = meta[VERSION_KEY]
        if version not in MODERN_VERSIONS:
            raise ProtocolError(UNSUPPORTED_PROTOCOL_VERSION, "Unsupported protocol version",
                                {"supported": list(SUPPORTED_VERSIONS), "requested": version})
        if not isinstance(meta.get(CAPABILITIES_KEY), dict):
            raise ProtocolError(INVALID_PARAMS, f"Missing _meta['{CAPABILITIES_KEY}'] (an object, may be empty)")
        if method == "server/discover":
            result = {"supportedVersions": list(SUPPORTED_VERSIONS), "capabilities": CAPABILITIES,
                      "instructions": INSTRUCTIONS}
        else:
            result = self._serve(method, params)
        return dict(result, resultType="complete", _meta={SERVER_INFO_KEY: SERVER_INFO})

    # ---------------------------------------------------------------------------------------------- methods

    def _serve(self, method, params):
        if method == "ping":
            return {}
        if method == "tools/list":
            if params.get("cursor") is not None:
                raise ProtocolError(INVALID_PARAMS, "Invalid cursor: this server returns every tool in one page")
            return {"tools": TOOLS}
        if method == "tools/call":
            return self._call_tool(params)
        raise ProtocolError(METHOD_NOT_FOUND, f"Method not found: {method}")

    def _call_tool(self, params):
        name = params.get("name")
        arguments = params.get("arguments", {})
        if not isinstance(name, str):
            raise ProtocolError(INVALID_PARAMS, "tools/call: name (string) is required")
        if arguments is None:
            arguments = {}
        if not isinstance(arguments, dict):
            raise ProtocolError(INVALID_PARAMS, "tools/call: arguments must be an object")
        if name not in TOOLS_BY_NAME:
            raise ProtocolError(INVALID_PARAMS, f"Unknown tool: {name}", {"tools": list(TOOLS_BY_NAME)})
        try:
            text, structured, is_error = call(self.kb, name, arguments)
        except ToolInputError as error:  # the model can fix its arguments: a tool error, not a protocol error
            text, structured, is_error = f"Invalid arguments for {name}: {error}", None, True
        result = {"content": [{"type": "text", "text": text}], "isError": is_error}
        if structured is not None:
            result["structuredContent"] = structured
        return result
