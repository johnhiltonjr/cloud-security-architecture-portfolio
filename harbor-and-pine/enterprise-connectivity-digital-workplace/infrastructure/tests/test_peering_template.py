"""Static checks on the COMPILED ARM template for the A1 peering module.

What this proves: every peering the template can produce has the hub on one side (so no
spoke<->spoke pair is expressible), both directions exist, and the security flags are fixed.
What it does NOT prove: that Azure accepts the deployment or that traffic flows (what-if and
the network tests do that).

Template source, in order:
  1. ECDW_COMPILED_TEMPLATE (CI sets this after the build step; a missing file FAILS the test)
  2. compile main.bicep with $BICEP or `bicep` on PATH
  3. otherwise skip (local machine without the Bicep CLI)
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

INFRA = Path(__file__).resolve().parents[1]
PEERING_TYPE = "Microsoft.Network/virtualNetworks/virtualNetworkPeerings"
FLAGS = {
    "allowVirtualNetworkAccess": True,
    "allowForwardedTraffic": False,  # no NVA (D-04)
    "allowGatewayTransit": False,    # no gateway in the hub
    "useRemoteGateways": False,
}
HUB = "parameters('hubVnetName')"
SPOKE = "parameters('spokeVnetNames')[copyIndex()]"


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    env_path = os.environ.get("ECDW_COMPILED_TEMPLATE")
    if env_path:
        path = Path(env_path)
        assert path.is_file(), f"ECDW_COMPILED_TEMPLATE is set but {path} does not exist"
        return json.loads(path.read_text())
    bicep = os.environ.get("BICEP") or shutil.which("bicep")
    if not bicep:
        pytest.skip("no compiled template and no Bicep CLI (set ECDW_COMPILED_TEMPLATE or BICEP)")
    out = tmp_path_factory.mktemp("bicep") / "main.json"
    subprocess.run([bicep, "build", str(INFRA / "main.bicep"), "--outfile", str(out)], check=True)
    return json.loads(out.read_text())


@pytest.fixture(scope="module")
def peering_deployment(template):
    found = [r for r in template["resources"] if r.get("name") == "hp-ecdw-peering"]
    assert len(found) == 1, "expected exactly one peering module deployment"
    return found[0]


def peerings(deployment):
    return [r for r in deployment["properties"]["template"]["resources"] if r["type"] == PEERING_TYPE]


def test_module_inputs_are_only_one_hub_and_a_spoke_list(peering_deployment):
    assert set(peering_deployment["properties"]["parameters"]) == {"hubVnetName", "spokeVnetNames"}


def test_peering_waits_for_the_vnets(peering_deployment):
    assert "networks" in peering_deployment.get("dependsOn", [])


def test_two_directions_one_per_spoke(peering_deployment):
    ps = peerings(peering_deployment)
    assert len(ps) == 2, "expected hub->spoke and spoke->hub resource definitions"
    for p in ps:
        assert p["copy"]["count"] == "[length(parameters('spokeVnetNames'))]"


def test_every_peering_has_the_hub_on_exactly_one_side(peering_deployment):
    directions = set()
    for p in peerings(peering_deployment):
        local = p["name"].split(",")[1].strip()            # first format() argument = parent VNet
        remote = p["properties"]["remoteVirtualNetwork"]["id"]
        if local.startswith(HUB) and SPOKE in remote:
            directions.add("hub->spoke")
        elif local.startswith(SPOKE) and HUB in remote:
            directions.add("spoke->hub")
        else:
            pytest.fail(f"peering without the hub on one side: {p['name']} -> {remote}")
    assert directions == {"hub->spoke", "spoke->hub"}


@pytest.mark.parametrize("flag, expected", FLAGS.items())
def test_security_flags_are_fixed(peering_deployment, flag, expected):
    for p in peerings(peering_deployment):
        assert p["properties"][flag] is expected, f"{p['name']}: {flag}"


def test_plan_has_one_hub_and_three_spokes():
    plan = json.loads((INFRA / "network-plan.json").read_text())
    roles = [n["role"] for n in plan["networks"]]
    assert roles.count("hub") == 1 and len(roles) - 1 == 3
