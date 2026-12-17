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
    subnetName: network.subnetName
    subnetPrefix: network.subnetPrefix
    tags: {
      owner: owner
      project: 'harbor-and-pine-ecdw'
      environment: network.environment
      lifecycle: 'temporary-lab'
      managedBy: 'bicep'
    }
  }
}]

// Foundation stage only. No peering, UDR, resolver, test VM, private endpoint, or public IP.
