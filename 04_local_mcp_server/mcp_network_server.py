#!/usr/bin/env python3
"""Zero-dependency Python stdio MCP server for scoped Cisco network lab auditing."""
import argparse
import json
import sys
from pathlib import Path

from audit_core import audit_lab

SERVER_INFO = {"name": "network-audit-mcp", "version": "1.0.0"}
SUPPORTED_PROTOCOL = "2024-11-05"

TOOLS = [
    {
        "name": "list_lab_files",
        "description": "List router config (.cfg) and incident syslog (.log) filenames inside the scoped network lab.",
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
    {
        "name": "read_config",
        "description": "Read a single Cisco IOS router config (.cfg) by filename from the scoped configs directory.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "Config filename, for example edge-rtr-02.cfg",
                }
            },
            "required": ["filename"],
            "additionalProperties": False,
        },
    },
    {
        "name": "read_syslog",
        "description": "Read an incident syslog (.log) file by filename from the scoped incidents directory.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "description": "Syslog filename, for example 2026-11-30-bgp-flap.log",
                }
            },
            "required": ["filename"],
            "additionalProperties": False,
        },
    },
    {
        "name": "run_network_audit",
        "description": (
            "Run the deterministic /30 peer audit across all router configs and syslogs in the lab. "
            "Returns CRITICAL/WARN/PASS findings for MTU, BFD timers, BGP ASNs, wide ACLs, and syslog counts."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {},
            "additionalProperties": False,
        },
    },
]


def log(msg: str) -> None:
    """Write diagnostic logs strictly to stderr so stdout stays valid JSON-RPC."""
    print(f"[network-audit-mcp] {msg}", file=sys.stderr, flush=True)


def safe_resolve(base_dir: Path, filename: str) -> Path:
    """Resolve filename strictly inside base_dir, blocking path traversal."""
    if not isinstance(filename, str) or not filename.strip():
        raise ValueError("filename must be a non-empty string")
    root = base_dir.resolve()
    candidate = (root / filename).resolve()
    if not candidate.is_relative_to(root) or candidate == root:
        raise PermissionError(f"Access denied: path outside allowed directory ({filename})")
    if not candidate.is_file():
        raise FileNotFoundError(f"File not found in scoped directory: {filename}")
    return candidate


def _tool_result(text: str, is_error: bool = False) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}


def call_tool(lab_dir: Path, name: str, args: dict) -> tuple[dict | None, str | None]:
    """Dispatch a tools/call invocation and return (mcp_result, rpc_error_msg)."""
    try:
        if name == "list_lab_files":
            payload = {
                "configs": sorted(p.name for p in (lab_dir / "configs").glob("*.cfg")),
                "incidents": sorted(p.name for p in (lab_dir / "incidents").glob("*.log")),
            }
            return _tool_result(json.dumps(payload, indent=2)), None
        if name == "read_config":
            path = safe_resolve(lab_dir / "configs", args.get("filename", ""))
            return _tool_result(path.read_text(encoding="utf-8")), None
        if name == "read_syslog":
            path = safe_resolve(lab_dir / "incidents", args.get("filename", ""))
            return _tool_result(path.read_text(encoding="utf-8")), None
        if name == "run_network_audit":
            return _tool_result(json.dumps(audit_lab(lab_dir), indent=2)), None
        return None, f"Unknown tool: {name}"
    except (PermissionError, FileNotFoundError, ValueError) as exc:
        return _tool_result(f"Error: {exc}", is_error=True), None


def _rpc_result(req_id, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "result": result}


def _rpc_error(req_id, code: int, message: str) -> dict:
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}


def handle_request(req: dict, lab_dir: Path) -> dict | None:
    """Process one JSON-RPC message; return None for notifications."""
    if not isinstance(req, dict) or req.get("jsonrpc") != "2.0":
        return _rpc_error(None, -32600, "Invalid Request")

    method = req.get("method")
    params = req.get("params") or {}
    if not isinstance(method, str):
        return _rpc_error(req.get("id"), -32600, "Invalid Request: missing method")

    # JSON-RPC notifications have no "id" and must never produce a stdout reply.
    if "id" not in req:
        log(f"Notification received: {method}")
        return None

    req_id = req["id"]
    if method == "initialize":
        proto = params.get("protocolVersion") or SUPPORTED_PROTOCOL
        return _rpc_result(req_id, {
            "protocolVersion": proto,
            "capabilities": {"tools": {}},
            "serverInfo": SERVER_INFO,
        })
    if method == "ping":
        return _rpc_result(req_id, {})
    if method == "tools/list":
        return _rpc_result(req_id, {"tools": TOOLS})
    if method == "tools/call":
        tool_name = params.get("name", "")
        tool_args = params.get("arguments") or {}
        if not isinstance(tool_args, dict):
            return _rpc_error(req_id, -32602, "Invalid params: arguments must be an object")
        result, err_msg = call_tool(lab_dir, tool_name, tool_args)
        if err_msg is not None:
            return _rpc_error(req_id, -32602, err_msg)
        return _rpc_result(req_id, result)
    return _rpc_error(req_id, -32601, f"Method not found: {method}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lab-dir", type=Path, default=Path(__file__).resolve().parent / "network_lab")
    args = ap.parse_args()
    lab_dir = args.lab_dir.resolve()
    log(f"Ready on stdio (lab_dir={lab_dir})")

    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = _rpc_error(None, -32700, f"Parse error: {exc.msg}")
        else:
            resp = handle_request(req, lab_dir)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, separators=(",", ":")) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
