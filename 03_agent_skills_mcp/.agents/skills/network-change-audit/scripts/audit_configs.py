#!/usr/bin/env python3
"""Deterministic pre-change auditor for Cisco IOS-style configs and syslogs."""
import ipaddress
import json
import re
import sys
import time
from pathlib import Path


def parse_config(path: Path) -> dict:
    """Extract hostname, interfaces, BGP neighbors, and ACL rules from a .cfg file."""
    text = path.read_text(encoding="utf-8")
    host_m = re.search(r"(?m)^hostname\s+(\S+)", text)
    hostname = host_m.group(1) if host_m else path.stem

    interfaces: list[dict] = []
    cur_if: dict | None = None
    cur_acl: str | None = None
    wide_acls: list[dict] = []

    bgp_asn: int | None = None
    neighbors: dict[str, dict] = {}

    for raw in text.splitlines():
        line = raw.rstrip()
        stripped = line.strip()
        if not stripped or stripped == "!":
            if stripped == "!":
                cur_if = None
            continue

        if m := re.match(r"^interface\s+(\S+)", stripped):
            cur_acl = None
            cur_if = {"name": m.group(1), "mtu": 1500, "ip": None, "network": None, "bfd": None}
            interfaces.append(cur_if)
        elif cur_if is not None and line.startswith(" "):
            if m := re.match(r"^mtu\s+(\d+)", stripped):
                cur_if["mtu"] = int(m.group(1))
            elif m := re.match(r"^ip address\s+(\d+\.\d+\.\d+\.\d+)\s+(\d+\.\d+\.\d+\.\d+)", stripped):
                iface = ipaddress.IPv4Interface(f"{m.group(1)}/{m.group(2)}")
                cur_if["ip"] = str(iface.ip)
                cur_if["network"] = str(iface.network)
            elif m := re.match(r"^bfd interval\s+(\d+)\s+min_rx\s+(\d+)\s+multiplier\s+(\d+)", stripped):
                cur_if["bfd"] = {
                    "interval": int(m.group(1)),
                    "min_rx": int(m.group(2)),
                    "multiplier": int(m.group(3)),
                }
        elif m := re.match(r"^router bgp\s+(\d+)", stripped):
            cur_if = None
            cur_acl = None
            bgp_asn = int(m.group(1))
        elif bgp_asn is not None and (m := re.match(r"^neighbor\s+(\d+\.\d+\.\d+\.\d+)\s+(.+)", stripped)):
            ip, rest = m.group(1), m.group(2)
            nb = neighbors.setdefault(ip, {"ip": ip, "remote_as": None, "fall_over_bfd": False})
            if rm := re.match(r"remote-as\s+(\d+)", rest):
                nb["remote_as"] = int(rm.group(1))
            elif rest == "fall-over bfd":
                nb["fall_over_bfd"] = True
        elif m := re.match(r"^ip access-list extended\s+(\S+)", stripped):
            cur_if = None
            cur_acl = m.group(1)
        elif cur_acl and re.match(r"^permit\s+ip\s+any\s+any\b", stripped):
            wide_acls.append({"router": hostname, "acl": cur_acl, "rule": stripped})

    return {
        "file": path.name,
        "hostname": hostname,
        "interfaces": interfaces,
        "bgp_asn": bgp_asn,
        "neighbors": neighbors,
        "wide_acls": wide_acls,
    }


def audit_lab(lab_dir: Path) -> dict:
    """Audit all configs and incident syslogs in lab_dir and return structured findings."""
    t0 = time.perf_counter()
    cfg_paths = sorted((lab_dir / "configs").glob("*.cfg"))
    log_paths = sorted((lab_dir / "incidents").glob("*.log"))
    if not cfg_paths:
        raise FileNotFoundError(f"No .cfg files found under {lab_dir / 'configs'}")

    routers = [parse_config(p) for p in cfg_paths]
    by_net: dict[str, list[tuple[dict, dict]]] = {}
    for r in routers:
        for iface in r["interfaces"]:
            if iface["network"] and iface["name"] != "Loopback0":
                by_net.setdefault(iface["network"], []).append((r, iface))

    findings: list[dict] = []
    for net, endpoints in sorted(by_net.items()):
        if len(endpoints) != 2:
            continue
        (r1, i1), (r2, i2) = endpoints
        if i1["mtu"] != i2["mtu"]:
            findings.append({
                "check": "MTU_MISMATCH",
                "severity": "CRITICAL",
                "subnet": net,
                "detail": f"{r1['hostname']} {i1['name']} mtu={i1['mtu']} vs {r2['hostname']} {i2['name']} mtu={i2['mtu']}",
            })
        if i1["bfd"] != i2["bfd"]:
            findings.append({
                "check": "BFD_TIMER_MISMATCH",
                "severity": "CRITICAL",
                "subnet": net,
                "detail": f"{r1['hostname']} {i1['name']} bfd={i1['bfd']} vs {r2['hostname']} {i2['name']} bfd={i2['bfd']}",
            })
        n1 = r1["neighbors"].get(i2["ip"])
        n2 = r2["neighbors"].get(i1["ip"])
        asn_ok = bool(n1 and n2 and n1["remote_as"] == r2["bgp_asn"] and n2["remote_as"] == r1["bgp_asn"])
        findings.append({
            "check": "BGP_PEER_CHECK",
            "severity": "PASS" if asn_ok else "CRITICAL",
            "subnet": net,
            "detail": (
                f"{r1['hostname']} (AS {r1['bgp_asn']}) <-> {r2['hostname']} (AS {r2['bgp_asn']}) "
                f"fall_over_bfd=({bool(n1 and n1['fall_over_bfd'])}, {bool(n2 and n2['fall_over_bfd'])})"
            ),
        })

    for r in routers:
        for acl in r["wide_acls"]:
            findings.append({
                "check": "WIDE_ACL",
                "severity": "WARN",
                "detail": f"{acl['router']} ACL {acl['acl']} allows '{acl['rule']}'",
            })

    bfd_downs = bgp_downs = mtu_drops = 0
    for lp in log_paths:
        txt = lp.read_text(encoding="utf-8")
        bfd_downs += len(re.findall(r"%BFDFSM-6-BFD_SESS_DOWN", txt))
        bgp_downs += len(re.findall(r"%BGP-5-ADJCHANGE:.*\bDown\b", txt))
        mtu_drops += len(re.findall(r"%IP-4-MTU_EXCEEDED", txt))

    critical = sum(1 for f in findings if f["severity"] == "CRITICAL")
    warn = sum(1 for f in findings if f["severity"] == "WARN")
    passed = sum(1 for f in findings if f["severity"] == "PASS")
    return {
        "lab_dir": str(lab_dir),
        "configs_scanned": [r["file"] for r in routers],
        "syslog_events": {"bfd_down": bfd_downs, "bgp_down": bgp_downs, "mtu_exceeded": mtu_drops},
        "summary": {"critical": critical, "warn": warn, "pass": passed},
        "findings": findings,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000, 2),
    }


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("network_lab")
    report = audit_lab(target)
    print(json.dumps(report, indent=2))
    sys.exit(2 if report["summary"]["critical"] > 0 else 0)
