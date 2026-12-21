"""Static security checks for storage resources in compiled ARM."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest


INFRA = Path(__file__).resolve().parents[1]

STORAGE_TYPE = "Microsoft.Storage/storageAccounts"
DNS_LINK_TYPE = "Microsoft.Network/privateDnsZones/virtualNetworkLinks"
PRIVATE_ENDPOINT_TYPE = "Microsoft.Network/privateEndpoints"
DEPLOYMENT_TYPE = "Microsoft.Resources/deployments"


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    env_path = os.environ.get("ECDW_COMPILED_TEMPLATE")

    if env_path:
        path = Path(env_path)
        assert path.is_file(), f"Compiled template missing: {path}"
        return json.loads(path.read_text())

    bicep = os.environ.get("BICEP") or shutil.which("bicep")

    if not bicep:
        pytest.skip("No compiled template or Bicep CLI available")

    out = tmp_path_factory.mktemp("bicep") / "main.json"

    subprocess.run(
        [
            bicep,
            "build",
            str(INFRA / "main.bicep"),
            "--outfile",
            str(out),
        ],
        check=True,
    )

    return json.loads(out.read_text())


def find_resources(template, resource_type):
    """Find resources of a type at ANY depth, including inside module deployments."""
    found = []
    for resource in template.get("resources", []):
        if resource.get("type") == resource_type:
            found.append(resource)
        if resource.get("type") == DEPLOYMENT_TYPE:
            inner = resource.get("properties", {}).get("template", {})                    # 1. where does the module's template live?
            found.extend(find_resources(inner, resource_type))     # 2. search it the same way
    return found


def test_storage_public_access_disabled(template):
    accounts = find_resources(template, STORAGE_TYPE)

    assert accounts, "No storage accounts found"

    for account in accounts:
        assert account["properties"]["publicNetworkAccess"] == "Disabled"


def test_storage_shared_key_disabled(template):
    accounts = find_resources(template, STORAGE_TYPE)

    assert accounts, "No storage accounts found"

    for account in accounts:
        assert account["properties"]["allowSharedKeyAccess"] is False