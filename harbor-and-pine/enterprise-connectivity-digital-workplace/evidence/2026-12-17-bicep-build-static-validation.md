# Evidence: Bicep compile, lint and offline plan tests — 2026-12-17

| Field | Value |
|---|---|
| Evidence type | **Observed** (static). Not a what-if, deployment or connectivity result. |
| Source commit | `86bb73e` (`feature/hp-ecdw-bicep-foundation`), plus Sprint 0 test refactor |
| Executed by | Claude, in an isolated Linux workspace (not Beehive) |
| Executed at | 2026-12-17, America/Chicago |
| Tooling | Bicep CLI 0.50.24 (`5c5b830cbb`), `bicep-linux-x64` SHA-256 `34ed5bae619f0f3ed2a131ea8b297a4a7236ca848ff31118a36732b52885a01f`; Python 3; pytest 9.1.1 |

## Commands and verbatim output

```text
$ bicep --version
Bicep CLI version 0.50.24 (5c5b830cbb)

$ bicep build main.bicep --outfile /tmp/ecdw/main.compiled.json
exit code: 0

$ bicep lint main.bicep
exit code: 0  (no output = no diagnostics)

$ python3 validate-plan.py
PASS: hub      10.240.0.0/24 contains 10.240.0.0/26
PASS: prod     10.240.1.0/24 contains 10.240.1.0/26
PASS: nonprod  10.240.2.0/24 contains 10.240.2.0/26
PASS: avd      10.240.3.0/24 contains 10.240.3.0/26
PASS: four distinct candidate VNets and contained subnets.
NOT VALIDATED: live IPAM, compiler, Azure scope, policy or connectivity.
exit code: 0

$ python3 -m pytest -q tests
10 passed, 1 skipped in 0.03s
```

The skipped test is the live-prefix overlap test. It runs when `ECDW_EXISTING_PREFIXES` points to the **private** sanitizer output; real ranges are never committed.

## Generated ARM template (inspected, not committed; `*.compiled.json` is git-ignored)

| Property | Observed |
|---|---|
| Generator | bicep 0.50.24.23643, templateHash `12010118559120515811` |
| Parameters | `owner`, `location` |
| Top-level resource | `Microsoft.Resources/deployments` (2025-04-01), copy loop `networks`, count = `length(variables('plan').networks)` = 4 |
| Module resources | `Microsoft.Network/networkSecurityGroups` (2024-05-01), `Microsoft.Network/virtualNetworks` (2024-05-01) |
| Security properties | `defaultOutboundAccess: false`; NSG rules `deny-all-inbound` (4090) and `deny-all-outbound` (4091) present |
| SHA-256 | compiled template `e5f01d184d49c0abe446563d9e2e2359b80cd5d476eefb146b66b4421e57cb3d`; `main.bicep` `49cb4d78…c4`; `modules/virtual-network.bicep` `f867e8d0…c1`; `network-plan.json` `cfd9b6fb…d9` |

## Beehive reproduction (to be recorded by John)

Run the same commands on Beehive and paste the output below. The compiled template hash should match, given identical source and Bicep version; if it doesn't, record both and investigate.

```text
Beehive, John, 2026-12-17, commit 9c2269d
Bicep CLI version 0.50.24 (5c5b830cbb)
build exit 0; lint exit 0 (no diagnostics)
compiled template sha256 e5f01d184d49c0abe446563d9e2e2359b80cd5d476eefb146b66b4421e57cb3d (matches Claude's workspace)
PASS: hub      10.240.0.0/24 contains 10.240.0.0/26
PASS: prod     10.240.1.0/24 contains 10.240.1.0/26
PASS: nonprod  10.240.2.0/24 contains 10.240.2.0/26
PASS: avd      10.240.3.0/24 contains 10.240.3.0/26
PASS: four distinct candidate VNets and contained subnets.
NOT VALIDATED: live IPAM, compiler, Azure scope, policy or connectivity.
validate-plan exit 0
```

## Limitations

A clean compile doesn't prove the template will deploy (quota, policy, name conflicts) or that it is secure in operation. Those are covered by what-if (S1-05) and the network tests (S1-06).
