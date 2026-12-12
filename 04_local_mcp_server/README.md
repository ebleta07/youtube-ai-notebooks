# Episode 04 — Local Python `stdio` MCP Server (Zero Third-Party Dependencies)

Companion repo for **Practical AI Agents · Episode 04**: building a local Model Context Protocol (`MCP`) server from scratch in pure Python standard library over `stdio` JSON-RPC 2.0, wired into `.mcp.json` with zero paid API keys, zero Node.js, and zero `pip install`s.

## Files

- [`mcp_network_server.py`](mcp_network_server.py) — 182-line pure-stdlib Python `stdio` MCP server (`initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`) with `safe_resolve()` path-traversal confinement and `stderr`-only logging.
- [`audit_core.py`](audit_core.py) — Deterministic Cisco IOS `/30` peer, MTU, BFD, BGP, ACL, and syslog auditor.
- [`.mcp.json`](.mcp.json) — MCP client launch config (`python3 mcp_network_server.py --lab-dir ./network_lab`).
- [`test_mcp_server.py`](test_mcp_server.py) — Subprocess end-to-end JSON-RPC 2.0 & sandbox escape verification test.
- [`network_lab/`](network_lab/) — Cisco IOS configs (`core-rtr-01.cfg`, `edge-rtr-02.cfg`) and BGP flap syslog (`2026-11-30-bgp-flap.log`).

## Exposed MCP Tools (4 tools · 1,173 bytes · ~293 tokens)

1. `list_lab_files` — Lists `.cfg` configs and `.log` incident syslogs inside `./network_lab`.
2. `read_config(filename)` — Reads a `.cfg` file inside `./network_lab/configs/` (blocks `../` and absolute paths).
3. `read_syslog(filename)` — Reads a `.log` file inside `./network_lab/incidents/` (blocks `../` and absolute paths).
4. `run_network_audit` — Runs `audit_lab()` and returns compact JSON (`CRITICAL` / `WARN` / `PASS`, syslog counts, and `elapsed_ms`).

## Quick Start

Run the automated subprocess smoke test:

```bash
python3 test_mcp_server.py
```

Run directly with Claude Code scoped strictly to this `.mcp.json`:

```bash
claude -p "BGP peer 10.255.1.1 on edge-rtr-02 is flapping. Use the network-audit MCP tools to diagnose what is breaking it and give me the exact router fix." \
  --strict-mcp-config \
  --mcp-config .mcp.json \
  --allowedTools "mcp__network-audit__*"
```
