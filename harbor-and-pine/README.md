# Harbor & Pine Insurance: program index

Harbor & Pine is a fictional insurer of about 1,200 employees. It runs a Microsoft-centric environment and owns an acquired AWS-based insurtech, QuoteFast. This folder is the entry point to the program's four workstreams, its governance records and its evidence.

Auburn Financial Group (AFG) is a separate, earlier case study. Its work stays at its original paths and is indexed in [references/auburn-financial-group](../references/auburn-financial-group/README.md). Nothing from AFG is relabelled as Harbor & Pine evidence.

## Workstreams

| Workstream | Code | Purpose | Implementation lives in | IaC | Status |
|---|---|---|---|---|---|
| [Cloud Governance & Platform Security](cloud-governance-platform-security/README.md) | CGPS | Preventive and detective controls, policy as code, secure pipelines, Azure + AWS governance | [Cloud-Guardrails-Lab](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab) (separate repository) | Terraform | Active |
| [Enterprise Connectivity & Digital Workplace](enterprise-connectivity-digital-workplace/README.md) | ECDW | Hub-and-spoke networking, private connectivity, hybrid DNS, workforce access patterns | This repository, `enterprise-connectivity-digital-workplace/` | Bicep | Sprint 1 complete (Dec 20–26, 2026): lab deployed, tested and removed ([evidence](enterprise-connectivity-digital-workplace/evidence/2026-12-24-sprint1-runtime-tests.md)) |
| [Data Security & Information Protection](data-security-information-protection/README.md) | DSIP | Data classification, protection and private data access across cloud and SaaS | Not started | — | Planned (January 2027) |
| [Technology Strategy, Governance & Operations](technology-strategy-governance-operations/README.md) | TSGO | Decisions, risk, cost, operating model and program governance | `program-governance/` and each workstream's records | — | Cross-cutting |

**Ownership rule:** Terraform (CGPS) and Bicep (ECDW) never manage the same Azure resource. Every resource has one IaC owner, one state owner and one deployment approver.

## Shared control vocabulary

Controls are identified `C-01`..`C-07` (see the [portfolio roadmap](../PORTFOLIO-ROADMAP.md)). Backlog items use `BL-<WS>-nn`, and decisions use `D-nn` or `ADR-<WS>-nnn`. The three ID families are never mixed.

| Control | Intent |
|---|---|
| C-01 | Owner tags |
| C-02 | Storage public network access disabled |
| C-03 | Approved regions |
| C-04 | Key Vault public network access disabled |
| C-05 | HTTPS-only storage |
| C-06 | Federated least-privilege pipelines |
| C-07 | Risk-based onboarding |

Each control's status is recorded in four separate columns: **configured**, **policy-applicable**, **policy-enforced** and **validated**. One column never stands in for another.

## Program governance

| Record | Location |
|---|---|
| Architecture decision index | [program-governance/adr-index.md](program-governance/adr-index.md) |
| Portfolio structure plan (accepted Dec 17, 2026) | [program-governance/portfolio-structure-plan.md](program-governance/portfolio-structure-plan.md) |
| ECDW Sprint 0 acceptance and decisions | [G1 acceptance record](enterprise-connectivity-digital-workplace/docs/sprint-0/g1-acceptance-record.md) · [G8 decision register](enterprise-connectivity-digital-workplace/docs/sprint-0/decision-register.md) |
| AFG → Harbor & Pine capability reuse | [references/afg-hp-capability-mapping.md](../references/afg-hp-capability-mapping.md) |
| Learning objectives and competency targets | [professional-development](../professional-development/README.md) |

## Integration

```text
CGPS (Terraform) ── control intent C-01..C-07, policy, CI patterns ──► assesses ECDW and DSIP resources
ECDW (Bicep)     ── hub-and-spoke, private endpoints, private DNS ───► consumed by DSIP
DSIP             ── data requirements and classification ──────────► controls for CGPS, placement for ECDW
TSGO             ── ADRs, risk, cost, runbooks, operating model ───── across all three
AFG (frozen)     ── reference patterns only
```

## Roles

| Role | Responsibility |
|---|---|
| John Hilton Jr. | Architect and engineer. Final authority on priorities, risk, deployment approvals and spend. Builds the independent assignments. |
| Claude | Engineering execution partner and technical mentor: demonstrations, tooling, reviews |
| ChatGPT | Program governance and career strategy |
| Gemini | Market and technology research |
