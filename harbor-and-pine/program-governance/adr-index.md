# Architecture decision index

This is an index only. No decision file is renamed or moved. AFG decisions keep their original IDs and paths and are listed here under aliases so they can be cited without being confused with Harbor & Pine decisions.

## Namespaces

| Namespace | Scope | Where the records live |
|---|---|---|
| `ADR-PGM-nnn` | Program-wide (structure, standards, cross-workstream boundaries) | `harbor-and-pine/program-governance/` |
| `ADR-CGPS-nnn` | Cloud Governance & Platform Security | Cloud-Guardrails-Lab repository |
| `ADR-ECDW-nnn` | Enterprise Connectivity & Digital Workplace | `harbor-and-pine/enterprise-connectivity-digital-workplace/` |
| `ADR-DSIP-nnn` | Data Security & Information Protection | `harbor-and-pine/data-security-information-protection/` (when created) |
| `ADR-TSGO-nnn` | Technology Strategy, Governance & Operations | `harbor-and-pine/technology-strategy-governance-operations/` (when created) |
| `AFG-ADR-nnn` (alias) | Auburn Financial Group, historical | Original AFG paths (below) |

Lighter-weight sprint decisions (`D-nn`) are recorded in sprint decision registers. A `D-nn` becomes an ADR when it is significant, hard to reverse, or crosses a workstream boundary.

## Harbor & Pine decisions

| ID | Title | Status | Record |
|---|---|---|---|
| ADR-ECDW-001 | ECDW ↔ CGPS IaC boundary: ECDW owns the network topology in Bicep; CGPS assesses it | **Planned.** Decision D-01 is proposed in the G8 register. | [decision-register.md](../enterprise-connectivity-digital-workplace/docs/sprint-0/decision-register.md) |
| ADR-ECDW-002 | Private endpoint placement and private DNS zone links | **Planned** (Sprint 1, written by John) | D-06 in the G8 register |
| ADR-CGPS-001 | Terraform plan artifact handoff and protection (PR #5) | **Proposed** (not yet in the Cloud-Guardrails-Lab repository) | Recorded in program working notes; published with PR #5 readiness |
| ADR-PGM-001 | Additive portfolio restructuring; AFG paths preserved | **Accepted** (Dec 17, 2026) | [portfolio-structure-plan.md](portfolio-structure-plan.md) |

Statuses are kept honest: *planned* means no record exists yet, and *proposed* means a draft awaits a decision.

## AFG decisions (historical aliases)

| Alias | Original ID | Title | Path |
|---|---|---|---|
| AFG-ADR-001 | ADR-001 | Transformation strategy | [00-enterprise-assessment/decisions/ADR-001-transformation-strategy.md](../../00-enterprise-assessment/decisions/ADR-001-transformation-strategy.md) |
| AFG-ADR-002 | ADR-002 | Azure landing zone governance boundary model | [01-azure-landing-zone/decisions/ADR-002-azure-landing-zone-governance-boundary-model.md](../../01-azure-landing-zone/decisions/ADR-002-azure-landing-zone-governance-boundary-model.md) |
| AFG-ADR-003 | ADR-003 | Brownfield subscription transition strategy | [01-azure-landing-zone/decisions/ADR-003-brownfield-subscription-transition-strategy.md](../../01-azure-landing-zone/decisions/ADR-003-brownfield-subscription-transition-strategy.md) |

AFG decisions are evidence of AFG reasoning only. A Harbor & Pine record that reuses one cites the alias and records what was adapted (see [afg-hp-capability-mapping.md](../../references/afg-hp-capability-mapping.md)).
