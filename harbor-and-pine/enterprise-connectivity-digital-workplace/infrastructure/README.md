# Bicep foundation — staged implementation

Status: candidate code; no deployment, live IPAM check, compiler result or connectivity claim. This is independent, synthetic personal-lab code, not workplace infrastructure.

## Offline validation

From this directory:

```bash
python3 validate-plan.py
az bicep build --file main.bicep --outfile main.compiled.json
```

Review diagnostics, inspect generated ARM resources and record the Bicep version and test outcome. The generated JSON is ignored locally; commit source and sanitized evidence only.

## Intended foundation

Four isolated, newly created VNets in South Central US with one subnet and one quarantine NSG each. Explicit deny inbound/outbound is a starting policy, not a complete inspection solution. Default outbound connectivity is disabled on new subnets. No peering, DNS zone, private endpoint, firewall, compute, public IP, or automatic deployment is included.

The 10.240.0.0/22 candidate block is illustrative. Before any preview or apply, review personally owned subscription context and IPAM, select a dedicated new lab resource group with the required owner tag, confirm names are unused and assign one IaC owner. Do not use this inline-subnet template against an existing VNet. Approve cost, target scope and teardown before deployment. No deployment commands are supplied at this stage.

Subsequent changes will add approved hub peerings, scoped rules, private Blob access, DNS and positive/negative tests. AVD and enterprise inspection remain modeled until separately approved.
