#!/usr/bin/env python3
"""A minimal MCP client over stdio, for tests and for trying the server by hand.

It starts ``server.py`` as a subprocess, connects the way a dual-era client does (probe with ``server/discover``;
fall back to the ``initialize`` handshake if the server does not answer it as a modern server), then makes the calls
given on the command line and prints a readable transcript:

    python client.py --root <project> tools/list
    python client.py --root <project> search_knowledge '{"query": "money rounding", "k": 2}' get_decision '{"id": "2"}'
    python client.py --root <project> --era legacy --raw list_decisions

``--era legacy`` forces the 2025-11-25 ``initialize`` handshake; ``--raw`` prints the JSON-RPC lines exchanged.
"""
import argparse
import json
import os
import queue
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
MODERN = "2026-07-28"
LEGACY = "2025-11-25"
CLIENT_INFO = {"name": "project-knowledge-client", "version": "1.0.0"}


class McpError(Exception):
    def __init__(self, error):
        super().__init__(f"{error.get('code')}: {error.get('message')}")
        self.code, self.data = error.get("code"), error.get("data")


class McpClient:
    def __init__(self, root, era="auto", timeout=20.0, env=None, on_message=None):
        self.root, self.era, self.timeout = root, era, timeout
        self.version = None
        self.on_message = on_message or (lambda direction, line: None)
        self._next_id = 0
        self._lines = queue.Queue()
        self.process = subprocess.Popen(
            [sys.executable, os.path.join(HERE, "server.py"), "--root", root],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
        self.stderr = []
        self._readers = [threading.Thread(target=self._read, daemon=True),
                         threading.Thread(target=self._read_stderr, daemon=True)]
        for reader in self._readers:
            reader.start()

    def _read(self):
        for raw in self.process.stdout:
            self._lines.put(raw.decode("utf-8"))
        self._lines.put(None)

    def _read_stderr(self):
        for raw in self.process.stderr:
            self.stderr.append(raw.decode("utf-8", errors="replace").rstrip())

    def send(self, message):
        line = json.dumps(message, ensure_ascii=False)
        self.on_message("→", line)
        self.process.stdin.write(line.encode("utf-8") + b"\n")
        self.process.stdin.flush()

    def receive(self):
        line = self._lines.get(timeout=self.timeout)
        if line is None:
            raise EOFError("the server closed its output")
        self.on_message("←", line.rstrip("\n"))
        return json.loads(line)

    def request(self, method, params=None):
        """Send a request and return its result; raise McpError for an error response."""
        self._next_id += 1
        params = dict(params or {})
        if self.version == MODERN or (self.version is None and method == "server/discover"):
            params["_meta"] = {"io.modelcontextprotocol/protocolVersion": MODERN,
                               "io.modelcontextprotocol/clientInfo": CLIENT_INFO,
                               "io.modelcontextprotocol/clientCapabilities": {}}
        message = {"jsonrpc": "2.0", "id": self._next_id, "method": method}
        if params:
            message["params"] = params
        self.send(message)
        while True:
            response = self.receive()
            if response.get("id") == self._next_id:
                if "error" in response:
                    raise McpError(response["error"])
                return response["result"]

    def notify(self, method, params=None):
        message = {"jsonrpc": "2.0", "method": method}
        if params:
            message["params"] = params
        self.send(message)

    def connect(self):
        """Agree on a protocol version. Returns the server's discover or initialize result."""
        if self.era in ("auto", "modern"):
            try:
                result = self.request("server/discover")
                self.version = MODERN
                return result
            except McpError as error:
                if self.era == "modern" or error.code == -32022:
                    raise
            except queue.Empty:
                if self.era == "modern":
                    raise
        result = self.request("initialize", {"protocolVersion": LEGACY, "capabilities": {},
                                             "clientInfo": CLIENT_INFO})
        self.version = result["protocolVersion"]
        self.notify("notifications/initialized")
        return result

    def list_tools(self):
        return self.request("tools/list")["tools"]

    def call_tool(self, name, arguments=None):
        return self.request("tools/call", {"name": name, "arguments": arguments or {}})

    def close(self):
        """Close the server's input (the stdio shutdown signal) and wait for it to exit."""
        try:
            self.process.stdin.close()
            code = self.process.wait(timeout=self.timeout)
        except subprocess.TimeoutExpired:
            self.process.kill()
            code = self.process.wait()
        for reader in self._readers:
            reader.join(timeout=self.timeout)
        self.process.stdout.close()
        self.process.stderr.close()
        return code

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def _calls(tokens):
    """``['tools/list', 'search_knowledge', '{"query": "x"}']`` -> ``[('tools/list', None), ('search…', {…})]``."""
    calls, i = [], 0
    while i < len(tokens):
        name, arguments = tokens[i], None
        if i + 1 < len(tokens) and tokens[i + 1].lstrip().startswith("{"):
            arguments = json.loads(tokens[i + 1])
            i += 1
        calls.append((name, arguments))
        i += 1
    return calls


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--root", required=True, help="the project the server indexes")
    parser.add_argument("--era", choices=("auto", "modern", "legacy"), default="auto")
    parser.add_argument("--raw", action="store_true", help="print every JSON-RPC line exchanged")
    parser.add_argument("calls", nargs="*", help="'tools/list', or a tool name optionally followed by JSON arguments")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    printer = (lambda direction, line: print(f"{direction} {line}")) if args.raw else None
    with McpClient(os.path.abspath(args.root), args.era, on_message=printer) as client:
        info = client.connect()
        server = info.get("serverInfo") or info.get("_meta", {}).get("io.modelcontextprotocol/serverInfo", {})
        print(f"# connected: protocol {client.version}, server {server.get('name')} {server.get('version')}")
        for name, arguments in _calls(args.calls):
            if name == "tools/list":
                tools = client.list_tools()
                print(f"\n$ tools/list\n" + "\n".join(f"- {t['name']}: {t['title']}" for t in tools))
                continue
            shown = json.dumps(arguments or {}, ensure_ascii=False)
            print(f"\n$ {name} {shown}")
            try:
                result = client.call_tool(name, arguments)
            except McpError as error:
                print(f"protocol error {error}")
                continue
            for block in result["content"]:
                print(block.get("text", ""))
            if result.get("isError"):
                print("(isError: true)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
