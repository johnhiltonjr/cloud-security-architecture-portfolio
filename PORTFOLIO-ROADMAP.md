# Portfolio roadmap and integration model

**Direction established:** December 2026. This is the forward-looking portfolio roadmap, not a record of completed deployments.

## Active program: Harbor & Pine Insurance

Harbor & Pine is a fictional Microsoft-centric insurer with approximately 1,200 employees and an acquired AWS-based insurtech, QuoteFast. The [Cloud Governance & Platform Security scenario](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab/blob/main/docs/scenario.md) is the current source for the modeled enterprise context and its original control catalog. Expansion into workforce modernization and data protection requires explicit new architecture decisions; do not silently change scenario facts or control scopes.

| Workstream | Primary outcome | Authoritative repository / status |
|---|---|---|
| Cloud Governance & Platform Security | Prevent, detect, and remediate cloud misconfiguration; validate secure deployment and transferable Azure/AWS controls | [Cloud-Guardrails-Lab](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab) — active; consult its dated [status document](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab/blob/main/docs/project-status.md) for verified checkpoints |
| Enterprise Connectivity & Digital Workplace | Secure workforce access; hub-and-spoke connectivity, hybrid DNS, private endpoints, workload segmentation and architecture validation | Independent Bicep project in this repository; first reduced-lab sprint completed December 20–26, 2026 ([evidence and limits](harbor-and-pine/enterprise-connectivity-digital-workplace/evidence/2026-12-24-sprint1-runtime-tests.md)). Hybrid DNS, inspection and workforce access are design-only |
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

## Consolidation execution plan — December 17, 2026

**Decision proposed for review:** Integrate architectural capabilities into one Harbor & Pine program without merging repository histories or changing historical AFG evidence. The existing portfolio is the program index, the Cloud Guardrails Lab owns policy and its Terraform resources, and each implementation workstream owns its own state and evidence. AFG and the earlier engineering labs are reference sources, not the same deployment or evidence baseline.

### Workstream ownership and transfer rules

| Source | Target / owner of future work | Transfer method | Completion condition |
|---|---|---|---|
| AFG enterprise discovery (00) | Technology Strategy, Governance & Operations | Adapt assessment, requirements and risk traceability method | New fictional requirements and risk ownership recorded; historical evidence remains AFG |
| AFG landing-zone design and bootstrap (00–01) | Cloud Governance & Platform Security | Reference or adapt governance boundary, subscription, tagging and bootstrap patterns only | Explicit new architecture decisions; no reassignment or import of historical AFG Terraform-managed resources |
| AFG governance and secure engineering (02, 06) | Cloud Guardrails Lab | Evaluate controls, CI gates and reusable policy patterns against the existing control catalog | One control owner; no duplicate Terraform state or parallel policy baselines |
| AFG identity (03) | Cross-cutting Entra and workload trust within platform, ECDW and data protection | Retain risk and design patterns; map to workforce, privileged and workload identity requirements | Applicable identities and tests documented; historical or untested material labeled as such |
| AFG network (04) | [Enterprise Connectivity & Digital Workplace](harbor-and-pine/enterprise-connectivity-digital-workplace/README.md) | Adapt patterns to an independent synthetic Bicep lab; do not copy operational parameters | Scoped, compiled implementation, reviewed proposal, positive/negative validation and limitations |
| AFG operations (05) | Technology Strategy, Governance & Operations | Translate service ownership, monitoring and operational assurance patterns into each active workstream | Runbooks, ownership, risk and service/cost/recovery evidence recorded |
| AFG information protection (07) | Data Security & Information Protection | Establish a new Harbor & Pine information classification and protection use case | Requirements, control mapping, test design, results and licensing constraints |
| AFG emerging tech and fintech scenarios (08–09) | Deferred / parked | Retain and revisit only through a specifically approved requirement | No standalone sprint allocation by default |
| Earlier standalone OPA/Rego and automation labs | Cloud Guardrails policy and remediation workstreams; Python engineering when a generic utility is justified | Compare existing controls, selectively port reviewed functions and tests; reference original work | Exact source provenance, non-duplicative use case, equivalent tests and new evidence |
| Cloud Security Automation Engineering | Supporting engineering repository | Complete unfinished exercises independently; promote only generic, tested reusable components on demand | Clear owner and import/usage boundary; no duplication of project-specific code |
| Azure Security Engineering Foundations | Historical reference repository | Link relevant foundational exercises from real work items when useful | Historical status retained; links reviewed before use |
| Retired EDM project | Archived; excluded from active work | Preserve recovery materials privately; do not reuse deployment configuration or assume cloud decommissioning | Portfolio cleanup completed; any cloud retirement is a separately authorized activity |
| Historical Deep Ellum Payments and AWS acquisition work | Reference patterns only; future AWS implementation belongs to fictional QuoteFast | Map relevant AWS-native IAM, networking and governance patterns to new requirements; do not rename old deployments | QuoteFast-specific decisions, evidence and separate cloud ownership recorded |

