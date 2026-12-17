# ECDW Sprint 0: G8 architecture decision register

| | |
|---|---|
| Version | 1.0 |
| Date | 2026-12-17 |
| Status | **Approved with conditions on December 17, 2026.** Nothing here authorizes a deployment, a role assignment or a subscription change. |
| Workstream | ECDW (Pillar I); governance (Pillar III) |
| Scope guard | Sprint 1 stays in `sub-sandbox` and `rg-hp-ecdw-scus-01`. Multi-subscription work (BL-TSGO-15) needs a separate ADR and approval. |

How to use this: for each row, write your own decision and reason in the **John's decision** column *before* reading the recommendation. The register records both.

## Decisions

| ID | Decision | Options considered | Recommendation | Reason | Evidence / reference | John's decision |
|---|---|---|---|---|---|---|
| D-01 | ECDW ↔ CGPS IaC boundary | (a) ECDW owns the network topology in Bicep; CGPS Build 1 narrows to guardrails that *assess* it. (b) Both build hub-and-spoke. | **(a)**, recorded as ADR-ECDW-001 (Claude drafts it Sunday) | One IaC owner per resource ("Terraform and Bicep must not manage the same Azure resources"); no competing programs | PR #66 principle; consolidation D-C1 | Approved option (a): separate IaC ownership. |
| D-02 | Lab cost ceiling and teardown rule | — | **Settled by John:** $25 planned, $100 forgotten teardown; teardown the same day as evidence capture | G6 estimate $3.83 / $58.32 (exit 0) | `evidence/2026-12-17-g6-cost-estimate.md` | **Approved (Dec 17)** |
| D-03 | DNS Private Resolver plus a simulated on-premises VNet | Build now / defer | **Defer.** Model hybrid forwarding in an ADR and a diagram. | Objective 4 is met by private DNS zones; the resolver adds hourly endpoint cost and two subnets, outside the G6 estimate | Sprint 1 backlog §3 | Approved: defer DNS Private Resolver. |
| D-04 | Low-cost NVA | Build now / defer | **Defer.** Model Palo Alto VM-Series inspection with a UDR design and an effective-routes capture. | A generic NVA isn't Palo Alto evidence; objective 7 needs no deployment | Sprint 1 backlog §3 | Approved: defer NVA deployment; model Palo Alto architecture. |
| D-05 | Test VM management access (**reconciled with R13**) | A. Run Command (needs VM egress); B. Azure Bastion Basic in the hub; C. Azure Serial Console; D. Network Watcher (control plane, not a login) | **C: Serial Console is the baseline.** B only with separate cost and scope approval. **A is rejected.** | Run Command needs outbound TCP 443 to return results, and the VMs deliberately have none (no public IP, `defaultOutboundAccess: false`, NSG deny). Serial Console changes no network path. | `network-acceptance-and-test-approach.md` §2 (R13); L-7 | Approved with conditions: Serial Console subject to prerequisite validation. Bastion Basic requires separate approval. |
| D-06 | Private endpoint placement and DNS zone links | Prod spoke / hub | **Prod spoke**, in a dedicated `snet-pe` (/27, plan v2); zone linked to prod and hub only | Keeps the data path inside the prod boundary and makes the nonprod negative test (NTC-03/04) clean | Sprint 1 backlog §3 | Approved: production private endpoint subnet; DNS links to production and hub. |
| R13 | Management path (same decision as D-05) | See D-05 | See D-05 | Recorded once, under D-05 | — | Covered by D-05. |
| R07 | Deployment rights | (i) Create the separated assignments (RG Contributor + storage-account-scoped *RBAC Administrator* with a role condition) and deploy under them. (ii) Deploy under existing rights and record that. | **(ii) for Sprint 1.** Record the caller's actual assignments from the inventory and claim **no least privilege**. Take the separated deployment identity into CGPS Module 3 (BL-CGPS-05). | Separated assignments on your own account don't reduce what you can exercise if you also hold Owner. Real separation needs a separate deployment identity, which is CGPS scope. Option (i) is itself a role-assignment change. | `resource-group-design.md` (R07); L-8 | Approved option (ii) for Sprint 1 only. Record actual rights; no least-privilege claim. |
| RG | Approve the `rg-hp-ecdw-scus-01` design | — | **Approve as proposed**; John creates the group at deployment time (RB-02) | Isolation from existing sandbox resources; G7 confirmed the name is free | `resource-group-design.md` | Approved design; creation requires deployment authorization. |
| Budget | RG-scoped budget with alerts at 50/80/100% of $25 | Create / skip | **Create at deployment time**, as a notification only | Budgets alert and don't stop spending; the cost data lags | `resource-group-design.md` (R08) | Approved $25 notification budget design with 50/80/100% alerts. Creation requires deployment authorization. |

## D-05 in detail: what changes from the original recommendation

The original Sprint 1 backlog said "Run Command if the S0-06 spike passes; otherwise time-boxed Bastion Developer". R13 replaced that:

| Original | Now | Why |
|---|---|---|
| Run Command first | **Rejected** | Microsoft documents that action Run Command needs VM outbound connectivity to return results. Adding egress would break NTC-06 and the isolation design. |
| S0-06 reachability spike | **Not needed** | The spike existed to test Run Command |
| Bastion Developer fallback | **Replaced by Bastion Basic as the approval-gated alternative** | R13 evaluated Bastion Basic (hub `AzureBastionSubnet`, TCP 22 inbound only from that subnet). Bastion Developer was not evaluated and would need its own region and network review. |
| — | **Serial Console baseline** | Out of band through the host; no NSG, route or egress change |

Baseline requirements, all from R13:
- **Boot diagnostics:** enabled with managed storage.
- **Login:** SSH key authentication, plus a console password passed as a `@secure()` parameter at deploy time. The password is held only in John's password manager, never committed or logged.
- **Serial Console setting:** not disabled at subscription level. Record its status; don't change it.
- **Operator role:** *Virtual Machine Contributor* on the RG.
- **Evidence:** interactive and reviewed. Sanitized console transcripts (L-7).

## Still needed before any deployment (outside G8)

- John's written approval for the deployment window. Sunday is offline only; Monday's deployment is a separate approval after `what-if`.
- G1 signed, and G3 green on GitHub.
