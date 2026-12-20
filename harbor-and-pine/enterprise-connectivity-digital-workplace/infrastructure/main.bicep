targetScope = 'resourceGroup'

@description('Accountable owner for newly created personal-lab resources; do not include sensitive identity data.')
@minLength(1)
param owner string

@description('Harbor & Pine reduced lab only.')
@allowed([
  'southcentralus'
])
param location string = 'southcentralus'

// Candidate addresses only. Reconcile against personal IPAM before any What-If or deployment.
var plan = loadJsonContent('network-plan.json')

module networks './modules/virtual-network.bicep' = [for network in plan.networks: {
  name: 'hp-ecdw-${network.role}'
  params: {
    location: location
    vnetName: network.vnetName
    nsgName: network.nsgName
    addressPrefix: network.addressPrefix
    subnets: network.subnets
    tags: {
      owner: owner
      project: 'harbor-and-pine-ecdw'
      environment: network.environment
      lifecycle: 'temporary-lab'
      managedBy: 'bicep'
    }
  }
}]

// Plan v2: subnet arrays, private endpoint subnet in prod (D-06), reserved hub ranges (D-03/D-04, not created).
// Still no peering, UDR, resolver, NVA, test VM, private endpoint, or public IP.
