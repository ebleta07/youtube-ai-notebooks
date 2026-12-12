# YouTube AI Notebooks

Companion runnable notebooks, Agent Skills, and MCP demos for hands-on local AI engineering walkthroughs — built to run locally with **Ollama**, **Python**, and zero paid API keys.

## Episodes & Companion Code

| Episode | Companion Code | Video | Description |
| :--- | :--- | :--- | :--- |
| **01** | [`01_agent_handoff/agent_handoff.ipynb`](01_agent_handoff/agent_handoff.ipynb) | [Watch EP01](https://youtu.be/A6MHfnlWmtE) | **3 Local AI Agents on Live NYC Data** — Weather, NYC Permitted Events, and Live NYC DOT Traffic specialist agents coordinated by an Orchestrator with typed `Handoff` contracts and grounding validation. |
| **02** | [`01_agent_handoff/agent_handoff.ipynb`](01_agent_handoff/agent_handoff.ipynb) | [Watch EP02](https://youtu.be/5vzb5TNsZec) | **Inside an Agent Loop (No Frameworks)** — Tracing every `/api/chat` call, `Tool.spec()`, the 35-line `Agent.run()` loop, and the 4-word `BKN = Brooklyn Bridge` fix in Cells 2, 6, 7, and 8. |
| **03** | [`03_agent_skills_mcp/`](03_agent_skills_mcp/) | [Watch EP03](https://youtu.be/-x4rZDcag6w) | **Agent Skills + MCP in Practice (Network Audit Helper)** — Combining an `agentskills.io` `SKILL.md` + deterministic Python auditor (`audit_configs.py`) with a scoped `@modelcontextprotocol/server-filesystem` server on a Cisco IOS lab. |
| **04** | [`04_local_mcp_server/`](04_local_mcp_server/) | [Watch EP04](https://youtu.be/2XNhBV_8L7o) | **Build Your First Local MCP Server (`stdio` in Python)** — 182-line pure-stdlib Python `stdio` JSON-RPC 2.0 MCP server (`mcp_network_server.py`), 4 domain tools (`293` tokens vs `5,053`), `safe_resolve()` path sandboxing, and automated pipe smoke tests (`test_mcp_server.py`). |

## Quick Start

### Episodes 01–02 (Jupyter + Ollama)
1. Install [Ollama](https://ollama.com/) and pull a tool-calling model (for example `ollama pull qwen3:8b`).
2. Clone this repo:
   ```bash
   git clone https://github.com/ebleta07/youtube-ai-notebooks.git
   cd youtube-ai-notebooks
   ```
3. Open [`01_agent_handoff/agent_handoff.ipynb`](01_agent_handoff/agent_handoff.ipynb) in JupyterLab or VS Code and run the cells from top to bottom.

### Episode 03 (Agent Skills + Scoped MCP)
See [`03_agent_skills_mcp/README.md`](03_agent_skills_mcp/README.md) to run `audit_configs.py` directly or test with Claude Code (`--strict-mcp-config --mcp-config .mcp.json`).

### Episode 04 (Pure-Python `stdio` MCP Server)
See [`04_local_mcp_server/README.md`](04_local_mcp_server/README.md) to run the 36 ms subprocess pipe test (`python3 test_mcp_server.py`) or connect Claude Code directly to `mcp_network_server.py` with zero third-party dependencies.

## Data Sources (Episodes 01–02 — All Anonymous / Free)
- **Weather:** Open-Meteo API
- **NYC Permitted Events:** NYC Open Data (`tvpp-9vvx`)
- **NYC Real-Time Traffic Speeds:** NYC DOT (`i4gi-tjb9`)
