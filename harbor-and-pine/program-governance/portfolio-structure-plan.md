# Portfolio structure plan: from AFG-centric to the Harbor & Pine program (ADR-PGM-001)

| | |
|---|---|
| Version | 1.2 |
| Date | December 17, 2026 |
| Status | **Accepted** as the governing organizational baseline (John Hilton Jr., Dec 17, 2026). This file is part of the additive restructuring package it describes. |
| Pillar | III (architecture governance), supporting all workstreams |

## 1. Decisions

| # | Decision |
|---|---|
| A1 | Additive restructuring. **All historical AFG directories stay at their existing paths.** No relocation, deletion, pipeline change or merge without separate authorization. |
| A2 | The AFG reference area is `references/auburn-financial-group/`; capability mappings are in `references/afg-hp-capability-mapping.md`. |
| A3 | Program-level governance records live in `harbor-and-pine/program-governance/`. |
| A4 | Four workstreams: CGPS, ECDW, DSIP, TSGO. CGPS implementation stays in Cloud-Guardrails-Lab, with no duplicate Terraform in this repository. |
| A5 | ECDW's implementation structure is unchanged until Sprint 0 acceptance. |
| A6 | No empty-directory scaffolding: README files only; other folders are created when a deliverable needs them. |
| A7 | Professional development: `README.md`, `competency-matrix.md`, `learning-objectives/`, `assignments/`, `sprint-assessments/`, `architecture-defense/`. |
| A8 | Five-level competency scale: **Awareness · Guided · Independent · Advanced · Architect**. |
| A9 | **Private** (never in this repository): baseline ratings, personal gap assessments, detailed mentor feedback. **Public**: learning objectives, competency targets, reviewed assignments, sanitized engineering evidence, architecture outcomes. |
| A10 | No speculative baseline ratings. Baselines are set only through diagnostic exercises. |
| A11 | (a) Backlog identifiers (`BL-<WS>-nn`) are kept distinct from security control identifiers (`C-01`..`C-07`) and from decision IDs. (b) Competency evidence is labelled **expected** until a reviewed artifact exists. |

## 2. Why paths are kept (dependency findings)

| # | Dependency | Consequence |
|---|---|---|
| D1 | `azure-pipelines.yml` hard-codes `00-bootstrap/terraform` and its service connection, and triggers on every PR and push to `main` | No move of `00-bootstrap`. The trigger was checked before any new PR: no active pipeline found (BL-TSGO-11, Dec 17). Any change to it needs separate authorization. |
| D2 | Partial `azurerm` backends in `00-bootstrap/terraform`, `01-azure-landing-zone/infrastructure-as-code/terraform` and `01-brownfield-lab/terraform`; backend configuration and state are git-ignored and held locally | Terraform directories are never moved |
| D3 | `00-enterprise-assessment/terraform` is superseded ("do not apply") | Treated like D2 |
| D4 | Relative Markdown links, including upward (`../`) links | A link check is a validation gate |
| D5 | `03-zero-trust-identity/labs/generate_afg_identity_data.py` defaults to its own path | Path kept |
| D6 | `scripts/create_afg_phase3.py` targets a former account | Archive only |
| D7 | Other repositories link only to this repository's root | No impact |
| D8 | External deep links (résumé, applications) can't be inventoried | Another reason not to relocate |
| D9 | The ECDW CI path filter is tied to the ECDW folder | The restructuring doesn't touch it |
| D10 | Root `README.md` and `AFG-CASE-STUDY.md` are the current front pages | Navigation is added, not replaced |

## 3. Current-to-target mapping

| Current path | Harbor & Pine disposition | Logical owner | Navigation | Path changes? |
|---|---|---|---|---|
| `README.md` | Program front page | TSGO | "Start here" block at the top; AFG content kept | Edited additively |
| `PORTFOLIO-ROADMAP.md`, `AFG-CASE-STUDY.md` | Governing / reference | TSGO | Linked from the program index | No |
| `azure-pipelines.yml` | Historical, frozen | — | AFG reference index | **Never** (D1) |
| `00-bootstrap/`, `01-azure-landing-zone/`, `01-brownfield-lab/`, `00-enterprise-assessment/terraform/` | Reference patterns; state frozen | CGPS (reference) | AFG reference index | **Never** (D1–D3) |
| `00-enterprise-assessment/` (documents) | Discovery method → TSGO (adapt) | TSGO | AFG reference index | No |
| `02-cloud-governance/` | → Cloud-Guardrails-Lab (GR → C mapping) | CGPS | AFG reference index | No |
| `03-zero-trust-identity/` | Cross-cutting identity | Cross-cutting | AFG reference index | No |
| `04`–`07` | Superseded by ECDW / TSGO / CGPS / DSIP | Per workstream | AFG reference index | No |
| `08-ai-security/` | Deferred | — | AFG reference index | No |
| `09-dlv-fintech-platform/` | Parked | — | AFG reference index | No |
| `organization/`, `scripts/` | AFG reference / archive | TSGO | AFG reference index | No |
| `harbor-and-pine/enterprise-connectivity-digital-workplace/` | Active | ECDW | Program index | No (A5) |

