# Bicep foundation — staged implementation

Status: deployed and tested once in a personal sandbox, then removed (December 23–24, 2026). See the [runtime test evidence](../evidence/2026-12-24-sprint1-runtime-tests.md). Nothing from this template is running. This is independent, synthetic personal-lab code, not workplace infrastructure.

## Offline validation

From this directory:

```bash
python3 validate-plan.py
az bicep build --file main.bicep --outfile main.compiled.json
```

Review diagnostics, inspect generated ARM resources and record the Bicep version and test outcome. The generated JSON is ignored locally; commit source and sanitized evidence only.

## Intended foundation

Four newly created VNets in South Central US, each with one quarantine NSG. Explicit deny inbound/outbound is a starting policy, not a complete inspection solution. Default outbound connectivity is disabled on new subnets. Sprint 1 added hub-to-spoke peering, scoped production rules, a Blob private endpoint with private DNS, and two test VMs. No firewall, DNS resolver, public IP or automatic deployment is included.

The 10.240.0.0/22 candidate block is illustrative. Before any preview or apply, review personally owned subscription context and IPAM, select a dedicated new lab resource group with the required owner tag, confirm names are unused and assign one IaC owner. Do not use this inline-subnet template against an existing VNet. Approve cost, target scope and teardown before deployment. No deployment commands are supplied at this stage.

AVD and enterprise inspection remain modeled until separately approved.
