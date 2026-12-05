# YouTube AI Notebooks

Companion runnable notebooks, Agent Skills, and MCP demos for hands-on local AI engineering walkthroughs — built to run locally with **Ollama**, **Python**, and zero paid API keys.

## Episodes & Companion Code

| Episode | Companion Code | Video | Description |
| :--- | :--- | :--- | :--- |
| **01** | [`01_agent_handoff/agent_handoff.ipynb`](01_agent_handoff/agent_handoff.ipynb) | [Watch EP01](https://youtu.be/A6MHfnlWmtE) | **3 Local AI Agents on Live NYC Data** — Weather, NYC Permitted Events, and Live NYC DOT Traffic specialist agents coordinated by an Orchestrator with typed `Handoff` contracts and grounding validation. |
| **02** | [`01_agent_handoff/agent_handoff.ipynb`](01_agent_handoff/agent_handoff.ipynb) | [Watch EP02](https://youtu.be/5vzb5TNsZec) | **Inside an Agent Loop (No Frameworks)** — Tracing every `/api/chat` call, `Tool.spec()`, the 35-line `Agent.run()` loop, and the 4-word `BKN = Brooklyn Bridge` fix in Cells 2, 6, 7, and 8. |

## Quick Start

### Episodes 01–02 (Jupyter + Ollama)
1. Install [Ollama](https://ollama.com/) and pull a tool-calling model (for example `ollama pull qwen3:8b`).
2. Clone this repo:
   ```bash
   git clone https://github.com/ebleta07/youtube-ai-notebooks.git
   cd youtube-ai-notebooks
   ```
3. Open [`01_agent_handoff/agent_handoff.ipynb`](01_agent_handoff/agent_handoff.ipynb) in JupyterLab or VS Code and run the cells from top to bottom.

## Data Sources (Episodes 01–02 — All Anonymous / Free)
- **Weather:** Open-Meteo API
- **NYC Permitted Events:** NYC Open Data (`tvpp-9vvx`)
- **NYC Real-Time Traffic Speeds:** NYC DOT (`i4gi-tjb9`)
