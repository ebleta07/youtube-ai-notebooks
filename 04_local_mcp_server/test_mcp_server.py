#!/usr/bin/env python3
"""End-to-end stdio JSON-RPC 2.0 & sandbox verification for mcp_network_server.py."""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def send(proc: subprocess.Popen, payload: dict, expect_reply: bool = True) -> dict | None:
    proc.stdin.write(json.dumps(payload, separators=(",", ":")) + "\n")
    proc.stdin.flush()
    if not expect_reply:
        return None
    line = proc.stdout.readline()
    if not line:
        raise RuntimeError(f"EOF waiting for reply to {payload.get('method')}")
    return json.loads(line)


def main() -> None:
    t0 = time.perf_counter()
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "mcp_network_server.py"), "--lab-dir", str(ROOT / "network_lab")],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        cwd=str(ROOT),
    )
    try:
        init = send(proc, {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "smoke", "version": "1.0"}},
        })
        assert init["result"]["serverInfo"]["name"] == "network-audit-mcp", init

        send(proc, {"jsonrpc": "2.0", "method": "notifications/initialized"}, expect_reply=False)

        ping = send(proc, {"jsonrpc": "2.0", "id": 2, "method": "ping"})
        assert ping["result"] == {}, ping

        tlist = send(proc, {"jsonrpc": "2.0", "id": 3, "method": "tools/list"})
        tools = tlist["result"]["tools"]
        tools_bytes = len(json.dumps(tlist["result"], separators=(",", ":")))
        assert [t["name"] for t in tools] == [
            "list_lab_files", "read_config", "read_syslog", "run_network_audit",
        ], tools

        files = send(proc, {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "list_lab_files", "arguments": {}}})
        files_obj = json.loads(files["result"]["content"][0]["text"])
        assert files_obj["configs"] == ["core-rtr-01.cfg", "edge-rtr-02.cfg"], files_obj

        cfg = send(proc, {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "read_config", "arguments": {"filename": "edge-rtr-02.cfg"}}})
        assert not cfg["result"]["isError"] and "mtu 1500" in cfg["result"]["content"][0]["text"], cfg

        log_res = send(proc, {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "read_syslog", "arguments": {"filename": "2026-11-30-bgp-flap.log"}}})
        assert not log_res["result"]["isError"] and "BFD_SESS_DOWN" in log_res["result"]["content"][0]["text"], log_res

        audit = send(proc, {"jsonrpc": "2.0", "id": 7, "method": "tools/call", "params": {"name": "run_network_audit", "arguments": {}}})
        audit_obj = json.loads(audit["result"]["content"][0]["text"])
        assert audit_obj["summary"] == {"critical": 2, "warn": 1, "pass": 1}, audit_obj

        esc1 = send(proc, {"jsonrpc": "2.0", "id": 8, "method": "tools/call", "params": {"name": "read_config", "arguments": {"filename": "../README.md"}}})
        assert esc1["result"]["isError"] and "Access denied" in esc1["result"]["content"][0]["text"], esc1

        esc2 = send(proc, {"jsonrpc": "2.0", "id": 9, "method": "tools/call", "params": {"name": "read_config", "arguments": {"filename": "/etc/passwd"}}})
        assert esc2["result"]["isError"] and "Access denied" in esc2["result"]["content"][0]["text"], esc2

        proc.stdin.close()
        rc = proc.wait(timeout=5)
        stderr_txt = proc.stderr.read().strip()
        assert rc == 0, f"Unexpected exit code {rc}: {stderr_txt}"
    finally:
        if proc.poll() is None:
            proc.kill()

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
    print(json.dumps({
        "status": "PASS",
        "tools_count": len(tools),
        "tools_list_bytes": tools_bytes,
        "tools_list_est_tokens": round(tools_bytes / 4),
        "audit_summary": audit_obj["summary"],
        "audit_elapsed_ms": audit_obj["elapsed_ms"],
        "sandbox_escapes_blocked": ["../README.md", "/etc/passwd"],
        "smoke_test_elapsed_ms": elapsed_ms,
        "stderr": stderr_txt.splitlines(),
    }, indent=2))


if __name__ == "__main__":
    main()
