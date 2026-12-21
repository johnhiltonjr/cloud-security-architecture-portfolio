// Private-only Blob storage for the ECDW lab: storage account + container, private endpoint in the
// prod PE subnet (D-06), private DNS zone linked to hub and prod only, and a DNS zone group so the
// endpoint registers its own A record.
targetScope = 'resourceGroup'

param location string
param tags object

@description('Globally unique, 3-24 lowercase letters and digits.')
@minLength(3)
@maxLength(24)
param storageAccountName string

@description('Resource ID of the private endpoint subnet (prod snet-pe).')
param privateEndpointSubnetId string

@description('Resource IDs of the VNets that may resolve the private name (hub and prod; never nonprod).')
param dnsLinkedVnetIds array

// Storage account: reachable ONLY through the private endpoint, Entra ID auth only.
resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageAccountName
  location: location
  tags: tags
  sku: {
    name: 'Standard_LRS'
  }
  kind: 'StorageV2'
  properties: {
    accessTier: 'Hot'
    publicNetworkAccess: 'Disabled' // C-02: no public endpoint access at all
    supportsHttpsTrafficOnly: true // C-05
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false // no anonymous containers
    allowSharedKeyAccess: false // keys disabled: only Entra ID tokens (managed identity, R18)
    networkAcls: {
      defaultAction: 'Deny'
      bypass: 'None'
    }
  }
}

resource blobService 'Microsoft.Storage/storageAccounts/blobServices@2023-05-01' = {
  parent: storage
  name: 'default'
}

resource container 'Microsoft.Storage/storageAccounts/blobServices/containers@2023-05-01' = {
  parent: blobService
  name: 'ecdw-test'
  properties: {
    publicAccess: 'None'
  }
}

// Private DNS zone for Blob. Zones are global resources; the name follows the cloud's storage suffix.
resource zone 'Microsoft.Network/privateDnsZones@2024-06-01' = {
  name: 'privatelink.blob.${environment().suffixes.storage}'
  location: 'global'
  tags: tags
}

// One link per allowed VNet. registrationEnabled=false: VMs must not auto-register into this zone.
resource links 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = [
  for (vnetId, i) in dnsLinkedVnetIds: {
    parent: zone
    name: 'link-${last(split(vnetId, '/'))}'
    location: 'global'
    tags: tags
    properties: {
      registrationEnabled: false
      virtualNetwork: {
        id: vnetId
      }
    }
  }
]

resource pe 'Microsoft.Network/privateEndpoints@2024-05-01' = {
  name: 'pe-${storageAccountName}-blob'
  location: location
  tags: tags
  properties: {
    subnet: {
      id: privateEndpointSubnetId
    }
    privateLinkServiceConnections: [
      {
        name: 'blob'
        properties: {
          privateLinkServiceId: storage.id
          groupIds: [
            'blob'
          ]
        }
      }
    ]
  }
}

// The zone group makes the endpoint write (and later remove) its A record in the zone automatically.
resource zoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = {
  parent: pe
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'blob'
        properties: {
          privateDnsZoneId: zone.id
        }
      }
    ]
  }
}

output storageAccountName string = storage.name
output blobHostName string = '${storage.name}.blob.${environment().suffixes.storage}'
output privateEndpointName string = pe.name
