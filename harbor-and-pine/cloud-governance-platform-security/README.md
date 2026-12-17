# Cloud Governance & Platform Security (CGPS)

> **Implementation lives in [Cloud-Guardrails-Lab](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab)**, a separate repository. This README is the program-level pointer. There is no CGPS Terraform in this repository, and there won't be (A4).

## 1. Business problem and outcome

Harbor & Pine runs Azure workloads and has acquired an AWS-based insurtech (QuoteFast). Neither estate has consistent preventive guardrails or a controlled delivery path. **Outcome:** control intent C-01..C-07 expressed as code, applied at the right scope, with evidence that each control is configured, applicable, enforced and validated, plus secretless, least-privilege pipelines to deliver it.

## 2. Scope

| In | Out | Deferred |
|---|---|---|
| Azure Policy as code (Terraform), management-group and subscription assignments; Checkov and OPA/Rego checks; just-in-time access (Module 2); secretless pipelines (Module 3) | Network topology (owned by ECDW in Bicep); production enterprise tenants | AWS governance for QuoteFast (Module 4); multi-subscription target architecture (BL-TSGO-15, separate ADR) |

## 3. Requirements and controls

| Control | CGPS role |
|---|---|
| C-01 Owner tags | Policy + tag standard |
| C-02 Storage public network access disabled | Policy; ECDW configures and tests it |
| C-03 Approved regions | Policy |
| C-04 Key Vault public network access disabled | Policy (when Key Vault is used) |
| C-05 HTTPS-only storage | Policy |
| C-06 Federated least-privilege pipelines | Module 3; separate deployment identity (BL-CGPS-05) |
| C-07 Risk-based onboarding | Review process, scaled to data sensitivity |

## 4. Architecture

- **Decisions:** ADR-CGPS-001 (Terraform plan artifact handoff and protection for PR #5) is proposed. See the [decision index](../program-governance/adr-index.md).
- **Boundary:** CGPS assesses ECDW resources; it doesn't build them (D-01, planned ADR-ECDW-001).

## 5. Implementation location and ownership

| Asset | Repository / path | IaC | State owner | Deployment approver |
|---|---|---|---|---|
| Guardrail modules 1–4 | Cloud-Guardrails-Lab `modules/` | Terraform | CGPS (remote state in the lab) | John |
| ECDW-scoped policy assignments (optional, Sprint 2) | Cloud-Guardrails-Lab | Terraform | CGPS | John |

## 6. Status and evidence

Dated status and evidence are kept in the lab's [project status](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab/blob/main/docs/project-status.md). Program backlog: BL-CGPS-01 (PR #5 readiness, Dec 27–Jan 7 window), BL-CGPS-02 (Module 2 integration branch), BL-CGPS-03 (status reconciliation), BL-CGPS-04 (AFG GR → C mapping), BL-CGPS-05 (Module 3). In `sub-sandbox`, ECDW records C-02, C-03 and C-05 as *configured in Bicep* and *policy-applicable per the analyzer*. They are not claimed as *policy-enforced* until Policy Insights shows it.

## 7. AFG reuse

GR-01..06 and the AFG bootstrap and landing-zone patterns are reference material: [capability mapping](../../references/afg-hp-capability-mapping.md). AFG Terraform state is frozen and never imported.

## 8. Risks, decisions and limitations

| Item | Note |
|---|---|
| PR #5 plan artifact and logs could expose plan contents | ADR-CGPS-001 gates the merge |
| Policy applicability ≠ enforcement | Four-column evidence model; Deny counts as demonstrated only with a denied request |
| Terraform/Bicep overlap | Prevented by the one-owner rule |

## 9. Operations

Runbooks and pipeline operations live in the lab repository. Cost actuals are reviewed per module window.

## 10. Learning

Terraform, policy as code and secure CI/CD competencies: [competency matrix](../../professional-development/competency-matrix.md).

## 11. Roles

John: owner, approver, builder of the assigned modules. Claude: engineering partner, demonstrations and review. ChatGPT: governance review.
