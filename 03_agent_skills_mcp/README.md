# Episode 03 Demo — Agent Skills + MCP in Practice (Network Engineer Helper)

Companion repository for **Practical AI Agents · Episode 03**, showing how **Agent Skills** (`SKILL.md` + `scripts/`) and **MCP** (`.mcp.json`) work together on a realistic Cisco IOS pre-change network audit with **zero paid API keys**.

## Layout

```text
03_agent_skills_mcp/
├── .mcp.json                                      # Scoped MCP filesystem server -> ./network_lab
├── .agents/skills/network-change-audit/
│   ├── SKILL.md                                   # agentskills.io spec (progressive disclosure)
│   └── scripts/audit_configs.py                   # Deterministic stdlib Python config/syslog auditor
├── .claude/skills/network-change-audit -> ../../.agents/skills/network-change-audit
└── network_lab/
    ├── configs/core-rtr-01.cfg
    ├── configs/edge-rtr-02.cfg
    └── incidents/2026-11-30-bgp-flap.log
```

## Run the deterministic auditor directly

```bash
python3 .agents/skills/network-change-audit/scripts/audit_configs.py network_lab
```

Exit code `2` indicates `CRITICAL` findings (`MTU_MISMATCH` + `BFD_TIMER_MISMATCH`), `0` indicates clean.

## Test with Claude Code (strictly scoped to this repo's MCP server)

```bash
claude -p \
  --strict-mcp-config --mcp-config .mcp.json \
  --allowedTools "Skill,Read,Bash(python3 *),mcp__network-lab__*" \
  "BGP peer 10.255.1.1 on edge-rtr-02 is flapping. Run a pre-change network audit and give me the severity report."
```
