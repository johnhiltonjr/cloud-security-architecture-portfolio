// One VNet with its NSG. Subnets are declared INLINE (see plan v2 notes in README):
// the VNet and its subnets are one atomic definition with one owner, so a VNet
// redeployment can never try to remove subnets owned elsewhere.
targetScope = 'resourceGroup'

param location string
param vnetName string
param nsgName string
param addressPrefix string
param tags object

@description('Subnets from network-plan.json: name, prefix, purpose, optional privateEndpointNetworkPolicies.')
@minLength(1)
param subnets array

@description('Reviewed allow rules from network-plan.json (traffic matrix). Added to the quarantine baseline, inline.')
param securityRules array = []

// Allow rules come from the plan; each carries its traffic-matrix ID and justification.
var allowRules = [
  for r in securityRules: {
    name: r.name
    properties: {
      description: '${r.id}: ${r.justification}'
      access: 'Allow'
      direction: r.direction
      priority: r.priority
      protocol: r.protocol
      sourceAddressPrefix: r.source
      sourcePortRange: '*'
      destinationAddressPrefix: r.destination
      destinationPortRange: r.port
    }
  }
]

// Quarantine baseline (ECDW-NSG-03/04): present on every NSG, always last.
var quarantineRules = [
  {
    name: 'deny-all-inbound'
    properties: {
      access: 'Deny'
      direction: 'Inbound'
      priority: 4090
      protocol: '*'
      sourceAddressPrefix: '*'
      sourcePortRange: '*'
      destinationAddressPrefix: '*'
      destinationPortRange: '*'
    }
  }
  {
    name: 'deny-all-outbound'
    properties: {
      access: 'Deny'
      direction: 'Outbound'
      priority: 4091
      protocol: '*'
      sourceAddressPrefix: '*'
      sourcePortRange: '*'
      destinationAddressPrefix: '*'
      destinationPortRange: '*'
    }
  }
]

// Quarantined by default; reviewed allow rules (traffic matrix) are added from the plan.
resource nsg 'Microsoft.Network/networkSecurityGroups@2024-05-01' = {
  name: nsgName
  location: location
  tags: tags
  properties: {
    securityRules: concat(allowRules, quarantineRules) // inline: one owner, no child-rule drift
  }
}

resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: vnetName
  location: location
  tags: tags
  properties: {
    addressSpace: {
      addressPrefixes: [
        addressPrefix
      ]
    }
    subnets: [
      for s in subnets: {
        name: s.name
        properties: {
          addressPrefix: s.prefix
          defaultOutboundAccess: false
          networkSecurityGroup: {
            id: nsg.id
          }
          // Only private-endpoint subnets set this. 'NetworkSecurityGroupEnabled' makes NSG rules
          // apply to private endpoint traffic (without it the PE side ignores the NSG).
          privateEndpointNetworkPolicies: s.?privateEndpointNetworkPolicies ?? 'Disabled'
        }
      }
    ]
  }
}

output vnetId string = vnet.id
output subnetIds array = [for (s, i) in subnets: vnet.properties.subnets[i].id]
