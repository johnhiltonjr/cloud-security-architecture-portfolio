# Sandbox inventory — sanitized summary
> Public version: VNet address spaces are withheld; the private summary and prefix file stay outside the repository.


- Subscription: `sub-sandbox` (ID masked)
- Captured from: `inventory-20261217T205357`
- Method: read-only Azure CLI and Resource Graph (`inventory-sandbox.sh`)

## 0. Collection completeness

Result: **COMPLETE**: every collection succeeded.

| Collection | Status | Records | Detail |
|---|---|---|---|
| account | ok | 1 | identity verified |
| cli-version | ok | 1 | az exit 0 |
| mg-ancestry | ok | 1 | 1 page(s) |
| resource-groups | ok | 6 | az exit 0 |
| resources | ok | 54 | 1 page(s) |
| locks | ok | 0 | az exit 0 |
| vnets | ok | 4 | 1 page(s) |
| network-watchers | ok | 4 | 1 page(s) |
| private-dns | ok | 2 | 1 page(s) |
| policy-assignments | ok | 3 | az exit 0 |
| policy-exemptions | ok | 0 | az exit 0 |
| policy-definitions | ok | 213 | all referenced definitions fetched |
| defender-pricing | ok | 18 | az exit 0 |
| my-role-assignments | ok | 4 | az exit 0 |
| budgets | ok | 0 | az exit 0 |

## 1. Management-group placement

Tenant Root Group → AFG → Sandbox

## 2. Resource groups

| Resource group | Location | Resources | owner tag | managedBy tag |
|---|---|---|---|---|
| rg-afg-bf-6nxews | centralus | 7 | — | — |
| NetworkWatcherRG | centralus | 5 | — | — |
| rg-afg-policy-lab | centralus | 0 | — | — |
| rg-hp-jit-lab-scus-01 | southcentralus | 35 | — | — |
| SirPatrickReagan | northcentralus | 0 | — | — |
| rg-az104-storage-demo | eastus2 | 7 | — | — |

## 3. Resources by type

| Type | Count |
|---|---|
| microsoft.compute/virtualmachines/extensions | 6 |
| microsoft.network/networksecuritygroups | 5 |
| microsoft.network/networkinterfaces | 5 |
| microsoft.network/networkwatchers | 4 |
| microsoft.network/virtualnetworks | 4 |
| microsoft.compute/disks | 4 |
| microsoft.automation/automationaccounts/runbooks | 4 |
| microsoft.compute/virtualmachines | 4 |
| microsoft.network/publicipaddresses | 4 |
| microsoft.storage/storageaccounts | 3 |
| microsoft.compute/sshpublickeys | 2 |
| microsoft.keyvault/vaults | 1 |
| microsoft.network/routetables | 1 |
| microsoft.web/serverfarms | 1 |
| microsoft.web/sites | 1 |
| microsoft.network/privatednszones | 1 |
| microsoft.network/privatednszones/virtualnetworklinks | 1 |
| microsoft.network/privateendpoints | 1 |
| microsoft.automation/automationaccounts | 1 |
| microsoft.operationalinsights/workspaces | 1 |

## 4. Virtual networks (existing condition — do not modify)

| VNet | Resource group | Address space | Subnets | Peerings |
|---|---|---|---|---|
| Supernetwork | networkwatcherrg | withheld (1 prefix(es)) | 1 | 0 |
| vnet-afg-bf-legacy-6nxews | rg-afg-bf-6nxews | withheld (1 prefix(es)) | 2 | 0 |
| Vnetdemojohn | rg-az104-storage-demo | withheld (1 prefix(es)) | 2 | 0 |
| vnet-hp-jit-lab-scus-01 | rg-hp-jit-lab-scus-01 | withheld (1 prefix(es)) | 5 | 0 |

Network Watcher instances: NetworkWatcher_centralus (networkwatcherrg), NetworkWatcher_eastus2 (networkwatcherrg), NetworkWatcher_northcentralus (networkwatcherrg), NetworkWatcher_southcentralus (networkwatcherrg). Record this so ECDW teardown never deletes a pre-existing watcher.

## 5. Policy assignments that apply (including inherited)

| Assignment | Scope | Enforcement | Not-scopes | Definition |
|---|---|---|---|---|
| AFG GR-02 Storage Public Network Audit | resource group: rg-afg-bf-6nxews | Default | 0 | /providers/Microsoft.Authorization/policyDefinitions/b2982f36-99f2-4db5-8eff-283140c09693 |
| AFG Training Storage Audit Assignment | resource group: rg-afg-policy-lab | Default | 0 | /subscriptions/<guid>/providers/Microsoft.Authorization/policyDefinitions/afg-training-storage-audit |
| ASC Default (subscription: <guid>) | subscription (this) | Default | 0 | /providers/Microsoft.Authorization/policySetDefinitions/1f3afdf9-d0c9-4c3d-847f-89da613e70a8 |

### Exemptions

_None found._

## 6. Defender for Cloud plans

| Plan | Tier | Sub-plan | Enabled extensions |
|---|---|---|---|
| VirtualMachines | Standard | P2 | AgentlessVmScanning |
| SqlServers | Free | — | — |
| AppServices | Free | — | — |
| StorageAccounts | Free | — | — |
| SqlServerVirtualMachines | Free | — | — |
| KubernetesService | Free | — | — |
| ContainerRegistry | Free | — | — |
| KeyVaults | Free | — | — |
| Dns | Free | — | — |
| Arm | Free | — | — |
| OpenSourceRelationalDatabases | Free | — | — |
| CosmosDbs | Free | — | — |
| Containers | Free | — | — |
| CloudPosture | Free | — | — |
| Api | Free | — | — |
| AI | Free | — | — |
| Discovery | Standard | — | — |
| FoundationalCspm | Standard | — | — |

## 7. Caller role assignments

| Role | Scope |
|---|---|
| User Access Administrator | / |
| Owner | subscription (this) |
| Owner | management group: afg |
| Owner | management group: <guid> |

## 8. Budgets

_None found._

## 9. Resource locks

_None found._
