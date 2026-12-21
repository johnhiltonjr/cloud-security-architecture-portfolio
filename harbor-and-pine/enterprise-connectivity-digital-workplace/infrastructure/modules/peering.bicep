// Hub-and-spoke peering for the ECDW lab.
// Spoke-to-spoke peering is impossible BY CONSTRUCTION: the module only accepts one hub and a
// list of spokes, and every peering it creates has the hub on one side.

targetScope = 'resourceGroup'

@description('Name of the hub VNet (same resoucre group).')
param hubVnetName string

@description('Names of the spoke Vnets (same resource group). hub->spoke and spoke->hub')
@minLength(1)
param spokeVnetNames array

// Existing references: this module never creates or changes the VNet themselves.
resource hub 'Microsoft.Network/virtualNetworks@2024-05-01' existing = {
  name: hubVnetName
}

resource spokes 'Microsoft.Network/virtualNetworks@2024-05-01' existing = [
  for s in spokeVnetNames: {
    name: s
  }
]

// Peering security properties, identical in both directions:
// - allowVirtualNetworkAccess true : the peer's address space is reachable (NSGs still decide what is allowed).
// - allowForwardedTraffic    false : no NVA in the lab (D-04); do not accept traffic that originated elsewhere.
// - allowGatewayTransit      false : the hub has no VPN/ExpressRoute gateway to share.
// - useRemoteGateways        false : nothing to use; must pair with allowGatewayTransit on the other side.

resource hubToSpoke 'Microsoft.Network/virtualNetworks/virtualNetworkPeerings@2024-05-01' = [
  for (s, i) in spokeVnetNames: {
    parent: hub
    name: 'peer-${hubVnetName}-to-${s}'
    properties: {
      remoteVirtualNetwork: {
        id: spokes[i].id
      }
      allowVirtualNetworkAccess: true
      allowForwardedTraffic: false
      allowGatewayTransit: false
      useRemoteGateways: false
    }
  }
]

resource spokeToHub 'Microsoft.Network/virtualNetworks/virtualNetworkPeerings@2024-05-01' = [
  for (s, i) in spokeVnetNames: {
    parent: spokes[i]
    name: 'peer-${s}-to-${hubVnetName}'
    properties: {
      remoteVirtualNetwork: {
        id: hub.id
      }
      allowVirtualNetworkAccess: true
      allowForwardedTraffic: false
      allowGatewayTransit: false
      useRemoteGateways: false
    }
  }
]
