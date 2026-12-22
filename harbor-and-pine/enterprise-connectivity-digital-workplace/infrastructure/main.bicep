targetScope = 'resourceGroup'

@description('Accountable owner for newly created personal-lab resources; do not include sensitive identity data.')
@minLength(1)
param owner string

@description('Harbor & Pine reduced lab only.')
@allowed([
  'southcentralus'
])
param location string = 'southcentralus'

@description('Local admin user name for the test VMs.')
param adminUsername string

@description('Serial Console password for the test VMs (D-05). Supplied at deploy time only.')
@secure()
param adminPassword string

@description('SSH public key for the test VMs.')
param sshPublicKey string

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
      securityRules: network.?securityRules ?? []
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
// Peering: hub <-> each spoke only (A1). Still no UDR, resolver, NVA, test VM or public IP.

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

// Private Blob access (D-06): PE in prod snet-pe; zone linked to hub and prod only (never nonprod).
var prodNetwork = filter(plan.networks, n => n.role == 'prod')[0]
var peSubnet = filter(prodNetwork.subnets, s => s.purpose == 'private-endpoints')[0]
var dnsLinkedRoles = [
  'hub'
  'prod'
]

module storagePe './modules/storage-private-endpoint.bicep' = {
  name: 'hp-ecdw-storage-pe'
  params: {
    location: location
    tags: {
      owner: owner
      project: 'harbor-and-pine-ecdw'
      environment: 'simulated-production'
      lifecycle: 'temporary-lab'
      managedBy: 'bicep'
    }
    storageAccountName: 'sthpecdw${take(uniqueString(resourceGroup().id),10)}'
    privateEndpointSubnetId: resourceId(
      'Microsoft.Network/virtualNetworks/subnets',
      prodNetwork.vnetName,
      peSubnet.name
    )
    dnsLinkedVnetIds: map(
      filter(plan.networks, n => contains(dnsLinkedRoles, n.role)),
      n => resourceId('Microsoft.Network/virtualNetworks', n.vnetName)
    )
  }
  dependsOn: [
    networks
  ]
}

// Test VMs (D-05): one in prod snet-app, one in nonprod snet-test. Private only.
var testVmRoles = [
  'prod'
  'nonprod'
]
var testVms = [
  for role in testVmRoles: {
    role: role
    network: filter(plan.networks, n => n.role == role)[0]
  }
]

module vms './modules/test-vm.bicep' = [
  for t in testVms: {
    name: 'hp-ecdw-vm-${t.role}'
    params: {
      location: location
      tags: {
        owner: owner
        project: 'harbor-and-pine-ecdw'
        environment: t.network.environment
        lifecycle: 'temporary-lab'
        managedBy: 'bicep'
      }
      vmName: 'vm-hp-${t.role}-test-01'
      subnetId: resourceId(
        'Microsoft.Network/virtualNetworks/subnets',
        t.network.vnetName,
        filter(t.network.subnets, s => s.purpose == 'test')[0].name
      )
      adminUsername: adminUsername
      adminPassword: adminPassword
      sshPublicKey: sshPublicKey
    }
    dependsOn: [
      networks
    ]
  }
]

// R18 / R07 option (b): only the PROD VM may read Blob, scoped to the storage account.
module prodBlobReader './modules/blob-reader-assignment.bicep' = {
  name: 'hp-ecdw-prod-blob-reader'
  params: {
    storageAccountName: storagePe.outputs.storageAccountName
    principalId: vms[indexOf(testVmRoles, 'prod')].outputs.principalId
  }
}
