## Traffic Matrix

| Rule ID | NSG | Direction | Priority | Source | Destination | Protocol / Port | Action | Justification (Requirement) |
|---------|-----|-----------|----------|--------|-------------|-----------------|--------|-----------------------------|
| ECDW-NSG-01 | nsg-hp-prod-scus-01 | Outbound | 4000 | 10.240.1.0/26 | 10.240.1.64/27 | TCP / 443 | Allow | D-06; NTC-01, NTC-02 |
| ECDW-NSG-02 | nsg-hp-prod-scus-01 | Inbound | 4001 | 10.240.1.0/26 | 10.240.1.64/27 | TCP / 443 | Allow | D-06; NTC-01, NTC-02 |
| ECDW-NSG-03 | nsg-hp-prod-scus-01,nsg-hp-nonprod-scus-01,nsg-hp-avd-scus-01,nsg-hp-hub-scus-01 | Inbound | 4090 | * | * | * | Deny | Quarantine baseline |
| ECDW-NSG-04 | nsg-hp-prod-scus-01,nsg-hp-nonprod-scus-01,nsg-hp-avd-scus-01,nsg-hp-hub-scus-01| Outbound | 4091 | * | * | * | Deny | Quarantine baseline |



## Destination decision

Selected option: Private Endpoint subnet (10.240.1.64/27).

Using the subnet CIDR avoids depending on a fixed Private Endpoint
IP address, reducing maintenance if the endpoint IP changes.

The trade-off is broader access because other private endpoints
deployed in this subnet could also receive TCP/443 traffic.

Revisit trigger: If additional private endpoints are deployed in
snet-pe, reassess whether the destination should be restricted
to the individual Blob Private Endpoint IP address.


## Return traffic

No additional inverse NSG rule is required.

Azure NSGs are stateful. Once the application initiates an allowed
TCP/443 connection to the Private Endpoint, response traffic
for that established connection is automatically permitted.