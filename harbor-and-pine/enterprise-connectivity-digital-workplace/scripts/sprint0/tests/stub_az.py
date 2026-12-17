#!/usr/bin/env python3
"""Stand-in for the Azure CLI used by the inventory tests. Never contacts Azure.

Behaviour is driven by environment variables:
  STUB_LOG       file that receives one JSON line per invocation (argv)
  STUB_SUB       subscription id the fake account reports
  STUB_TENANT    tenant id the fake account reports
  STUB_NAME      subscription display name
  STUB_SCENARIO  comma-separated: no_access, graph_truncated, graph_fail, budget_fail,
                 bad_json, total_mismatch, no_user
"""
import json
import os
import sys

args = sys.argv[1:]
with open(os.environ["STUB_LOG"], "a") as fh:
    fh.write(json.dumps(args) + "\n")
scenario = set(filter(None, os.environ.get("STUB_SCENARIO", "").split(",")))


def out(obj, code=0):
    print(json.dumps(obj))
    sys.exit(code)


def fail(msg, code=1):
    print(msg, file=sys.stderr)
    sys.exit(code)


def has(*words):
    return all(w in args for w in words)


if has("account", "set"):
    out({})
if has("account", "show"):
    if "no_access" in scenario:
        fail("ERROR: Subscription not found.")
    sub = args[args.index("--subscription") + 1] if "--subscription" in args else os.environ["STUB_SUB"]
    foreign = set(filter(None, os.environ.get("STUB_FOREIGN_SUBS", "").split(",")))
    unreadable = set(filter(None, os.environ.get("STUB_UNREADABLE_SUBS", "").split(",")))
    if sub in unreadable:
        fail("ERROR: Subscription not found.")
    tenant = "ffffffff-0000-0000-0000-000000000000" if sub in foreign else os.environ["STUB_TENANT"]
    name = os.environ["STUB_NAME"] if sub == os.environ["STUB_SUB"] else "personal-sub-2"
    out({"id": sub, "tenantId": tenant, "name": name, "state": "Enabled", "user": {"name": "someone@example.com"}})
if args[:1] == ["version"]:
    out({"azure-cli": "2.99.0"})

if has("rest") and has("--method", "get"):
    url = args[args.index("--url") + 1]
    if "policydef_fail" in scenario:
        fail("ERROR: (AuthorizationFailed) simulated")
    if "/policyDefinitions/" in url:
        pid = url.split("https://management.azure.com", 1)[1].split("?", 1)[0]
        out({"id": pid, "properties": {"displayName": "Allowed locations", "parameters": {},
                                       "policyRule": {"if": {"not": {"field": "location", "in": ["southcentralus"]}},
                                                      "then": {"effect": "deny"}}}})
    fail(f"stub az: unhandled GET {url}", 99)

if has("rest"):
    body = json.load(open(args[args.index("--body") + 1][1:]))
    if os.environ.get("STUB_BODY_LOG"):
        with open(os.environ["STUB_BODY_LOG"], "a") as fh:
            fh.write(json.dumps(body) + "\n")
    q, token = body["query"], body["options"].get("$skipToken")
    # ---- teardown safeguard queries (R09/R14) ----
    td = {"tags['project']": "foreign", "mv-expand p = properties.virtualNetworkPeerings": "dep_peering",
          "virtualnetworklinks' and not(": "dep_dnslink", "| where not(tolower(tostring(properties.virtualNetwork.id))": "dep_zonelink",
          "privateendpoints' and not(": "dep_pe", "networkinterfaces' and not(": "dep_nic", "flowlogs": "dep_flowlog"}
    for marker, flag in td.items():
        if marker in q:
            if "td_graph_fail" in scenario:
                fail("ERROR: (Throttled) simulated")
            rows = [{"id": "/subscriptions/x/resourceGroups/other/providers/y/z"}] if flag in scenario else []
            out({"totalRecords": len(rows), "count": len(rows), "resultTruncated": "false", "data": rows})
    if "graph_fail" in scenario and "networkwatchers" in q:
        fail("ERROR: (BadRequest) simulated Resource Graph failure")
    sub = body.get("subscriptions", [os.environ["STUB_SUB"]])[0]
    if "graph_truncated" in scenario and "| project id, name, type, resourceGroup" in q:
        out({"totalRecords": 5, "count": 1, "resultTruncated": "true",
             "data": [{"id": f"/subscriptions/{sub}/resourceGroups/rg1/providers/x/y/r0", "name": "r0",
                       "type": "x/y", "resourceGroup": "rg1"}]})
    if "virtualnetworks" in q:
        out({"totalRecords": 1, "count": 1, "resultTruncated": "false", "data": [
            {"id": f"/subscriptions/{sub}/resourceGroups/rg-old/providers/Microsoft.Network/virtualNetworks/vnet-a",
             "name": "vnet-a", "resourceGroup": "rg-old", "addressSpace": ["10.0.0.0/16"], "subnets": [], "peerings": []}]})
    if "microsoft.resources/subscriptions" in q:
        out({"totalRecords": 1, "count": 1, "resultTruncated": "false", "data": [
            {"id": f"/subscriptions/{sub}", "name": os.environ["STUB_NAME"],
             "mgChain": [{"name": "mg-lab", "displayName": "Lab"}, {"name": os.environ["STUB_TENANT"], "displayName": "Tenant Root Group"}]}]})
    # Generic three-page result to exercise $skipToken pagination.
    page = {None: 0, "t1": 1, "t2": 2}[token]
    total = 2 if "total_mismatch" in scenario else 3
    resp = {"totalRecords": total, "count": 1, "resultTruncated": "true" if page < 2 else "false",
            "data": [{"id": f"/subscriptions/{sub}/resourceGroups/rg1/providers/x/y/r{page}", "name": f"r{page}",
                      "type": "x/y", "resourceGroup": "rg1"}]}
    if page < 2:
        resp["$skipToken"] = f"t{page + 1}"
    out(resp)

