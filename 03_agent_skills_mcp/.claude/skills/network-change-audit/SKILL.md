---
name: network-change-audit
description: Audit Cisco IOS-style router configs and syslogs for BGP flaps, BFD timer mismatches, MTU mismatches, and risky ACLs using scripts/audit_configs.py. Use whenever asked for a network audit, pre-change check, or BGP/BFD troubleshooting.
---

# Network Change Audit

Deterministic pre-change audit workflow combining the `network-lab` MCP server with a local Python validator (`scripts/audit_configs.py`).

## Workflow

1. **Discover lab artifacts via MCP (`network-lab`)**: Use the `network-lab` MCP tools (`list_allowed_directories`, then `list_directory` on `network_lab/configs` or `configs` and `incidents`, plus `read_text_file` as needed) to confirm which router configs and incident logs exist.
2. **Run the deterministic Python auditor**: Execute:
   ```bash
   python3 .agents/skills/network-change-audit/scripts/audit_configs.py network_lab
   ```
   Do not eyeball MTU, BFD timers, or subnet masks manually when this script can compute exact diffs. Note that exit code `2` indicates at least one `CRITICAL` finding.
3. **Correlate findings with incident syslogs**: Verify `syslog_events` (`bfd_down`, `bgp_down`, `mtu_exceeded`) against the config mismatches (e.g., `DETECT TIMER EXPIRED` + `MTU_EXCEEDED` on the mismatched interface).
4. **Report using the fixed severity rubric**:
   - **CRITICAL**: Any `MTU_MISMATCH` or `BFD_TIMER_MISMATCH` across a `/30` peer link (quote exact router, interface, and numeric values).
   - **WARN**: Any `WIDE_ACL` (`permit ip any any`) lacking prefix scoping or logging.
   - **PASS**: Verified `BGP_PEER_CHECK` (matching ASNs and `fall-over bfd`).
   - End with exact CLI remediation commands for the defective router.
