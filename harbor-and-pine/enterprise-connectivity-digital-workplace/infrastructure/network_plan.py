"""Offline validation rules for the ECDW candidate network plan.

Pure functions only: no Azure calls, no live IPAM. Used by validate-plan.py (CLI)
and tests/test_network_plan.py (pytest). A passing result means the plan is
internally consistent; it says nothing about overlap with live networks.
"""
from __future__ import annotations

import json
from ipaddress import IPv4Network
from pathlib import Path

PLAN_PATH = Path(__file__).with_name("network-plan.json")
EXPECTED_REGION = "southcentralus"
EXPECTED_ROLES = {"hub", "prod", "nonprod", "avd"}
PROPOSED_SPACE = IPv4Network("10.0.0.0/8")
SMALLEST_SUBNET_PREFIX = 29  # Azure reserves 5 addresses per subnet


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
    for n in networks:
        role = n.get("role", "?")
        try:
            vnet = IPv4Network(n["addressPrefix"], strict=True)
            subnet = IPv4Network(n["subnetPrefix"], strict=True)
        except (KeyError, ValueError) as exc:
            errors.append(f"{role}: invalid prefix ({exc})")
            continue
        if not vnet.subnet_of(PROPOSED_SPACE):
            errors.append(f"{role}: {vnet} is outside proposed private space {PROPOSED_SPACE}")
        if not subnet.subnet_of(vnet):
            errors.append(f"{role}: subnet {subnet} is outside VNet {vnet}")
        if subnet.prefixlen > SMALLEST_SUBNET_PREFIX:
            errors.append(f"{role}: subnet {subnet} is smaller than /{SMALLEST_SUBNET_PREFIX}")
        for other in seen:
            if vnet.overlaps(other):
                errors.append(f"{role}: VNet {vnet} overlaps {other}")
        seen.append(vnet)

    return errors


def overlaps_existing(plan: dict, existing_prefixes: list[str]) -> list[str]:
    """Compare candidate VNets with prefixes taken from a (sanitized) live inventory."""
    hits = []
    existing = [IPv4Network(p, strict=False) for p in existing_prefixes]
    for n in plan.get("networks", []):
        vnet = IPv4Network(n["addressPrefix"], strict=True)
        hits += [f"{n['role']}: {vnet} overlaps existing {e}" for e in existing if vnet.overlaps(e)]
    return hits
