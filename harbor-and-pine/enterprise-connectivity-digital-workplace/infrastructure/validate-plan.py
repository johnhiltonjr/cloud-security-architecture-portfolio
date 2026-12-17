"""Offline candidate address validation. Does not contact Azure or validate live IPAM."""
from ipaddress import IPv4Network
import json
from pathlib import Path

plan = json.loads(Path(__file__).with_name("network-plan.json").read_text())
networks = plan["networks"]

def require(condition, message):
    if not condition:
        raise ValueError(message)

require(plan["region"] == "southcentralus", "Unexpected lab region")
require(len(networks) == 4, "Expected exactly four networks")
require({n["role"] for n in networks} == {"hub", "prod", "nonprod", "avd"}, "Unexpected roles")
require(len({n["vnetName"] for n in networks}) == 4, "Duplicate VNet name")
require(len({n["nsgName"] for n in networks}) == 4, "Duplicate NSG name")
seen = []
for n in networks:
    vnet = IPv4Network(n["addressPrefix"], strict=True)
    subnet = IPv4Network(n["subnetPrefix"], strict=True)
    require(vnet.subnet_of(IPv4Network("10.0.0.0/8")), f"Non-proposed private space: {vnet}")
    require(subnet.subnet_of(vnet), f"Subnet outside VNet: {subnet}")
    require(subnet.prefixlen <= 29, f"Subnet too small: {subnet}")
    require(all(not vnet.overlaps(old) for old in seen), f"VNet overlap: {vnet}")
    seen.append(vnet)
    print(f"PASS: {n['role']:8} {vnet} contains {subnet}")
print("PASS: four distinct candidate VNets and contained subnets.")
print("NOT VALIDATED: live IPAM, compiler, Azure scope, policy or connectivity.")