### Separate integration boundaries

- **Program index:** this repository owns architecture narrative, ADRs, requirements, workstream links, risk decisions and sanitized evidence references.
- **Terraform guardrails:** Cloud Guardrails Lab owns its policy definitions, initiative assignments, control lifecycle and Terraform state. Existing Module 1 and Module 2 branches remain separate until reviewed.
- **Bicep connectivity:** ECDW owns only its newly authorized lab network and related resources. No shared Terraform/Bicep ownership, imported brownfield deployment or automatic deployment on branch merge.
- **Data protection:** define requirements and classifications first; select a feasible private-storage and data protection use case that consumes existing networking and governance controls. Do not imply Purview or other licensed controls have been exercised without actual evidence.
- **Technology leadership:** each sprint produces decision records, risk ownership, cost considerations, change approvals and operational acceptance; it is not an additional disconnected lab.
- **Publication:** use fictional data only. No confidential employer designs, tenant data, raw plan/state files, real operational inventories or secrets. Employer projects remain outside the personal program.

### Transition milestones and schedule

| Window | Milestone | Exit gate |
|---|---|---|
| Dec 17–19, 2026 | Sprint 0 alignment and preflight | Portfolio links and paths verified; technical handoff completed; compilation and sandbox/IPAM/cost checks recorded; draft technical changes reviewed |
| Dec 20–26 | ECDW Sprint 1 | Four-VNet foundation evaluated; controlled hub-and-spoke peering, private access and DNS scoped; approved positive/negative tests or explicit blocked results; teardown and evidence documented |
| Dec 27–Jan 7, 2027 | Cloud Guardrails priority closure and integration | Module 1 deploy/artifact risks resolved or accepted explicitly; Module 2 lineage reconciled; priority controls validated within scope; assess remaining modules against Jan 7 planning target |
| Jan 8 onward | Pillar II initial use case | Define one practical information-protection scenario, required tooling/licensing, classification and testable control outcomes; reuse ECDW private access and guardrails rather than build duplicate infrastructure |
| Ongoing | Pillar III leadership and governance evidence | One risk/decision/ownership/operating artifact per significant architecture increment; review business tradeoffs and portfolio outcomes |

The schedule is a proposed sequencing model. The 50/25/25 pillar allocation is a flexible development target across the program, not a requirement that every sprint consume identical proportions. January 7 is a planning target, not a guarantee; resolve remaining scope explicitly rather than assert completion.

### Closure gates for technical branches

