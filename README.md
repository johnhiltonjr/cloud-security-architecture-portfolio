# Enterprise Security Architecture Portfolio

**John Hilton Jr.** · Cloud Security Engineer · [LinkedIn](https://www.linkedin.com/in/johnhilton1/)

**Enterprise cloud security architecture, data protection, and technical leadership — designed around business risk, engineered through code, and supported by evidence.**

My portfolio demonstrates how I translate business requirements and security risks into defensible architecture decisions, secure cloud platform capabilities, measurable controls, and sustainable operating practices. Microsoft Azure is my primary implementation platform, complemented by focused AWS security scenarios.

> **Start here:** [Harbor & Pine program index](harbor-and-pine/README.md) · [Architecture decision index](harbor-and-pine/program-governance/adr-index.md) · [Auburn Financial Group reference index](references/auburn-financial-group/README.md) · [Professional development](professional-development/README.md)

> **Portfolio direction (December 2026):** Harbor & Pine Insurance is the primary fictional enterprise modernization program. Auburn Financial Group (AFG) remains a historical architecture case study with its existing designs, implementation records and validation evidence preserved.

## Three professional pillars

| Pillar | Focus | Representative evidence |
|---|---|---|
| **I. Cloud Security Architecture & Engineering** | Azure and AWS cloud architecture, landing zones, governance guardrails, hybrid networking, infrastructure as code, secure platform engineering and automation | Architecture designs and ADRs, Terraform/Bicep modules, policy-as-code, positive/negative tests, reproducible deployment evidence |
| **II. Data Protection** | Data security architecture, classification, DLP, encryption, private access, information governance and SaaS data protection | Data-flow and trust-boundary designs, classification/control mappings, protection policies, validation evidence and privacy trade-offs |
| **III. Leadership, Governance, Security & Technical Leadership** | Architecture governance, business-risk alignment, technology operating models, stakeholder leadership, operational excellence and economic trade-offs | Decision records, risk and control ownership, executive recommendations, operating standards, acceptance criteria, cost and resilience assessments |

Identity and Zero Trust are cross-cutting architectural capabilities, not a standalone specialization. DevSecOps and infrastructure automation enable repeatable delivery across the portfolio. Security operations supports assurance, response, resilience and continuous improvement.

## Flagship enterprise program — Harbor & Pine Insurance

Harbor & Pine is a fictional insurer with roughly 1,200 employees, a Microsoft-centric environment and an acquired AWS-based insurtech, QuoteFast. Its cloud transformation addresses security governance, workforce access, information protection and sustainable operating practices. The target direction is an Azure-first, Zero Trust–aligned hybrid and multicloud architecture built on governed landing zones. Enterprise-scale architecture is modeled separately from reduced-lab implementation and validated evidence.

| Project | Objective | Status |
|---|---|---|
| [Cloud Governance & Platform Security — Azure + AWS](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab) | Implement preventive and detective controls, policy-as-code, secure pipelines, remediation and cross-cloud governance | Active; see [project status](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab/blob/main/docs/project-status.md) for dated evidence and remaining work |
| [Enterprise Connectivity & Digital Workplace](harbor-and-pine/enterprise-connectivity-digital-workplace/README.md) | Design and validate secure corporate laptop, BYOD and AVD access, hub-and-spoke networking, hybrid DNS, private connectivity and network inspection | Sprint 1 complete (December 20–26, 2026): reduced lab deployed with Bicep, 7 of 7 runtime tests passed, then removed. See the [test evidence and its limits](harbor-and-pine/enterprise-connectivity-digital-workplace/evidence/2026-12-24-sprint1-runtime-tests.md). Hybrid DNS, firewall inspection and workforce access are design-only |
| Data Security & Information Protection | Translate information protection requirements into cloud and SaaS architecture, classification, DLP and validated data controls | Planned |
| Technology Strategy, Governance & Operations | Establish design assurance, ownership, risk decisions, service reliability, operational readiness and cost accountability | Cross-project; evidence developed as the workstreams mature |

The projects are complementary. Cloud Governance & Platform Security establishes control intent; Enterprise Connectivity & Digital Workplace engineers network and workload infrastructure under that contract; Data Security & Information Protection defines requirements for sensitive information; governance makes the decisions, trade-offs and operating responsibilities defensible.

See the [portfolio roadmap and integration model](PORTFOLIO-ROADMAP.md) for control mappings, the phased transition from AFG and next delivery objectives.

## Historical architecture case study — Auburn Financial Group

The [AFG — Enterprise Architecture Case Study](AFG-CASE-STUDY.md) preserves the original architectural narrative, previous design decisions and evidence links. AFG is a separate fictional finance scenario, not an implemented Harbor & Pine environment.

| Existing work | Evidence |
|---|---|
| Brownfield assessment and engineering foundation | [Enterprise Discovery & Risk Assessment](00-enterprise-assessment/README.md) · [Bootstrap](00-bootstrap/README.md) |
| Azure Landing Zone and brownfield subscription transition | [Cloud Platform Foundation](01-azure-landing-zone/README.md) · [Validation](01-azure-landing-zone/evidence/phase1-landing-zone-validation.md) |
| Representative policy-as-code and storage exposure control | [Governance & Security Guardrails](02-cloud-governance/README.md) · [Validation](02-cloud-governance/evidence/phase2-governance-validation.md) |
| Architecture decisions | [Landing-zone governance boundary](01-azure-landing-zone/decisions/ADR-002-azure-landing-zone-governance-boundary-model.md) · [Brownfield transition](01-azure-landing-zone/decisions/ADR-003-brownfield-subscription-transition-strategy.md) |
| Workload identity design | [Threat model](03-zero-trust-identity/workload-identity-threat-model.md) — design, validation pending |

The original phase IDs and evidence remain intact. Future work follows the updated [portfolio roadmap](PORTFOLIO-ROADMAP.md); historical phase descriptions do not imply current priorities or completed implementation.

## Engineering capabilities

| Area | Tools and practices |
|---|---|
| Cloud architecture | Azure Landing Zones, Azure networking, Private Link, hybrid DNS, Azure Policy; selected AWS IAM, S3, networking and governance scenarios |
| Infrastructure as code | Terraform for cloud guardrails, Bicep for the Enterprise Connectivity & Digital Workplace workstream; separate resource ownership |
| Secure delivery | GitHub Actions, Azure DevOps, OIDC federation, Checkov, OPA/Rego, controlled deployments |
| Identity and workload security | Microsoft Entra ID, Conditional Access, RBAC, PIM, managed and federated identities |
| Information protection | Microsoft Purview and DLP where supported, classification, encryption, secrets and key management, secure storage |
| Operational assurance | Microsoft Sentinel and Defender capabilities where justified, Azure Monitor, governance evidence, recovery and incident readiness |
| Automation | Python, PowerShell, KQL and APIs for inventory, control validation, drift detection and evidence collection |

Supporting repositories:

- [Cloud Security Automation Engineering](https://github.com/johnhiltonjr/cloud-security-python-journey) — security-focused programming and automation practice.
- [Azure Security Engineering Foundations](https://github.com/johnhiltonjr/MyAzureCloudProjects) — earlier hands-on Azure security and cloud engineering exercises.

Technologies listed are areas of practice, design or evaluation; their inclusion does not establish completed implementation or vendor certification.

## Architecture method

```mermaid
flowchart LR
    A[Business requirement and risk] --> B[Architecture decision]
    B --> C[Security control]
    C --> D[Engineering implementation]
    D --> E[Validation evidence]
    E --> F[Residual risk and operations]
    F --> G[Continuous improvement]
```

Every significant design should identify the business problem, alternatives, decision rationale, implementation boundary, security control, test result, ownership and residual risk.

### Evidence standards

- **Modeled:** Fictional business context or proposed architecture.
- **Observed:** Actual lab configuration or recorded tooling output.
- **Validated:** Test performed with reproducible evidence and explicit scope.
- **Planned:** Future work; not claimed as implemented.

These are independent, cost-controlled personal development labs. All business scenarios are fictional. Public artifacts use sanitized examples and must not contain confidential employer information, deployment secrets, tenant data, state files or unauthorized operational evidence.

## Portfolio objective

Demonstrate the ability to assess enterprise risk, design and engineer secure cloud platforms, protect sensitive data, validate architecture through reproducible evidence, and communicate defensible technology decisions to engineering and business stakeholders.
