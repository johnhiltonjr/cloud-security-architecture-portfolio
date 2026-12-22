"""Offline validation rules for the ECDW candidate network plan.

Pure functions only: no Azure calls, no live IPAM. Used by validate-plan.py (CLI)
and tests/test_network_plan.py (pytest). A passing result means the plan is
internally consistent; it says nothing about overlap with live networks.
"""
from __future__ import annotations

import json
import re
from ipaddress import IPv4Network
from pathlib import Path

PLAN_PATH = Path(__file__).with_name("network-plan.json")
EXPECTED_REGION = "southcentralus"
EXPECTED_ROLES = {"hub", "prod", "nonprod", "avd"}
PROPOSED_SPACE = IPv4Network("10.0.0.0/8")
SMALLEST_SUBNET_PREFIX = 29  # Azure reserves 5 addresses per subnet
PE_MAX_PREFIX = 27           # private endpoint subnet: at least /27 (room for growth)
PE_POLICY = "NetworkSecurityGroupEnabled"  # NSG rules must apply to PE traffic (diagnostic Q1)
PE_ROLE = "prod"             # D-06: the private endpoint lives in the prod spoke
QUARANTINE_PRIORITY = 4090   # allow rules must beat deny-all-inbound (4090) / deny-all-outbound (4091)
RULE_PROTOCOLS = {"Tcp", "Udp"}
RULE_FIELDS = ("id", "name", "direction", "priority", "source", "destination", "protocol", "port", "justification")


def load_plan(path: Path = PLAN_PATH) -> dict:
    return json.loads(Path(path).read_text())