if has("group", "list"):
    out([{"name": "rg-hp-jit-lab-scus-01", "location": "southcentralus", "tags": {"owner": "john"}}])
if has("lock", "list"):
    if "lock" in scenario:
        out([{"id": f"/subscriptions/{os.environ['STUB_SUB']}/resourceGroups/rg-hp-ecdw-scus-01/providers/Microsoft.Authorization/locks/keep", "level": "CanNotDelete"}])
    if "sub_lock" in scenario:
        out([{"id": f"/subscriptions/{os.environ['STUB_SUB']}/providers/Microsoft.Authorization/locks/protect", "level": "CanNotDelete"}])
    if "other_lock" in scenario:
        out([{"id": f"/subscriptions/{os.environ['STUB_SUB']}/resourceGroups/rg-hp-jit-lab-scus-01/providers/Microsoft.Authorization/locks/jit", "level": "CanNotDelete"}])
    out([])
if has("group", "show"):
    if "rg_missing" in scenario:
        fail("ERROR: (ResourceGroupNotFound)", 3)
    tags = {"project": "harbor-and-pine-ecdw", "managedBy": "bicep", "lifecycle": "temporary-lab"}
    name = args[args.index("--name") + 1]
    if "rg_tags_wrong" in scenario:
        tags["managedBy"] = "terraform"
    if "rg_malformed_json" in scenario:
        print('{"name": "' + name + '", "tags": {"project": ')
        sys.exit(0)
    if "rg_empty" in scenario:
        sys.exit(0)
    if "rg_not_object" in scenario:
        out([{"name": name, "tags": tags}])
    if "rg_name_mismatch" in scenario:
        out({"name": "rg-hp-ecdw-scus-99", "tags": tags})
    if "rg_tags_null" in scenario:
        out({"name": name, "tags": None})
    if "rg_tags_not_object" in scenario:
        out({"name": name, "tags": "project=harbor-and-pine-ecdw"})
    out({"name": name, "tags": tags})
if has("group", "delete"):
    sys.exit(1 if "delete_fail" in scenario else 0)
if has("group", "exists"):
    print("true" if "delete_fail" in scenario else "false")
    sys.exit(0)
if has("policy", "assignment", "list"):
    out([{"displayName": "Allowed locations", "scope": "/providers/Microsoft.Management/managementGroups/mg-lab",
          "enforcementMode": "Default", "notScopes": [],
          "policyDefinitionId": "/providers/Microsoft.Authorization/policyDefinitions/e56962a6-4747-49cd-b67b-bf8b01975c4c"}])
if has("policy", "exemption", "list"):
    out([])
if has("security", "pricing", "list"):
    if "bad_json" in scenario:
        print("not json")
        sys.exit(0)
    out({"value": [{"name": "VirtualMachines", "pricingTier": "Standard", "subPlan": "P2"}]})
if has("ad", "signed-in-user", "show"):
    if "no_user" in scenario:
        fail("ERROR: not a user")
    print("99999999-8888-7777-6666-555555555555")
    sys.exit(0)
if has("role", "assignment", "list"):
    out([{"roleDefinitionName": "Owner", "scope": f"/subscriptions/{os.environ['STUB_SUB']}"}])
if has("consumption", "budget", "list"):
    if "budget_fail" in scenario:
        fail("ERROR: (UnsupportedOfferType) simulated")
    out([])
fail(f"stub az: unhandled command {args}", 99)
