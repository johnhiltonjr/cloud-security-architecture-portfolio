# Harbor & Pine — Enterprise Connectivity & Digital Workplace

**Sprint 01:** December 20–26, 2026 | **Sprint 0 readiness:** December 17–19  
**Status:** Sprint 1 complete. The reduced lab was deployed on December 23, passed 7 of 7 runtime tests on December 24 and was then removed. See the [runtime test evidence](evidence/2026-12-24-sprint1-runtime-tests.md) for what the tests do and don't show. Hybrid DNS, firewall inspection and workforce access are design-only.

## Business context and objective

Harbor & Pine is a fictional insurer with a distributed workforce and a SaaS-first technology strategy. Its workforce modernization must account for managed corporate laptops, personally owned devices, and virtual desktops, while providing controlled access to a representative private application. This extension to the fictional scenario is a design assumption, not observed enterprise data.

Deliver a small, reproducible Azure connectivity lab in South Central US that demonstrates controlled connectivity, environment separation, private service access, DNS resolution and evidence-backed architectural decisions. Workforce access, regional resilience and enterprise inspection are modeled design outcomes, not completed implementations.

This is a Pillar I project with Pillar II private data access considerations and Pillar III risk, cost, operating ownership and change-governance evidence.

## Minimum viable lab

| Component | Intended scope |
|---|---|
| Connectivity hub | One VNet; approved peering and routing intent; DNS services only when justified by the selected test |
| Production spoke | One fictional workload VNet and application/test subnet; representative private storage access |
| Nonproduction spoke | One separate VNet and test subnet; no direct production access by default |
| Digital workplace spoke | One VNet with an AVD candidate subnet; no session hosts or host-pool deployment required |
| Private Link | One storage Blob private endpoint; public network access disabled and secure transfer enabled |
| DNS | Private DNS zone and approved links; verify private resolution from permitted test contexts; model hybrid conditional forwarding, deploy resolver only if justified and budgeted |
| Inspection | Document Palo Alto VM-Series routing/inspection design; optional low-cost test NVA only after approving cost and symmetric routes |
| Validation | Temporary test clients or approved existing lab clients; explicit allows/denies; remove lab resources after evidence capture |

All names and CIDRs must be newly selected, fictional, and checked against the personal sandbox's real allocations before deployment. No workplace diagrams, real tenant or subscription identifiers, or operational data are permitted in this repository.

## Design boundaries

- Azure-only reduced lab; AWS integration, acquired QuoteFast account, multiregion failover, ExpressRoute, production AVD, licensed Palo Alto and F5 deployment are out of scope.
- Managed laptops use authorized SaaS and approved private application access. BYOD follows restricted app/browser or virtual desktop access based on device trust and data sensitivity. AVD is an execution environment rather than an endpoint type.
- Production and nonproduction are isolated through network and governance boundaries; hub peering alone is not a security control. No broad direct spoke-to-spoke connectivity.
- Bicep owns newly created ECDW test resources only; Terraform-managed Cloud Guardrails infrastructure remains separate.
- No automatic apply on merge. Only John may approve a deployment to the identified personal sandbox after scope, cost, what-if, policy and rollback review.
- Private DNS resolver requirements, service licensing, transient test compute, cost limits and cleanup ownership require explicit decisions before deployment.

## Sprint backlog and acceptance

| ID | Work item | Acceptance criteria | Status |
|---|---|---|---|
| ECDW-01 | Scenario and access model | Fictional business requirements and trust boundaries documented; corporate, BYOD and AVD access paths distinguished | Partial: requirements and boundaries documented; access paths not yet designed in detail |
| ECDW-02 | Addressing and isolation | Four VNets and approved subnets proposed; no overlapping prefixes; ownership and traffic matrix recorded | Done ([traffic matrix](docs/sprint-1/traffic-matrix.md)) |
| ECDW-03 | Bicep foundation | New personal-lab modules compile/lint; resource scope and tag requirements reviewed; no existing resource ownership conflict | Done |
| ECDW-04 | DNS and private access | Blob private endpoint, appropriate zone links, storage public access disabled; approved path resolves to intended private IP | Done ([T1](evidence/2026-12-24-sprint1-runtime-tests.md)) |
| ECDW-05 | Positive and negative tests | Authorized client reaches approved service; unauthorized client and nonprod-to-prod path fail as designed; test conditions and actual results recorded | Done with limits: 7 of 7 tests run passed; Network Watcher checks not run ([evidence](evidence/2026-12-24-sprint1-runtime-tests.md)) |
| ECDW-06 | Inspection and routing | Firewall inspection intent, allowed paths, routing and return-path assumptions documented; simulation clearly distinguished from vendor deployment | Not delivered; deferred ([D-04](docs/sprint-0/decision-register.md)) |
| ECDW-07 | Change and cost control | What-if reviewed before deployment; lab budget, artifacts, cleanup and rollback steps approved; no public exposure or unapproved resources | Done with deviations: overnight run and manual teardown ([evidence](evidence/2026-12-24-sprint1-runtime-tests.md)) |
| ECDW-08 | Evidence and architecture defense | ADRs, diagram, test matrix, observed results, residual risks, cost/cleanup record and limitations committed as sanitized evidence | Partial: results, cost and limits published; ADRs and diagram outstanding |

## Integration with Cloud Guardrails

Use the [Cloud Governance & Platform Security control catalog](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab) and [portfolio integration model](../../PORTFOLIO-ROADMAP.md). Trace C-01 ownership, C-02 storage public network access, C-03 allowed regions, C-05 secure transfer, C-06 least-privilege deployment identity and any applicable C-04/C-07 requirements. Map applicability explicitly; do not claim policy assignment or control effectiveness without observed evidence. Cloud Guardrails Module 1 closure is a separate workstream.

## Sprint 0 go/no-go checklist

This original checklist was replaced by gates G1–G8 and is kept for history. See the [acceptance record](docs/sprint-0/g1-acceptance-record.md).

- [ ] Confirm personal sandbox subscription, resource ownership and billing limits locally.
- [ ] Verify Azure CLI and Bicep compiler availability.
- [ ] Create a separately sanitized personal-lab IaC starter and compile it.
- [ ] Select non-overlapping addresses, resource scopes and applicable policy boundaries.
- [ ] Review cost exposure and whether resolver/NVA/compute can be omitted or time-boxed.
- [ ] Record test matrix, approval point and teardown approach.
- [ ] Review planned deployment preview before any apply.

A passing offline check is not a compiler result, Azure what-if, or deployment. If compile, scope, cost or safety gates fail, continue with design/evidence preparation rather than applying changes.

## Evidence conventions

Record planned, modeled, observed and validated artifacts separately. Use a dated test record with expected result, actual result, scope, sanitized evidence reference and residual limitation. Never publish secrets, deployment-state files, binary plans, private resource identifiers, confidential workplace content, or test evidence that has not been reviewed for disclosure.

John owns architecture decisions and deployment approval. Claude supports personal-lab Bicep development and troubleshooting; ChatGPT supports portfolio governance, documentation and evidence review.
