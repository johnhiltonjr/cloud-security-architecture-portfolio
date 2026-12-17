# ECDW Sprint 1 learning objectives (Dec 20–26, 2026)

The sprint scope is unchanged: four VNets, one storage account, one private endpoint, one private DNS zone and two test VMs in `sub-sandbox`. These objectives measure what I can do myself, separately from whether the lab got built.

| LO | Objective | Demonstrated when |
|---|---|---|
| LO1 | Design hub-and-spoke segmentation and justify the private endpoint and DNS-zone-link placement | I write ADR-ECDW-002 myself, and it survives review with at most minor changes |
| LO2 | Implement Bicep peering and NSG rules from a traffic matrix | My peering module and NSG permits pass CI and review without anyone else writing them |
| LO3 | Explain and troubleshoot Private Link DNS resolution | I predict the DNS tests (NTC-01/03) correctly before running them, and diagnose a seeded DNS fault unaided |
| LO4 | Interpret Network Watcher evidence (effective rules, IP flow verify, next hop, effective routes) | I predict the NSG and routing tests with reasons; at least 80% match the actual results, and I explain every mismatch |
| LO5 | Defend the architecture to a review board | A 10-minute defense on Dec 26 that answers challenge questions on isolation, cost, identity and residual risk |

Assignments: [assignments/](../assignments/README.md). Outcomes are published in [sprint-assessments/](../sprint-assessments/README.md) after review.
