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

module networks './modules/virtual-network.bicep' = [
  for network in plan.networks: {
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
  }
]

// Plan v2: subnet arrays, private endpoint subnet in prod (D-06), reserved hub ranges (D-03/D-04, not created).
// Peering: hub <-> each spoke only (A1). Still no UDR, resolver, NVA, test VM, private endpoint, or public IP.

// Hub and spokes are derived from the plan roles, never typed by hand.
var hubNetworks = filter(plan.networks, n => n.role == 'hub')
var spokeVnetNames = map(filter(plan.networks, n => n.role != 'hub'), n => n.vnetName)

module peering './modules/peering.bicep' = {
  name: 'hp-ecdw-peering'
  params: {
    hubVnetName: hubNetworks[0].vnetName
    spokeVnetNames: spokeVnetNames
  }
  dependsOn: [
    networks
  ]
}