- **ECDW (closed December 24, 2026):** Sprint 1 was reviewed, deployed, tested and removed ([evidence](harbor-and-pine/enterprise-connectivity-digital-workplace/evidence/2026-12-24-sprint1-runtime-tests.md)). The original pre-deployment gate is kept for history: `feature/hp-ecdw-bicep-foundation` contains an independent synthetic candidate foundation (baseline commit `86bb73e`). The owner-reported offline CIDR check passed and compiler invocation produced no reported diagnostics. Verify the expected compiler output and retain exact version/result as evidence. A scoped inventory check showed no candidate overlap in the selected subscription; this is not enterprise IPAM or live connectivity validation. No deployment is implied. Review scope, denied/public paths, cost, What-If, rollback and owner approval before deployment.
- **Cloud Guardrails Module 1:** [PR #5](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab/pull/5) is open/draft; PR static validation passed, including Checkov regression, Rego and validator tests. Azure plan and deployment jobs were skipped on the PR by design. Confirm restricted plan-artifact handling, environment approvals and the approved target scope before marking ready or merging a main-triggered workflow.
- **Module 2:** preserve `feature/m2-jit-access-governance`; compare its ancestry and changed files to the accepted Module 1 baseline before deliberate integration. Revalidate detection/remediation, JIT, exceptions and evidence independently.
- **Remaining modules:** prioritize Module 3 pipeline identity and artifact hardening according to risk; Module 4 QuoteFast AWS-native controls and Module 5 SaaS/workload onboarding follow documented requirements. Do not claim control implementation from a plan or archived lab test.

The Cloud Guardrails [project status](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab/blob/main/docs/project-status.md) is dated December 6 and predates later CI evidence. Ask its technical owner to reconcile and update it through a reviewed documentation change; keep the historical checkpoint and newer evidence distinguishable.

### Integration governance

For every proposed transfer, create a backlog item containing source reference, Harbor & Pine requirement/control, target owner and path, reuse decision (reference / adapt / retire / defer), dependency, acceptance test and evidence status. A transfer closes only when implementation or reference is reviewed and its evidence is explicit; a historical pass does not satisfy a new lab's acceptance criteria.

Claude owns technical inventory, integration backlog, implementation and tests. ChatGPT owns portfolio governance, roadmap and career evidence presentation. Gemini owns market and technology intelligence and independent factual research. John owns priorities, risk acceptance, subscription choices, architecture approval and deployment authorization.

## Phase 1 governance amendments — proposed for review, December 17, 2026

This follow-up refines the accepted consolidation plan after the technical owner's read-only inventory. No live cloud inventory, policy assignment, cost, or deployment status is certified by this documentation. John must approve the amended decisions and any subsequent cloud change.

| ID | Proposed governance clarification | Verification / ownership |
|---|---|---|
| A1 | Freeze historical AFG bootstrap, management-group and brownfield Terraform configurations and their state ownership. No new deployment, state migration, import, or reassignment to Harbor & Pine. | John retains accountability for historical cloud resources pending scoped inventory. Drift inspection, remediation or decommissioning is a separate approved activity; historical evidence is not proof of current live state. |
| A2 | Keep the reduced ECDW implementation in an authorized personal sandbox, in a new dedicated resource group, separate from existing JIT and unrelated workloads. CGPS remains the policy and Terraform owner for its own approved scopes. | Before preview or deploy, verify subscription/management-group hierarchy, inherited and local policy assignments, exclusions, exemptions, enforcement modes, identities, actual control applicability and resource inventory. Record configured, policy-applicable/enforced, validated and not assessed separately. Do not assume policy is absent or effective solely from subscription naming. |
| A3 | Namespace new architecture decisions by workstream: ADR-PGM, ADR-CGPS, ADR-ECDW, ADR-DSIP and ADR-TSGO followed by sequential numbers; use ADR-AFG aliases for historical reference. | Maintain a program ADR index with original path, identifier, namespace and status. Existing files and historical identifiers remain unchanged. |
| A4 | Harbor & Pine C-01–C-07 is the active control catalog. Cross-reference AFG GR-01→C-01, GR-02→C-02, GR-04→C-03, GR-05→C-04 and GR-06→C-05 as candidate mappings; GR-03 Key Vault diagnostics is deferred for new H&P scope pending a defined requirement. | Claude verifies control intent, applicability, effect, ownership and scope before accepting equivalence. Deferral is not a waiver of any applicable policy or existing security requirement. Past AFG tests do not count as H&P validation. |
| A5 | Enterprise discovery and risk requirements belong to TSGO; landing-zone and platform engineering belong to CGPS. | Record the owning workstream for every risk, requirement and deliverable; keep traceability between owners. |
| A6 | Use GitHub Actions for new personal-lab automation. Existing AFG Azure DevOps materials are historical and not an authorization to run deployments. | ECDW starts with static-only CI, read-only repository permission, no cloud OIDC token permission and no automatic deployment. Separately review existing historical workflow triggers before enabling, disabling or running them. |

### Technical integration and information protection gates

- **Module 2 JIT:** do not merge or rebase the historical M2 feature branch onto the active baseline as-is. The technical assessment identified overlapping Module 1 changes. After M1 is accepted, create a new integration branch from the accepted main, review the exact JIT-specific paths and their dependency closure, transfer only approved changes with provenance, and rerun the appropriate simulation and integration tests. Preserve the original branch. Do not treat changed-file counts or simulation tests as proof of live JIT effectiveness.
- **Module 1 deployment readiness:** keep [PR #5](https://github.com/johnhiltonjr/Cloud-Guardrails-Lab/pull/5) in draft until artifact confidentiality, environment reviewers, deployment identity scope and main-trigger behavior are verified. Do not publish readable raw plans or state. Prefer an access-controlled plan handoff or a private, reviewed execution workflow; encrypted artifacts are a candidate only after key-management, access, integrity and retention controls are explicitly reviewed. No automatic or unapproved apply.
- **Sandbox cost and existing resources:** inventory scopes and currently enabled billable services, including applicable Defender plans, before creating test clients. Record existing overlapping networks and other workloads without modifying them. Establish an approved cost ceiling, short test window and teardown evidence. No subscription-wide security or service change merely to reduce lab cost.
- **Archive access:** retain historical source and state privately. Use local read-only inventories and explicitly allowlisted, sanitized source/test excerpts for review; never bulk-upload archived repositories containing state, plan files, credentials, Git history, confidential configuration or private operational data. Archive-dependent transfers do not block the first ECDW sprint.
- **Development-plan reconciliation:** Claude maps the December 14 learning/build schedule to the existing CGPS, ECDW, DSIP and TSGO workstreams, retires duplicate repo creation and standalone builds, and retains 50/25/25 pillar allocation across the program. The program roadmap governs priorities; technical deliverables remain in the relevant repository.

### Sprint 0 closing decision gates

Before starting approved deployment work, John and Claude must confirm the personal sandbox scope, read-only inventory and applicable policy coverage, dedicated resource-group plan, expected Bicep output, billable service assumptions, cost/teardown limits, and documented positive/negative tests. ADR index and control mapping are staged documentation tasks; archive review, historical drift checks and Module 2 integration are not prerequisites for Sprint 1. If the environment or control evidence is incomplete, continue offline design and compilation rather than deploying.
