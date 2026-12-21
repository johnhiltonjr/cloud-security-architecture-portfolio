"""Offline candidate address validation. Does not contact Azure or validate live IPAM.

Optional: pass a file of existing prefixes (one CIDR per line, e.g. from the
sanitized sandbox inventory) to check the candidates against them.
"""
import sys
from ipaddress import IPv4Network
from pathlib import Path

from network_plan import load_plan, overlaps_existing, validate

plan = load_plan()
errors = validate(plan)
if errors:
    for e in errors:
        print(f"FAIL: {e}")
    sys.exit(1)

for n in plan["networks"]:
    for s in n["subnets"]:
        print(f"PASS: {n['role']:8} {IPv4Network(n['addressPrefix'])} contains {s['name']:18} {IPv4Network(s['prefix'])}"
              + (f"  [{s['purpose']}, {s['privateEndpointNetworkPolicies']}]" if s.get("privateEndpointNetworkPolicies") else ""))
    for r in n.get("reserved", []):
        print(f"PASS: {n['role']:8} reserves {r['name']:18} {IPv4Network(r['prefix'])}  ({r['decision']}; not created)")
print("PASS: four distinct candidate VNets; subnets and reservations contained and non-overlapping; one PE subnet in prod.")

if len(sys.argv) > 1:
    existing = [l.strip() for l in Path(sys.argv[1]).read_text().splitlines() if l.strip() and not l.startswith("#")]
    hits = overlaps_existing(plan, existing)
    for h in hits:
        print(f"FAIL: {h}")
    if hits:
        sys.exit(1)
    print(f"PASS: no overlap with {len(existing)} existing prefixes from {sys.argv[1]}.")
    print("NOT VALIDATED: compiler, Azure scope, policy or connectivity.")
else:
    print("NOT VALIDATED: live IPAM, compiler, Azure scope, policy or connectivity.")
