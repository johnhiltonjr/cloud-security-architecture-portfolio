# Data Security & Information Protection (DSIP)

> **Status: planned (January 2027).** Nothing is built yet. This README records the intended scope so that ECDW and CGPS decisions account for it.

## 1. Business problem and outcome

Harbor & Pine holds policyholder, claims and payment data across Azure, Microsoft 365 and the acquired QuoteFast AWS estate. Its sensitive data isn't consistently discovered, classified or protected. **Outcome:** an enterprise data protection architecture, starting with one validated use case: sensitive data in Azure Storage, reachable only through private access, encrypted, classified and covered by access governance.

## 2. Scope

| In (first use case) | Out | Deferred |
|---|---|---|
| Classification of a test dataset; private-endpoint-only storage access (reusing ECDW); encryption and key management choices; access governance through role assignments and reviews; recovery expectations | Production data; any real personal data | Purview DLP across Microsoft 365 (licensing check first); AWS data protection for QuoteFast; AI data protection patterns |

## 3. Requirements and controls

C-02 (storage public network access disabled), C-04 (Key Vault public network access disabled) and C-05 (HTTPS-only storage) apply directly. C-07 (risk-based onboarding) sets the review depth by data sensitivity. DSIP-specific requirements are written when the use case is scoped (backlog R-16).

## 4. Architecture

No decisions recorded yet. Expected first decision: `ADR-DSIP-001`, the classification scheme and the protection baseline per class. See the [decision index](../program-governance/adr-index.md).

## 5. Implementation location and ownership

| Asset | Repository / path | IaC | State owner | Deployment approver |
|---|---|---|---|---|
| To be decided with the use case | Expected: this folder; storage and private connectivity reuse ECDW modules | Bicep (if it extends ECDW) | Expected: ECDW | John |

## 6. Status and evidence

Planned. No evidence exists, and none is claimed.

## 7. AFG reuse

`07-data-protection/` is a stub, superseded by this workstream. No AFG evidence is reused.

## 8. Risks, decisions and limitations

| Item | Note |
|---|---|
| Licensing: some Purview capabilities need paid licences | Check before scoping; design to transferable patterns where consoles aren't available |
| Scope creep into every emerging data-security tool | One use case first, priced under an approved ceiling |

## 9. Operations

Defined with the use case: classification upkeep, access reviews, key rotation, restore tests.

## 10. Learning

Data protection competency: [competency matrix](../../professional-development/competency-matrix.md).

## 11. Roles

John: owner and approver. Claude: engineering partner and mentor. ChatGPT: governance review. Gemini: market and technology research.
