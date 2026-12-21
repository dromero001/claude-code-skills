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