## 4. Package content

```text
README.md                                                        EDIT: "Start here" block only
harbor-and-pine/README.md                                        program index
harbor-and-pine/program-governance/adr-index.md                  decision namespaces + AFG aliases (no file renamed)
harbor-and-pine/program-governance/portfolio-structure-plan.md   this plan
harbor-and-pine/cloud-governance-platform-security/README.md     pointer; implementation = Cloud-Guardrails-Lab
harbor-and-pine/data-security-information-protection/README.md
harbor-and-pine/technology-strategy-governance-operations/README.md
references/auburn-financial-group/README.md                      AFG reference index
references/afg-hp-capability-mapping.md                          capability reuse records
professional-development/README.md
professional-development/competency-matrix.md                    targets + expected evidence (no ratings)
professional-development/learning-objectives/ecdw-sprint-01.md
professional-development/assignments/README.md
professional-development/sprint-assessments/README.md
professional-development/architecture-defense/README.md
```

Nothing under `0*/`, `organization/`, `scripts/`, `.github/`, `azure-pipelines.yml`, `PORTFOLIO-ROADMAP.md` or the ECDW folder is touched.

## 5. Workstream README template

1. Business problem and outcome
2. Scope (in / out / deferred)
3. Requirements and controls (C-01..C-07)
4. Architecture (diagrams, `ADR-<WS>-nnn`)
5. Implementation location and ownership (asset / repository path / IaC / state owner / deployment approver)
6. Status and evidence (configured / policy-applicable / policy-enforced / validated)
7. AFG reuse
8. Risks, decisions and limitations
9. Operations (runbooks, teardown, cost actuals)
10. Learning (links to `professional-development/`)
11. Roles

## 6. Delivery sequence

| Step | Action | Owner | Status |
|---|---|---|---|
| 1 | Transfer the ECDW Sprint 0 bundles | John | Done |
| 2 | Independent validation and governance review of Sprint 0 | John / ChatGPT | G1 record prepared; awaiting signature |
| 3 | Verify the historical Azure DevOps pipeline trigger (D1) | John | Done: no active pipeline found (BL-TSGO-11) |
| 4 | Prepare this package as a separate documentation change on the accepted baseline | Claude | Done, on its own branch |
| 5 | Validation (§7) | Claude | See the package validation report |
| 6 | Submit for review. No merge. | Claude → John | Submitted; review after G1 is signed |

## 7. Validation criteria

1. Relative link check: 0 broken.
2. `git diff --stat <baseline>..` shows changes **only** in the §4 paths.
3. No `*.tf` file and no workflow file added or changed.
4. Every AFG top-level path appears in `references/auburn-financial-group/README.md`.
5. Each workstream README has the 11 sections; the CGPS README states that implementation lives in Cloud-Guardrails-Lab.
6. No `.gitkeep` files added and no empty directories.
7. Public professional-development files contain no ratings, gap assessments or mentor feedback.
8. The ECDW CI path filter still matches (ECDW path unchanged).

## 8. Risks

| Risk | Mitigation |
|---|---|
| A new PR triggers an authenticated AFG pipeline run (D1) | Trigger verified before any PR; no active pipeline found |
| Broken deep links (D8) | No relocation |
| Terraform working directories lose their state binding (D2) | Never moved |
| Conflicts with the Sprint 0 branch or roadmap PRs | Package built on the accepted Sprint 0 baseline; no shared files |
| Private assessment content reaches the public repository | Criterion 7; ratings are kept outside the repository |
| Restructuring crowds out ECDW | Sequenced after Sprint 0 acceptance |
