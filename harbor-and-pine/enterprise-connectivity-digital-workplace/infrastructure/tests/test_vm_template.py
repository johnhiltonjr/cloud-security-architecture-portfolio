"""Static security checks on the compiled template for the test VMs and the Blob role assignment.

Proves: no public IP anywhere; NICs have no public IP; VM size limited to approved SKUs; boot
diagnostics and a system-assigned identity on every VM; the admin password is a secure parameter;
exactly one role assignment, Storage Blob Data Reader, scoped to the storage account, for the prod VM.
Does NOT prove: that Azure accepts the images/sizes in the region, that Serial Console works, or
that the identity can actually read the blob (Wednesday's tests).
"""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

INFRA = Path(__file__).resolve().parents[1]
DEPLOYMENT = "Microsoft.Resources/deployments"
BLOB_DATA_READER = "2a2b9908-6ea1-4ae2-8e65-a410df84e7d1"
APPROVED_SIZES = ["Standard_D2als_v7"]


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    env_path = os.environ.get("ECDW_COMPILED_TEMPLATE")
    if env_path:
        path = Path(env_path)
        assert path.is_file(), f"ECDW_COMPILED_TEMPLATE is set but {path} does not exist"
        return json.loads(path.read_text())
    bicep = os.environ.get("BICEP") or shutil.which("bicep")
    if not bicep:
        pytest.skip("no compiled template and no Bicep CLI")
    out = tmp_path_factory.mktemp("bicep") / "main.json"
    subprocess.run([bicep, "build", str(INFRA / "main.bicep"), "--outfile", str(out)], check=True)
    return json.loads(out.read_text())


def walk(template):
    """Yield (resource, enclosing_template) at any depth, including inside module deployments."""
    for r in template.get("resources", []):
        yield r, template
        if r.get("type") == DEPLOYMENT:
            yield from walk(r.get("properties", {}).get("template", {}))


def of_type(template, rtype):
    return [r for r, _ in walk(template) if r.get("type") == rtype]


def test_no_public_ip_resources(template):
    assert of_type(template, "Microsoft.Network/publicIPAddresses") == []


def test_nics_have_no_public_ip(template):
    nics = of_type(template, "Microsoft.Network/networkInterfaces")
    assert nics, "no NICs found"
    for nic in nics:
        for cfg in nic["properties"]["ipConfigurations"]:
            assert "publicIPAddress" not in cfg["properties"]


def test_vm_size_limited_to_approved_skus(template):
    vm_templates = [t for r, t in walk(template) if r.get("type") == "Microsoft.Compute/virtualMachines"]
    assert vm_templates, "no VMs found"
    for t in vm_templates:
        assert t["parameters"]["vmSize"]["allowedValues"] == APPROVED_SIZES


def test_vms_have_boot_diagnostics_and_managed_identity(template):
    for vm in of_type(template, "Microsoft.Compute/virtualMachines"):
        assert vm["properties"]["diagnosticsProfile"]["bootDiagnostics"]["enabled"] is True
        assert vm["identity"]["type"] == "SystemAssigned"


def test_admin_password_is_secure(template):
    assert template["parameters"]["adminPassword"]["type"] == "securestring"


def test_test_vms_are_prod_and_nonprod_only(template):
    assert template["variables"]["testVmRoles"] == ["prod", "nonprod"]


def test_single_blob_reader_assignment_scoped_to_storage(template):
    found = [(r, t) for r, t in walk(template) if r.get("type") == "Microsoft.Authorization/roleAssignments"]
    assert len(found) == 1, "exactly one role assignment expected (R07 option b)"
    a, enclosing = found[0]
    role_ref = a["properties"]["roleDefinitionId"]
    # The role GUID may be inline or held in a variable of the module template; resolve either.
    resolved = role_ref
    for name, value in enclosing.get("variables", {}).items():
        resolved = resolved.replace(f"variables('{name}')", f"'{value}'")
    assert f"'{BLOB_DATA_READER}'" in resolved or BLOB_DATA_READER in resolved, role_ref
    assert a["properties"]["principalType"] == "ServicePrincipal"
    assert "Microsoft.Storage/storageAccounts" in a["scope"], "scope must be the storage account"


def test_role_assignment_principal_is_the_prod_vm(template):
    dep = [r for r in template["resources"] if r.get("name") == "hp-ecdw-prod-blob-reader"]
    assert len(dep) == 1
    principal = dep[0]["properties"]["parameters"]["principalId"]["value"]
    assert "indexOf(variables('testVmRoles'), 'prod')" in principal