def validate(plan: dict) -> list[str]:
    """Return a list of human-readable errors. An empty list means the plan passed."""
    errors: list[str] = []
    networks = plan.get("networks", [])

    if plan.get("region") != EXPECTED_REGION:
        errors.append(f"Unexpected lab region: {plan.get('region')!r}")
    if len(networks) != 4:
        errors.append(f"Expected exactly four networks, found {len(networks)}")
    roles = {n.get("role") for n in networks}
    if roles != EXPECTED_ROLES:
        errors.append(f"Unexpected roles: {sorted(r for r in roles if r)}")
    for field in ("vnetName", "nsgName"):
        names = [n.get(field) for n in networks]
        if len(set(names)) != len(names):
            errors.append(f"Duplicate {field}")

    seen: list[IPv4Network] = []
    pe_subnets = []
    for n in networks:
        role = n.get("role", "?")
        try:
            vnet = IPv4Network(n["addressPrefix"], strict=True)
        except (KeyError, ValueError) as exc:
            errors.append(f"{role}: invalid prefix ({exc})")
            continue
        if not vnet.subnet_of(PROPOSED_SPACE):
            errors.append(f"{role}: {vnet} is outside proposed private space {PROPOSED_SPACE}")
        for other in seen:
            if vnet.overlaps(other):
                errors.append(f"{role}: VNet {vnet} overlaps {other}")
        seen.append(vnet)

        subnets = n.get("subnets") or []
        if not subnets:
            errors.append(f"{role}: no subnets defined")
        names = [s.get("name") for s in subnets]
        if len(set(names)) != len(names):
            errors.append(f"{role}: duplicate subnet name")
        allocated: list[tuple[str, IPv4Network]] = []
        for s in subnets + (n.get("reserved") or []):
            label = s.get("name", "?")
            try:
                net = IPv4Network(s["prefix"], strict=True)
            except (KeyError, ValueError) as exc:
                errors.append(f"{role}/{label}: invalid prefix ({exc})")
                continue
            if not net.subnet_of(vnet):
                errors.append(f"{role}/{label}: {net} is outside VNet {vnet}")
            if net.prefixlen > SMALLEST_SUBNET_PREFIX:
                errors.append(f"{role}/{label}: {net} is smaller than /{SMALLEST_SUBNET_PREFIX}")
            for other_label, other in allocated:
                if net.overlaps(other):
                    errors.append(f"{role}/{label}: {net} overlaps {other_label} {other}")
            allocated.append((label, net))

        for s in subnets:
            is_pe = s.get("purpose") == "private-endpoints"
            policy = s.get("privateEndpointNetworkPolicies")
            if is_pe:
                pe_subnets.append((role, s))
                try:
                    if IPv4Network(s["prefix"]).prefixlen > PE_MAX_PREFIX:
                        errors.append(f"{role}/{s['name']}: private endpoint subnet must be /{PE_MAX_PREFIX} or larger")
                except (KeyError, ValueError):
                    pass
                if policy != PE_POLICY:
                    errors.append(f"{role}/{s.get('name')}: private endpoint subnet must set "
                                  f"privateEndpointNetworkPolicies={PE_POLICY} so NSG rules apply")
            elif policy is not None:
                errors.append(f"{role}/{s.get('name')}: privateEndpointNetworkPolicies set on a non-PE subnet")

    rule_ids: list[str] = []
    for n in networks:
        role = n.get("role", "?")
        try:
            vnet = IPv4Network(n["addressPrefix"], strict=True)
        except (KeyError, ValueError):
            continue
        priorities: set[tuple[str, int]] = set()
        for r in n.get("securityRules") or []:
            rid = r.get("id", "?")
            missing = [f for f in RULE_FIELDS if r.get(f) in (None, "")]
            if missing:
                errors.append(f"{role}/{rid}: rule missing {missing}")
                continue
            rule_ids.append(rid)
            if r["direction"] not in ("Inbound", "Outbound"):
                errors.append(f"{role}/{rid}: direction must be Inbound or Outbound")
            if not isinstance(r["priority"], int) or not 100 <= r["priority"] < QUARANTINE_PRIORITY:
                errors.append(f"{role}/{rid}: priority must be an integer from 100 to {QUARANTINE_PRIORITY - 1}")
            key = (r["direction"], r["priority"])
            if key in priorities:
                errors.append(f"{role}/{rid}: duplicate {r['direction']} priority {r['priority']}")
            priorities.add(key)
            if r["protocol"] not in RULE_PROTOCOLS:
                errors.append(f"{role}/{rid}: protocol must be Tcp or Udp (no '*')")
            if "*" in str(r["port"]) or "-" in str(r["port"]):
                errors.append(f"{role}/{rid}: port must be a single explicit port")
            for field in ("source", "destination"):
                try:
                    net = IPv4Network(r[field], strict=True)
                    if not net.subnet_of(vnet):
                        errors.append(f"{role}/{rid}: {field} {net} is outside VNet {vnet}")
                except ValueError:
                    errors.append(f"{role}/{rid}: {field} must be a CIDR inside the VNet (no '*' or service tags)")
            if not re.search(r"\bD-\d+", r["justification"]):
                errors.append(f"{role}/{rid}: justification must cite a decision ID (D-nn)")
    if len(set(rule_ids)) != len(rule_ids):
        errors.append("Duplicate security rule id")

    if len(pe_subnets) != 1 or (pe_subnets and pe_subnets[0][0] != PE_ROLE):
        errors.append(f"Expected exactly one private endpoint subnet, in {PE_ROLE} (D-06); "
                      f"found {[r for r, _ in pe_subnets]}")

    return errors


def overlaps_existing(plan: dict, existing_prefixes: list[str]) -> list[str]:
    """Compare candidate VNets with prefixes taken from a (sanitized) live inventory."""
    hits = []
    existing = [IPv4Network(p, strict=False) for p in existing_prefixes]
    for n in plan.get("networks", []):
        vnet = IPv4Network(n["addressPrefix"], strict=True)
        hits += [f"{n['role']}: {vnet} overlaps existing {e}" for e in existing if vnet.overlaps(e)]
    return hits
