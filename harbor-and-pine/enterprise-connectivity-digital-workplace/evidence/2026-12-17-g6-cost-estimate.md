# G6 evidence: ECDW Sprint 1 cost estimate (Beehive, exit 0)

| | |
|---|---|
| Gate | G6 (pricing). **Passed.** |
| Executed by | John, on Beehive, 2026-12-17 21:44 UTC |
| Commit | `2e4035dc36e06ff1572bced0d492c16238f86bf9` (branch `review/g6-pricing`) |
| Command | `price-lab.py scripts/sprint0/cost-model.json --ceiling 25 --forgotten-ceiling 100 --defender-pricing <private inventory>/defender-pricing.json` |
| Exit code | **0** |
| Ceilings | $25 planned / $100 forgotten teardown, approved by John (D-02) |
| Disclosure review | Public list prices and Defender plan tiers only. No subscription or tenant identifiers, no resource IDs, no network ranges. The Defender inventory file stays private. |

The report below is verbatim:

---

# ECDW Sprint 1 cost estimate — public list prices retrieved 2026-12-17T21:44:40+00:00

- **planned**: 48 h. All billable resources exist for 48 hours (Dec 21-22), then the resource group is deleted (RB-01).
- **forgotten**: 730 h. Teardown is missed and everything runs for a full month (730 hours). This is the exposure the budget alert and the expiresOn tag are meant to catch.

| Item | Meter (unit, effective from) | Price per base unit | planned qty / USD | forgotten qty / USD | Status |
|---|---|---|---|---|---|
| Test VMs (2 x Standard_B2ats_v2, Linux, pay-as-you-go) | Virtual Machines Basv2 Series / B2ats v2 [southcentralus] (1 Hour, 2023-09-01) | 0.01130 | 96 Hour / 1.08 | 1.46e+03 Hour / 16.50 | ok |
| OS disks (2 x Standard SSD E4 LRS) | Standard SSD Managed Disks / E4 LRS Disk [southcentralus] (1/Month, 2019-01-01) | 2.40000 | 0.132 Month / 0.32 | 2 Month / 4.80 | ok |
| Defender for Servers Plan 2 on the 2 test VMs (subscription plan, paid meter) | Microsoft Defender for Servers / Standard P2 Node [southcentralus] (1/Hour, 2018-06-01) | 0.02000 | 96 Hour / 1.92 | 1.46e+03 Hour / 29.20 | ok |
| Blob private endpoint (hourly) | Virtual Network Private Link / Standard Private Endpoint [Global] (1 Hour, 2020-02-01) | 0.01000 | 48 Hour / 0.48 | 730 Hour / 7.30 | ok |
| Private DNS zone (privatelink.blob, commercial US) | Azure DNS / Private Zone [Zone 1] (1, 2019-12-01) | 0.50000 | 0.0658 Month / 0.03 | 1 Month / 0.50 | ok; API unit '1' read as per Month (https://azure.microsoft.com/en-us/pricing/details/dns/ (per hosted zone per month, partial months pro-rated daily); Retail Prices API on Beehive 2026-12-17: Zone 1 Private Zone $0.50, unitOfMeasure '1') |
| Storage account, Hot LRS blob data (test blob; billed as 1 GB-month minimum assumption) | General Block Blob v2 / Hot LRS Data Stored [southcentralus] (1 GB/Month, 2017-02-03) | 0.01840 | 0.0658 GB/Month / 0.00 | 1 GB/Month / 0.02 | ok |
| Defender for Storage on the test storage account (per-account plan) | — | — | 0 | 0 | n/a: StorageAccounts is Free |
| Defender for Storage malware scanning on upload (add-on) | — | — | 0 | 0 | n/a: StorageAccounts is Free |

Defender for Cloud plan state (private inventory; trial status ignored, paid meters used):
- CloudPosture: Free
- StorageAccounts: Free
- VirtualMachines: Standard, subPlan P2, extensions enabled: AgentlessVmScanning

**planned total: $3.83**
**forgotten total: $58.32**

Ceiling for the planned scenario: $25.00; forgotten-teardown ceiling: $100.00

**Verdict: WITHIN CEILING (planned $3.83 ≤ $25.00)**

Public list prices, USD, pay-as-you-go. Assumptions are in cost-model.json.

---

## Notes

- The forgotten-teardown ceiling is enforced: the tool exits 4 if it is exceeded. The Verdict line shows only the planned comparison. That is a known cosmetic gap; the logic is correct.
- `FoundationalCspm` is Standard in the inventory. Foundational CSPM is the free tier and bills nothing per resource. Paid Defender CSPM (`CloudPosture`) is Free.
- An earlier run on the same day failed closed with HTTP 429 from the Retail Prices API, as designed. It passed after waiting.
- List prices exclude discounts and credits. Check actual costs after teardown (RB-01).
