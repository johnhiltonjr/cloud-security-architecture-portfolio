# Auburn Financial Group: reference case study index

> Auburn Financial Group is a separate fictional organization and an enterprise architecture reference case study. Its evidence proves AFG results only. Nothing here is redeployed, imported or relabelled as Harbor & Pine. **All AFG content remains at its original paths.**

Harbor & Pine Insurance is the flagship active program ([program index](../../harbor-and-pine/README.md)). This page indexes every AFG top-level path, says what it is and what evidence it holds, and records how Harbor & Pine uses it.

## Index

| AFG path | What it is | Evidence status | Harbor & Pine use | Harbor & Pine owner |
|---|---|---|---|---|
| [AFG-CASE-STUDY.md](../../AFG-CASE-STUDY.md), AFG sections of the [root README](../../README.md) | Case-study narrative and evidence links | Historical | Reference | TSGO |
| [organization/](../../organization/) | Profile, context, architecture principles | Complete | Principles adapted (BL-TSGO-04) | TSGO (`program-governance/`) |
| [00-enterprise-assessment/](../../00-enterprise-assessment/README.md) | Discovery, traceability, risks R-001..008, BR/SEC/TR requirements; AFG-ADR-001 | Modeled | Assessment method adapted (BL-TSGO-05) | TSGO |
| `00-enterprise-assessment/terraform/` | Superseded Terraform ("do not apply") | Superseded | None. Never moved. | — |
| [00-bootstrap/](../../00-bootstrap/README.md) | Remote state, workload identity federation, CI | Validated (AFG) | Reference pattern; **state frozen** | CGPS (reference) |
| [01-azure-landing-zone/](../../01-azure-landing-zone/README.md) | Management-group and subscription design; AFG-ADR-002/003; live management-group Terraform | Validated (AFG) | Reference; **state frozen** | CGPS (reference) |
| [01-brownfield-lab/](../../01-brownfield-lab/) | Deliberately weak workload | Observed (AFG) | Negative-test pattern (BL-CGPS-08) | CGPS |
| [02-cloud-governance/](../../02-cloud-governance/README.md) | Guardrails GR-01..06, exceptions, compliance evidence | Proposed; GR-02 validated (AFG) | Mapped to C-01..C-07 (BL-CGPS-04) | CGPS (Cloud-Guardrails-Lab) |
| [03-zero-trust-identity/](../../03-zero-trust-identity/) | Workload-identity threat model; identity data generator | Modeled / validated | Adapted (BL-CGPS-06) | Cross-cutting |
| [04-network-modernization/](../../04-network-modernization/) | Stub | — | Superseded by ECDW | ECDW |
| [05-security-operations/](../../05-security-operations/) | Stub | — | Superseded by TSGO operations | TSGO |
| [06-devsecops/](../../06-devsecops/) | Stub | — | Superseded by CGPS Module 3 | CGPS |
| [07-data-protection/](../../07-data-protection/) | Stub | — | Superseded by DSIP | DSIP |
| [08-ai-security/](../../08-ai-security/) | Stub | — | Deferred | — |
| [09-dlv-fintech-platform/](../../09-dlv-fintech-platform/) | Capstone; Deep Ellum acquisition scenario | — | Parked | — |
| [scripts/](../../scripts/) | AFG automation scripts | Archive | Archive only (`create_afg_phase3.py` targets a former account) | TSGO |
| [azure-pipelines.yml](../../azure-pipelines.yml) | AFG Azure DevOps CI | Historical | **Frozen.** Trigger checked Dec 17, 2026: no active pipeline found (BL-TSGO-11). Any change needs separate authorization. | — |
| `copper-a-auburn-financial-logo.png` | AFG brand asset | Historical | None | — |
| [PORTFOLIO-ROADMAP.md](../../PORTFOLIO-ROADMAP.md) | Transition plan from AFG to Harbor & Pine | Governing | Linked from the program index | TSGO |

`scripts/consolidation/` was added in December 2026 as Harbor & Pine consolidation tooling (archive inventory). It is not AFG content.

## Rules

1. No AFG directory, Terraform working directory or state is moved, renamed or deleted. Backend configuration and state stay where they are.
2. AFG evidence is cited as AFG evidence, using the decision aliases in the [decision index](../../harbor-and-pine/program-governance/adr-index.md).
3. Reuse is recorded field by field in the [capability mapping](../afg-hp-capability-mapping.md), including what changed.
