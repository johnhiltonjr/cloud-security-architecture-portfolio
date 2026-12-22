// One Linux test VM for the ECDW network tests. Private only: no public IP, reached through
// Azure Serial Console (D-05). Managed identity for Entra ID access to Blob (R18).
targetScope = 'resourceGroup'

param location string
param tags object
param vmName string

@description('Resource ID of the subnet for the VM NIC.')
param subnetId string

@description('Approved sizes only (D-02.3). Changing this list is a reviewed change, priced by price-lab.py.')
@allowed([
  'Standard_B2ats_v2'
])
param vmSize string = 'Standard_B2ats_v2'

param adminUsername string

@description('Serial Console login password. Supplied at deploy time; never stored in the repo.')
@secure()
param adminPassword string

@description('SSH public key (no SSH path exists today; kept for parity with the R13 baseline).')
param sshPublicKey string

resource nic 'Microsoft.Network/networkInterfaces@2024-05-01' = {
  name: 'nic-${vmName}'
  location: location
  tags: tags
  properties: {
    ipConfigurations: [
      {
        name: 'ipconfig1'
        properties: {
          privateIPAllocationMethod: 'Dynamic'
          subnet: {
            id: subnetId
          }
          // No publicIPAddress: by design the VM has no internet path.
        }
      }
    ]
  }
}

resource vm 'Microsoft.Compute/virtualMachines@2024-07-01' = {
  name: vmName
  location: location
  tags: tags
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    hardwareProfile: {
      vmSize: vmSize
    }
    securityProfile: {
      securityType: 'TrustedLaunch'
      uefiSettings: {
        secureBootEnabled: true
        vTpmEnabled: true
      }
    }
    osProfile: {
      computerName: vmName
      adminUsername: adminUsername
      adminPassword: adminPassword
      linuxConfiguration: {
        disablePasswordAuthentication: false // Serial Console needs a password login
        ssh: {
          publicKeys: [
            {
              path: '/home/${adminUsername}/.ssh/authorized_keys'
              keyData: sshPublicKey
            }
          ]
        }
      }
    }
    storageProfile: {
      imageReference: {
        publisher: 'Canonical'
        offer: 'ubuntu-24_04-lts'
        sku: 'server'
        version: 'latest'
      }
      osDisk: {
        name: 'osdisk-${vmName}'
        createOption: 'FromImage'
        deleteOption: 'Delete'
        diskSizeGB: 30 // E4 tier, as priced in cost-model.json
        managedDisk: {
          storageAccountType: 'StandardSSD_LRS'
        }
      }
    }
    networkProfile: {
      networkInterfaces: [
        {
          id: nic.id
          properties: {
            deleteOption: 'Delete'
          }
        }
      ]
    }
    diagnosticsProfile: {
      bootDiagnostics: {
        enabled: true // managed storage; required for Serial Console
      }
    }
  }
}

output vmName string = vm.name
output principalId string = vm.identity.principalId
