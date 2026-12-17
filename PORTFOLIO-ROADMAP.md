# Portfolio roadmap and integration model

**Direction established:** December 2026. This is the forward-looking portfolio roadmap, not a record of completed deployments.

## Active program: Harbor & Pine Insurance

Harbor & Pine is a fictional Microsoft-centric insurer with approximately 1,200 employees and an acquired AWS-based insurtech, QuoteFast. The [Cloud Governance & Platform Security scenario](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab/blob/main/docs/scenario.md) is the current source for the modeled enterprise context and its original control catalog. Expansion into workforce modernization and data protection requires explicit new architecture decisions; do not silently change scenario facts or control scopes.

| Workstream | Primary outcome | Authoritative repository / status |
|---|---|---|
| Cloud Governance & Platform Security | Prevent, detect, and remediate cloud misconfiguration; validate secure deployment and transferable Azure/AWS controls | [Cloud-Guardrails-Lab](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab) — active; consult its dated [status document](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab/blob/main/docs/project-status.md) for verified checkpoints |
| Enterprise Connectivity & Digital Workplace | Secure workforce access; hub-and-spoke connectivity, hybrid DNS, private endpoints, workload segmentation and architecture validation | Planned independent Bicep project; first reduced-lab sprint scheduled December 20–26, 2026; no implementation claims |
| Data Security & Information Protection | Data discovery/classification, access, encryption, lifecycle, DLP and information protection across Microsoft and cloud services | Planned workstream; scope and licensing to be determined |
| Technology Strategy, Governance & Operations | Business requirements, risk and control ownership, design reviews, cost/resilience trade-offs and operational excellence | Cross-project architecture evidence; separate operating-model artifacts as justified |

## Integration contract

Cloud Governance & Platform Security provides reusable security requirements and policy enforcement. Enterprise Connectivity & Digital Workplace consumes those requirements, owns its Bicep-managed infrastructure, and supplies workload-level validation evidence. Data Security & Information Protection supplies information-classification requirements that inform network, storage, identity and workload decisions. Governance records decisions, exceptions, cost, operational ownership and residual risk across all workstreams.

| Harbor & Pine control | Intended Enterprise Connectivity & Digital Workplace application |
|---|---|
| C-01 — Owner tags | Accountability of lab resource groups |
| C-02 — Storage public network access disabled | Private storage paths and private endpoint validation |
| C-03 — Approved regions | South Central US reduced lab; multiregion designs are modeled until approved |
| C-04 — Key Vault public network access disabled | Private secrets/key access when Key Vault is required |
| C-05 — HTTPS-only storage | Secure transfer for applicable storage |
| C-06 — Federated least-privilege pipelines | Bicep deployment identity and controlled CI/CD |
| C-07 — Risk-based onboarding | SaaS and workload review scaled to data sensitivity |

Terraform and Bicep must have distinct ownership boundaries; do not let both manage the same resource. Reconcile the Harbor & Pine platform/sandbox subscription terminology and management-group assignment scope before claiming compliance coverage. Azure Policy applies to Azure; AWS needs separate native enforcement. Link to observed evidence rather than copying it or implying that a test in AFG has been repeated in Harbor & Pine.

## AFG transition and preservation

The [AFG — Enterprise Architecture Case Study](AFG-CASE-STUDY.md) and its existing directories are historical architectural foundations. AFG is a separate fictional financial-services scenario; Harbor & Pine is not a renamed deployment of AFG. Preserve finding, requirement, control, ADR and validation identifiers and historical status. Transfer patterns through explicit mappings, not by rewriting prior evidence.

| Existing phase | Forward disposition |
|---|---|
| [00 — Enterprise Discovery & Risk Assessment](00-enterprise-assessment/README.md) | Retain assessment method, requirements and risk traceability |
| [00 — Engineering bootstrap](00-bootstrap/README.md) | Retain reusable IaC and deployment foundations |
| [01 — Cloud Platform Foundation](01-azure-landing-zone/README.md) | Retain validated AFG foundation; reference patterns in Harbor & Pine |
| [02 — Governance & Security Guardrails](02-cloud-governance/README.md) | Preserve representative GR-02 evidence; consolidate future governance development in Cloud Governance & Platform Security |
| [03 — Identity & Trust Architecture](03-zero-trust-identity/README.md) | Rescope future work to Entra ID, workload identities, privileged access and workforce trust; retire SailPoint specialization from the active roadmap |
| [04 — Hybrid Connectivity & Network Security](04-network-modernization/README.md) | Redirect future work to Harbor & Pine Enterprise Connectivity & Digital Workplace |
| [05 — Security Operations & Resilience](05-security-operations/README.md) | Rescope to platform telemetry, detection requirements, incident readiness and operational assurance |
| [06 — Secure Platform Engineering](06-devsecops/README.md) | Integrate secure delivery into active Terraform/Bicep workstreams rather than duplicating pipelines |
| [07 — Data Security & Information Protection](07-data-protection/README.md) | Elevate future work to Pillar II; preserve original risk references |
| [08 — Emerging Technology Security — Deferred](08-ai-security/README.md) | Defer standalone program; revisit when a defined cloud or data security requirement justifies it |
| [09 — Financial Technology Case Study — Parked](09-dlv-fintech-platform/README.md) | Park as separate product development; not an active security architecture flagship |

Historical phase READMEs retain earlier scope and evidence under capability-oriented display titles. Portfolio-direction notes distinguish historical design intent from current work; this roadmap governs future development. No historical evidence should be silently relabeled.

## Evidence and engineering standards

- Model and design: fictional assumptions, architecture requirements, alternatives, diagrams and decisions.
- Implement: version-controlled modules, pinned dependencies and safe parameters; record exact scopes.
- Validate: compilation, negative and positive tests, expected versus actual results, remaining limitations.
- Operate: owners, service objectives, costs, logging, recovery, change control and teardown.
- Preserve: observed and validated evidence as separate from planned work. Do not claim production deployments from synthetic labs.
- Protect: all public artifacts must use fictional data and sanitized examples; never publish employer-specific design details, confidential resource inventories, tenant IDs, credentials, state files or sensitive deployment output.

## Delivery sequence

1. Complete the reduced Network and Hybrid DNS architecture validation sprint for Harbor & Pine. Compile the Bicep starter and resolve defects before deployment.
2. Reconcile the Cloud Governance & Platform Security status with actual branch evidence and complete remaining priority modules; January 7, 2027 is a target, not a verified forecast.
3. Establish the Pillar II data protection scope and select one practical information security use case with measurable assurance criteria.
4. Build the governance and operating-model evidence across completed workstreams; evaluate risk, cost, reliability and ownership.

No new repository, cloud deployment, product selection or implementation approval is implied by this roadmap.
