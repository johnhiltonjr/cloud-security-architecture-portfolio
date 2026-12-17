# Technology Strategy, Governance & Operations (TSGO)

> **Cross-cutting workstream.** TSGO doesn't build infrastructure. It makes the other workstreams' decisions, risks, costs and operating responsibilities explicit and defensible.

## 1. Business problem and outcome

Engineering work without decision records, ownership and cost accountability can't be defended to a review board or operated safely. **Outcome:** every significant decision has a record, every resource has an owner and a cost, and every lab has a tested teardown and an operating runbook.

## 2. Scope

| In | Out | Deferred |
|---|---|---|
| Decision records and the decision index; risk and limitation registers; cost estimates and actuals; acceptance gates; runbooks; program structure; operating model and decision rights | Workstream implementation | Multi-subscription target architecture (BL-TSGO-15; John proposes it first; separate ADR and approval); portfolio and investment roadmaps |

## 3. Requirements and controls

TSGO owns how controls are *evidenced*: the four-column model (configured / policy-applicable / policy-enforced / validated) and the rule that no column stands in for another. C-01 (owner tags) and C-07 (risk-based onboarding) are governance controls TSGO defines with CGPS.

## 4. Architecture

- **Accepted:** ADR-PGM-001, the [portfolio structure plan](../program-governance/portfolio-structure-plan.md).
- **Index:** all namespaces are in the [decision index](../program-governance/adr-index.md).

## 5. Implementation location and ownership

| Asset | Repository / path | Owner | Approver |
|---|---|---|---|
| Program records | `harbor-and-pine/program-governance/` | TSGO | John |
| Sprint gates, decision registers, runbooks | Each workstream's `docs/` | Workstream, TSGO format | John |

## 6. Status and evidence

| Item | Evidence |
|---|---|
| ECDW Sprint 0 gates G1–G8 | [G1 acceptance record](../enterprise-connectivity-digital-workplace/docs/sprint-0/g1-acceptance-record.md) |
| Cost governance | [G6 estimate](../enterprise-connectivity-digital-workplace/evidence/2026-12-17-g6-cost-estimate.md): $3.83 planned and $58.32 forgotten, against approved ceilings of $25 and $100. Defender for Servers P2 is the largest single cost (a subscription-level decision). |
| Historical pipeline trigger (BL-TSGO-11) | Checked Dec 17: no check runs, statuses or webhooks on the reviewed commits; `azure-pipelines.yml` preserved unchanged |

## 7. AFG reuse

The AFG principles in `organization/` are adapted under BL-TSGO-04, and the assessment method in `00-enterprise-assessment/` under BL-TSGO-05. See the [capability mapping](../../references/afg-hp-capability-mapping.md).

## 8. Risks, decisions and limitations

| Item | Note |
|---|---|
| Budgets alert and don't cap spending, and cost data lags | Teardown discipline, an `expiresOn` tag and a cost check after teardown |
| Over-claiming (least privilege, enforcement) | Claims require evidence of the actual rights used and of enforcement |

## 9. Operations

Runbook standard: fail-closed teardown with a dry run first (ECDW RB-01). Cost actuals are reviewed after each lab window.

## 10. Learning

Architecture governance and technical leadership competencies, and architecture defenses: [professional development](../../professional-development/README.md).

## 11. Roles

John: decision owner. ChatGPT: governance and strategy review. Claude: drafts records and keeps evidence consistent. Gemini: research inputs.
