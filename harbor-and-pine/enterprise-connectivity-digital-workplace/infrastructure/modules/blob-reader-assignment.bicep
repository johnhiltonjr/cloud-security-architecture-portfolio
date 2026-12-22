// Grants ONE identity Storage Blob Data Reader on ONE storage account (decision R07/b, Dec 22).
// Scope is the storage account, never the resource group or subscription.
targetScope = 'resourceGroup'

param storageAccountName string

@description('Object ID of the managed identity (service principal) to grant.')
param principalId string

// Built-in role: Storage Blob Data Reader
var blobDataReaderRoleId = '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1'

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  name: storageAccountName
}

resource assignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: storage
  name: guid(storage.id, principalId, blobDataReaderRoleId)
  properties: {
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', blobDataReaderRoleId)
    principalId: principalId
    principalType: 'ServicePrincipal'
  }
}
