# AFG → Harbor & Pine capability mapping

Each row is a reuse record: which AFG asset, which Harbor & Pine capability it informs, how it is reused, and what has to change. **Reuse means the pattern, not the evidence.** Harbor & Pine claims only what Harbor & Pine itself has validated.

Reuse decision: **Reuse** (as is) · **Adapt** (changed for Harbor & Pine) · **Reference** (read, not copied) · **Retire** (not used).

| # | AFG asset (path) | AFG evidence status | Harbor & Pine capability | Workstream | Decision | Required changes / conditions | Backlog | H&P status |
|---|---|---|---|---|---|---|---|---|
| M-01 | `organization/` principles | Complete | Program architecture principles and evidence standard | TSGO | Adapt | Rewrite for an insurer; add the four-column evidence model and the private/public split | BL-TSGO-04 | Not started |
| M-02 | `00-enterprise-assessment/` method (traceability, risk register) | Modeled | Workstream requirements and risk traceability | TSGO | Adapt | Map BR/SEC/TR to C-01..C-07; new risk IDs, no reuse of R-001..008 | BL-TSGO-05 | Not started |
| M-03 | `00-bootstrap/` remote state + workload identity federation | Validated (AFG) | Secretless Terraform delivery | CGPS | Reference | New identities and state in the Harbor & Pine lab subscriptions; AFG state never imported | BL-CGPS-05 | Not started |
| M-04 | `01-azure-landing-zone/` management-group model, AFG-ADR-002/003 | Validated (AFG) | Subscription target architecture | TSGO / CGPS | Reference | John proposes the Harbor & Pine design first; separate ADR and approval | BL-TSGO-15 | Not started |
| M-05 | `01-brownfield-lab/` weak workload | Observed (AFG) | Negative tests for guardrails | CGPS | Adapt | Rebuild in Harbor & Pine scope with teardown | BL-CGPS-08 | Not started |
| M-06 | `02-cloud-governance/` GR-01..06 | Proposed; GR-02 validated (AFG) | Controls C-01..C-07 | CGPS | Adapt | Per control: intent, effect, scope and owner verified; GR-03 deferred | BL-CGPS-04 | Not started |
| M-07 | `03-zero-trust-identity/` workload-identity threat model | Modeled | Workload identity design (ECDW test VMs, CGPS pipelines) | Cross-cutting | Adapt | Apply to managed identities and the R07/R18 design | BL-CGPS-06 | Not started |
| M-08 | `04`–`07` stubs | — | ECDW, TSGO, CGPS, DSIP | — | Retire | Superseded; the stubs stay in place | — | — |
| M-09 | `azure-pipelines.yml` | Historical | — | — | Retire (frozen) | Kept unchanged; trigger checked | BL-TSGO-11 | Done (verified Dec 17, 2026) |

"H&P status" changes only when a reviewed Harbor & Pine artifact exists. It then links to that artifact.
