# Disagreement review sheet (generated)

Sample: 30 headline items, `random.Random(20261223).sample`, rep 0. Verdicts are in `verdicts.json`.

## N1_old_route_haiku45 vs N2_new_code_haiku45 (code change (same model)): 6 of 30 differ

### floodlight-009 (Floodlight)

Intent: In node 1, route HTTP traffic (TCP port 80) with IPv4 destination 10.0.0.3/32 via interface 2.

- gold: `{"actions": "output=2", "active": "true", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "name": "intent_09", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- N1_old_route_haiku45 (correct=True): `{"actions": "output=2", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3/32", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- N2_new_code_haiku45 (correct=True): `{"actions": "output=2", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`

### odl-001 (ODL)

Intent: Forward TCP traffic on port 80 destined for 10.0.0.3 through port 2.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "high_bandwidth_path_to_h3", "hard-timeout": 0, "id": "1", "idle-timeout": 0, "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-source-port": 80}, "priority": 110, "table_id": 0}]}`
- N1_old_route_haiku45 (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 100, "table_id": 0}]}`
- N2_new_code_haiku45 (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 105, "table_id": 0}]}`

### onos-046 (ONOS)

Intent: Prioritize routing SNMP traffic (UDP port 161) to port 5 using queue 0 of switch 4.

- gold: `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 198, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 0, "type": "QUEUE"}, {"port": "5", "type": "OUTPUT"}]}}]}`
- N1_old_route_haiku45 (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"queue": "0", "subtype": "QUEUE", "type": "L2MODIFICATION"}, {"port": "5", "type": "OUTPUT"}]}}]}`
- N2_new_code_haiku45 (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"queue": "0", "subtype": "QUEUE", "type": "L2_MODIFICATION"}, {"port": "5", "type": "OUTPUT"}]}}]}`

### onos-048 (ONOS)

Intent: In switch 3, create a slice for IoT devices. Route MQTT traffic (TCP port 1883) from 192.168.3.10 to 10.0.0.20/32 via port 2 and assign it to queue 1 for high-priority processing.

- gold: `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 500, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 6, "type": "IP_PROTO"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 1, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`
- N1_old_route_haiku45 (correct=False): `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"queue": 1, "subtype": "QUEUE", "type": "L2_MODIFICATION"}, {"port": "2", "type": "OUTPUT"}]}}]}`
- N2_new_code_haiku45 (correct=False): `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}, {"queueId": 1, "type": "SET_QUEUE"}]}}]}`

### ryu-012 (Ryu)

Intent: Prioritize blocking packets from 10.0.0.1 to 10.0.0.4 to enforce firewall rules effectively in node 4.

- gold: `{"actions": [], "dpid": 4, "match": {"eth_type": 2048, "ipv4_dst": "10.0.0.4", "ipv4_src": "10.0.0.1"}, "priority": 300, "table_id": 0}`
- N1_old_route_haiku45 (correct=True): `{"actions": [], "dpid": 4, "match": {"eth_type": 2048, "ipv4_dst": "10.0.0.4", "ipv4_src": "10.0.0.1"}, "priority": 100, "table_id": 0}`
- N2_new_code_haiku45 (correct=True): `{"actions": [], "dpid": 4, "match": {"eth_type": 2048, "ipv4_dst": "10.0.0.4", "ipv4_src": "10.0.0.1"}, "priority": 200, "table_id": 0}`

### ryu-049 (Ryu)

Intent: Using openflow 1, SIP signaling traffic (UDP 5060) coming from 192.168.1.50 (a VoIP server) to 10.0.0.100 (a VoIP client) should be assigned queue 3 for prioritization and forwarded via port 4.

- gold: `{"actions": [{"queue_id": 3, "type": "SET_QUEUE"}, {"port": 4, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 17, "ipv4_dst": "10.0.0.100", "ipv4_src": "192.168.1.50", "udp_dst": 5060}, "priority": 200, "table_id": 0}`
- N1_old_route_haiku45 (correct=False): `{"actions": [{"queue_id": 3, "type": "SET_QUEUE"}, {"port": 4, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 17, "ipv4_dst": "10.0.0.100", "ipv4_src": "192.168.1.50", "udp_src": 5060}, "priority": 100, "table_id": 0}`
- N2_new_code_haiku45 (correct=True): `{"actions": [{"queue_id": 3, "type": "SET_QUEUE"}, {"port": 4, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 17, "ipv4_dst": "10.0.0.100", "ipv4_src": "192.168.1.50", "udp_dst": 5060}, "priority": 100, "table_id": 0}`

## N2_new_code_haiku45 vs N3_new_code_haiku55 (model change (same code)): 16 of 30 differ

### floodlight-009 (Floodlight)

Intent: In node 1, route HTTP traffic (TCP port 80) with IPv4 destination 10.0.0.3/32 via interface 2.

- gold: `{"actions": "output=2", "active": "true", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "name": "intent_09", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- N2_new_code_haiku45 (correct=True): `{"actions": "output=2", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- N3_new_code_haiku55 (correct=True): `{"actions": "output=2", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3/32", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`

### floodlight-022 (Floodlight)

Intent: Ensure TCP packets on destination port 80 addressed to 10.0.0.3 are forwarded via port 2 using queue 0 of switch 1.

- gold: `{"actions": "set_queue=0,output=2", "active": "true", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "name": "intent_22", "priority": "200", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- N2_new_code_haiku45 (correct=True): `{"actions": "set_queue=0,output=2", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- N3_new_code_haiku55 (correct=False): `{"actions": "enqueue=2:0", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`

### floodlight-029 (Floodlight)

Intent: Direct TCP traffic on port 80 intended for 10.0.0.3 out through port 2, assigning it to queue 0 in node 1.

- gold: `{"actions": "set_queue=0,output=2", "active": "true", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "name": "intent_29", "priority": "200", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- N2_new_code_haiku45 (correct=True): `{"actions": "set_queue=0,output=2", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- N3_new_code_haiku55 (correct=False): `{"actions": "enqueue=2:0", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`

### floodlight-030 (Floodlight)

Intent: Using openflow 1, direct UDP traffic on port 80 intended for 10.0.0.3 out through port 2, assigning it to queue 1.

- gold: `{"actions": "set_queue=1,output=2", "active": "true", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.3", "name": "intent_30", "priority": "200", "switch": "00:00:00:00:00:00:00:01", "udp_dst": "80"}`
- N2_new_code_haiku45 (correct=True): `{"actions": "set_queue=1,output=2", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "udp_dst": "80"}`
- N3_new_code_haiku55 (correct=False): `{"actions": "enqueue=2:1", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "udp_dst": "80"}`

### floodlight-036 (Floodlight)

Intent: In switch 3, assign high-priority queue 2 to video streaming traffic (UDP port 8080) destined for 10.0.0.6 through interface 3.

- gold: `{"actions": "set_queue=2,output=3", "active": "true", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.6", "name": "intent_36", "priority": "200", "switch": "00:00:00:00:00:00:00:03", "udp_dst": "8080"}`
- N2_new_code_haiku45 (correct=True): `{"actions": "set_queue=2,output=3", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.6", "priority": "200", "switch": "00:00:00:00:00:00:00:03", "udp_dst": "8080"}`
- N3_new_code_haiku55 (correct=False): `{"actions": "enqueue=3:2", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.6", "priority": "200", "switch": "00:00:00:00:00:00:00:03", "udp_dst": "8080"}`

### odl-004 (ODL)

Intent: Block all IPv4 traffic from 10.0.0.1 to 10.0.0.4 with a high priority, ensuring the switch operates as a firewall.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "firewall_block_h1_to_h4", "hard-timeout": 0, "id": "1", "idle-timeout": 0, "instructions": {"instruction": [{"apply-actions": {"action": [{"drop-action": {}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 200, "table_id": 0}]}`
- N2_new_code_haiku45 (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"clear-actions": {}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 1000, "table_id": 0}]}`
- N3_new_code_haiku55 (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"drop-action": {}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 1000, "table_id": 0}]}`

### odl-029 (ODL)

Intent: Direct HTTP traffic intended for 10.0.0.3 out through port 2, assigning it to queue 0.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "tcp_port80_queue0_to_h3", "id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 200, "table_id": 0}]}`
- N2_new_code_haiku45 (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue": "0"}}, {"order": 1, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 100, "table_id": 0}]}`
- N3_new_code_haiku55 (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 105, "table_id": 0}]}`

### odl-033 (ODL)

Intent: Block communication between 10.0.0.1 and 10.0.0.4.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "firewall_block_h1_to_h4", "hard-timeout": 0, "id": "1", "idle-timeout": 0, "instructions": {"instruction": [{"apply-actions": {"action": [{"drop-action": {}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 200, "table_id": 0}]}`
- N2_new_code_haiku45 (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"clear-actions": {}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 100, "table_id": 0}]}`
- N3_new_code_haiku55 (correct=False): `null`

### odl-046 (ODL)

Intent: Prioritize routing SNMP traffic (UDP port 161) to port 5 using queue 0 of switch 4.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "snmp_port161_queue0_to_port5", "id": "14", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "5"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 17}, "udp-destination-port": 161}, "priority": 198, "table_id": 0}]}`
- N2_new_code_haiku45 (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue": "0"}}, {"order": 1, "output-action": {"output-node-connector": "5"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 17}, "udp-destination-port": 161}, "priority": 100, "table_id": 0}]}`
- N3_new_code_haiku55 (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "5"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 17}, "udp-destination-port": 161}, "priority": 110, "table_id": 0}]}`

### onos-039 (ONOS)

Intent: Using openflow 2, forward IPv6 traffic (Ethernet type 0x86DD) destined for fe80::1 through port 2.

- gold: `{"flows": [{"deviceId": "of:0000000000000002", "isPermanent": "true", "priority": 100, "selector": {"criteria": [{"ethType": "0x86DD", "type": "ETH_TYPE"}, {"ip": "fe80::1/128", "type": "IPV6_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}]}}]}`
- N2_new_code_haiku45 (correct=True): `{"flows": [{"deviceId": "of:0000000000000002", "isPermanent": "true", "priority": 100, "selector": {"criteria": [{"ethType": "0x86DD", "type": "ETH_TYPE"}, {"ip": "fe80::1/128", "type": "IPV6_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}]}}]}`
- N3_new_code_haiku55 (correct=False): `{"flows": [{"deviceId": "of:0000000000000002", "isPermanent": "true", "priority": 105, "selector": {"criteria": [{"ethType": "0x86DD", "type": "ETH_TYPE"}, {"ip": "fe80::1/128", "type": "IPV6_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}]}}]}`

### onos-046 (ONOS)

Intent: Prioritize routing SNMP traffic (UDP port 161) to port 5 using queue 0 of switch 4.

- gold: `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 198, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 0, "type": "QUEUE"}, {"port": "5", "type": "OUTPUT"}]}}]}`
- N2_new_code_haiku45 (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"queue": "0", "subtype": "QUEUE", "type": "L2_MODIFICATION"}, {"port": "5", "type": "OUTPUT"}]}}]}`
- N3_new_code_haiku55 (correct=True): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 0, "type": "QUEUE"}, {"port": "5", "type": "OUTPUT"}]}}]}`

### onos-047 (ONOS)

Intent: Route HTTP traffic originating from 192.168.1.2 on port 1 of switch 4 and destined for 10.0.0.5/32 through port 2, ensuring packets are assigned to queue 0 for low-latency processing and apply VLAN tag 100.

- gold: `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 400, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 6, "type": "IP_PROTO"}, {"ip": "192.168.1.2/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.5/32", "type": "IPV4_DST"}, {"tcpPort": 80, "type": "TCP_DST"}, {"port": 1, "type": "IN_PORT"}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 0, "type": "QUEUE"}, {"subtype": "VLAN_ID", "type": "L2MODIFICATION", "vlanId": 100}, {"port": "2", "type": "OUTPUT"}]}}]}`
- N2_new_code_haiku45 (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"port": "1", "type": "IN_PORT"}, {"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.1.2/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.5/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 80, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"subtype": "VLAN_PUSH", "type": "L2MODIFICATION", "vlanId": 100}, {"queueId": 0, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`
- N3_new_code_haiku55 (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"port": "1", "type": "IN_PORT"}, {"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.1.2/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.5/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 80, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"subtype": "VLAN_ID", "type": "L2MODIFICATION", "vlanId": "100"}, {"queueId": 0, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`

### onos-048 (ONOS)

Intent: In switch 3, create a slice for IoT devices. Route MQTT traffic (TCP port 1883) from 192.168.3.10 to 10.0.0.20/32 via port 2 and assign it to queue 1 for high-priority processing.

- gold: `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 500, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 6, "type": "IP_PROTO"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 1, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`
- N2_new_code_haiku45 (correct=False): `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}, {"queueId": 1, "type": "SET_QUEUE"}]}}]}`
- N3_new_code_haiku55 (correct=True): `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 1, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`

### ryu-010 (Ryu)

Intent: In switch 1, route default TCP traffic via interface 1.

- gold: `{"actions": [{"port": 1, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6}, "priority": 50, "table_id": 0}`
- N2_new_code_haiku45 (correct=True): `{"actions": [{"port": 1, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6}, "priority": 50, "table_id": 0}`
- N3_new_code_haiku55 (correct=True): `{"actions": [{"port": 1, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6}, "priority": 10, "table_id": 0}`

### ryu-036 (Ryu)

Intent: In switch 3, assign high-priority queue 2 to video streaming traffic (UDP port 8080) destined for 10.0.0.6 through interface 3.

- gold: `{"actions": [{"queue_id": 2, "type": "SET_QUEUE"}, {"port": 3, "type": "OUTPUT"}], "dpid": 3, "match": {"eth_type": 2048, "ip_proto": 17, "ipv4_dst": "10.0.0.6", "udp_dst": 8080}, "priority": 200, "table_id": 0}`
- N2_new_code_haiku45 (correct=True): `{"actions": [{"queue_id": 2, "type": "SET_QUEUE"}, {"port": 3, "type": "OUTPUT"}], "dpid": 3, "match": {"eth_type": 2048, "ip_proto": 17, "ipv4_dst": "10.0.0.6", "udp_dst": 8080}, "priority": 100, "table_id": 0}`
- N3_new_code_haiku55 (correct=True): `{"actions": [{"queue_id": 2, "type": "SET_QUEUE"}, {"port": 3, "type": "OUTPUT"}], "dpid": 3, "match": {"eth_type": 2048, "ip_proto": 17, "ipv4_dst": "10.0.0.6", "udp_dst": 8080}, "priority": 200, "table_id": 0}`

### ryu-038 (Ryu)

Intent: Drop all traffic from 10.0.0.9 on switch 2 while forwarding all other traffic normally.

- gold: `{"actions": [], "dpid": 2, "match": {"eth_type": 2048, "ipv4_src": "10.0.0.9"}, "priority": 300, "table_id": 0}`
- N2_new_code_haiku45 (correct=True): `{"actions": [], "dpid": 2, "match": {"ipv4_src": "10.0.0.9"}, "priority": 100, "table_id": 0}`
- N3_new_code_haiku55 (correct=True): `{"actions": [], "dpid": 2, "match": {"eth_type": 2048, "ipv4_src": "10.0.0.9"}, "priority": 200, "table_id": 0}`

## V1_openai_source vs N3_new_code_haiku55 (vendor: gpt-4.1-nano to Haiku 5.5): 17 of 30 differ

### floodlight-011 (Floodlight)

Intent: Route all packets received on port 1 of node 2 to interface 2.

- gold: `{"actions": "output=2", "active": "true", "in_port": "1", "name": "intent_11", "priority": "50", "switch": "00:00:00:00:00:00:00:02"}`
- V1_openai_source (correct=True): `{"actions": "output=2", "in_port": "1", "priority": "100", "switch": "00:00:00:00:00:00:00:02"}`
- N3_new_code_haiku55 (correct=True): `{"actions": "output=2", "in_port": "1", "priority": "50", "switch": "00:00:00:00:00:00:00:02"}`

### floodlight-013 (Floodlight)

Intent: Route default traffic of node 4 via interface 1.

- gold: `{"actions": "output=1", "active": "true", "name": "intent_13", "priority": "50", "switch": "00:00:00:00:00:00:00:04"}`
- V1_openai_source (correct=False): `{"actions": "output=1", "eth_type": "0x0800", "ipv4_dst": "0.0.0.0/0", "priority": "1", "switch": "00:00:00:00:00:00:00:04"}`
- N3_new_code_haiku55 (correct=True): `{"actions": "output=1", "priority": "1", "switch": "00:00:00:00:00:00:00:04"}`

### floodlight-022 (Floodlight)

Intent: Ensure TCP packets on destination port 80 addressed to 10.0.0.3 are forwarded via port 2 using queue 0 of switch 1.

- gold: `{"actions": "set_queue=0,output=2", "active": "true", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "name": "intent_22", "priority": "200", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- V1_openai_source (correct=True): `{"actions": "set_queue=0,output=2", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- N3_new_code_haiku55 (correct=False): `{"actions": "enqueue=2:0", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`

### floodlight-029 (Floodlight)

Intent: Direct TCP traffic on port 80 intended for 10.0.0.3 out through port 2, assigning it to queue 0 in node 1.

- gold: `{"actions": "set_queue=0,output=2", "active": "true", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "name": "intent_29", "priority": "200", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- V1_openai_source (correct=True): `{"actions": "set_queue=0,output=2", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`
- N3_new_code_haiku55 (correct=False): `{"actions": "enqueue=2:0", "eth_type": "0x0800", "ip_proto": "6", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "tcp_dst": "80"}`

### floodlight-030 (Floodlight)

Intent: Using openflow 1, direct UDP traffic on port 80 intended for 10.0.0.3 out through port 2, assigning it to queue 1.

- gold: `{"actions": "set_queue=1,output=2", "active": "true", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.3", "name": "intent_30", "priority": "200", "switch": "00:00:00:00:00:00:00:01", "udp_dst": "80"}`
- V1_openai_source (correct=True): `{"actions": "set_queue=1,output=2", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "udp_dst": "80"}`
- N3_new_code_haiku55 (correct=False): `{"actions": "enqueue=2:1", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.3", "priority": "100", "switch": "00:00:00:00:00:00:00:01", "udp_dst": "80"}`

### floodlight-036 (Floodlight)

Intent: In switch 3, assign high-priority queue 2 to video streaming traffic (UDP port 8080) destined for 10.0.0.6 through interface 3.

- gold: `{"actions": "set_queue=2,output=3", "active": "true", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.6", "name": "intent_36", "priority": "200", "switch": "00:00:00:00:00:00:00:03", "udp_dst": "8080"}`
- V1_openai_source (correct=False): `{"actions": "set_queue=2,output=3", "eth_type": "0x0800", "in_port": "3", "ip_proto": "17", "ipv4_dst": "10.0.0.6", "priority": "200", "switch": "00:00:00:00:00:00:00:03", "udp_dst": "8080"}`
- N3_new_code_haiku55 (correct=False): `{"actions": "enqueue=3:2", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.6", "priority": "200", "switch": "00:00:00:00:00:00:00:03", "udp_dst": "8080"}`

### odl-004 (ODL)

Intent: Block all IPv4 traffic from 10.0.0.1 to 10.0.0.4 with a high priority, ensuring the switch operates as a firewall.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "firewall_block_h1_to_h4", "hard-timeout": 0, "id": "1", "idle-timeout": 0, "instructions": {"instruction": [{"apply-actions": {"action": [{"drop-action": {}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 200, "table_id": 0}]}`
- V1_openai_source (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"drop-actions": {}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 200, "table_id": 0}]}`
- N3_new_code_haiku55 (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"drop-action": {}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 1000, "table_id": 0}]}`

### odl-029 (ODL)

Intent: Direct HTTP traffic intended for 10.0.0.3 out through port 2, assigning it to queue 0.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "tcp_port80_queue0_to_h3", "id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 200, "table_id": 0}]}`
- V1_openai_source (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 100, "table_id": 0}]}`
- N3_new_code_haiku55 (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 105, "table_id": 0}]}`

### odl-035 (ODL)

Intent: In switch 2, redirect all SSH traffic (TCP port 22) destined for 10.0.0.5 through port 4.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "ssh_port22_to_h5", "id": "4", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "4"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.5/32", "tcp-destination-port": 22}, "priority": 198, "table_id": 0}]}`
- V1_openai_source (correct=True): `{"flow-node-inventory:flow": [{"id": "2", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "4"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.5/32", "tcp-destination-port": 22}, "priority": 100, "table_id": 0}]}`
- N3_new_code_haiku55 (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "4"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.5/32", "tcp-destination-port": 22}, "priority": 105, "table_id": 0}]}`

### odl-046 (ODL)

Intent: Prioritize routing SNMP traffic (UDP port 161) to port 5 using queue 0 of switch 4.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "snmp_port161_queue0_to_port5", "id": "14", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "5"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 17}, "udp-destination-port": 161}, "priority": 198, "table_id": 0}]}`
- V1_openai_source (correct=False): `{"flow-node-inventory:flow": [{"id": "snmp-traffic", "instructions": {"instruction": [{"apply-actions": {"action": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "5"}}, {"order": 1, "set-queue": {"queue-id": 0}}]}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 17}, "udp-source-port": 161}, "priority": 100, "table_id": 0}]}`
- N3_new_code_haiku55 (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "5"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 17}, "udp-destination-port": 161}, "priority": 110, "table_id": 0}]}`

### onos-039 (ONOS)

Intent: Using openflow 2, forward IPv6 traffic (Ethernet type 0x86DD) destined for fe80::1 through port 2.

- gold: `{"flows": [{"deviceId": "of:0000000000000002", "isPermanent": "true", "priority": 100, "selector": {"criteria": [{"ethType": "0x86DD", "type": "ETH_TYPE"}, {"ip": "fe80::1/128", "type": "IPV6_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}]}}]}`
- V1_openai_source (correct=False): `{"flows": [{"deviceId": "of:0000000000000002", "isPermanent": "true", "priority": 105, "selector": {"criteria": [{"ethType": "0x86DD", "type": "ETH_TYPE"}, {"ipv6": "fe80::1/128", "type": "IPV6_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}]}}]}`
- N3_new_code_haiku55 (correct=False): `{"flows": [{"deviceId": "of:0000000000000002", "isPermanent": "true", "priority": 105, "selector": {"criteria": [{"ethType": "0x86DD", "type": "ETH_TYPE"}, {"ip": "fe80::1/128", "type": "IPV6_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}]}}]}`

### onos-046 (ONOS)

Intent: Prioritize routing SNMP traffic (UDP port 161) to port 5 using queue 0 of switch 4.

- gold: `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 198, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 0, "type": "QUEUE"}, {"port": "5", "type": "OUTPUT"}]}}]}`
- V1_openai_source (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 105, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"port": "5", "type": "OUTPUT"}, {"queueId": 0, "type": "SET_QUEUE"}]}}]}`
- N3_new_code_haiku55 (correct=True): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 0, "type": "QUEUE"}, {"port": "5", "type": "OUTPUT"}]}}]}`

### onos-047 (ONOS)

Intent: Route HTTP traffic originating from 192.168.1.2 on port 1 of switch 4 and destined for 10.0.0.5/32 through port 2, ensuring packets are assigned to queue 0 for low-latency processing and apply VLAN tag 100.

- gold: `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 400, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 6, "type": "IP_PROTO"}, {"ip": "192.168.1.2/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.5/32", "type": "IPV4_DST"}, {"tcpPort": 80, "type": "TCP_DST"}, {"port": 1, "type": "IN_PORT"}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 0, "type": "QUEUE"}, {"subtype": "VLAN_ID", "type": "L2MODIFICATION", "vlanId": 100}, {"port": "2", "type": "OUTPUT"}]}}]}`
- V1_openai_source (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 200, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.1.2/32", "type": "IPV4_SRC"}, {"port": "1", "type": "IN_PORT"}, {"ip": "10.0.0.5/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 80, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}, {"type": "SET_VLAN", "vlanId": 100}, {"queueId": 0, "type": "SET_QUEUE"}]}}]}`
- N3_new_code_haiku55 (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"port": "1", "type": "IN_PORT"}, {"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.1.2/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.5/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 80, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"subtype": "VLAN_ID", "type": "L2MODIFICATION", "vlanId": "100"}, {"queueId": 0, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`

### onos-048 (ONOS)

Intent: In switch 3, create a slice for IoT devices. Route MQTT traffic (TCP port 1883) from 192.168.3.10 to 10.0.0.20/32 via port 2 and assign it to queue 1 for high-priority processing.

- gold: `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 500, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 6, "type": "IP_PROTO"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 1, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`
- V1_openai_source (correct=False): `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 200, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}, {"queueId": 1, "type": "QUEUE"}]}}]}`
- N3_new_code_haiku55 (correct=True): `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 110, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 1, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`

### ryu-010 (Ryu)

Intent: In switch 1, route default TCP traffic via interface 1.

- gold: `{"actions": [{"port": 1, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6}, "priority": 50, "table_id": 0}`
- V1_openai_source (correct=True): `{"actions": [{"port": 1, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6}, "priority": 100, "table_id": 0}`
- N3_new_code_haiku55 (correct=True): `{"actions": [{"port": 1, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6}, "priority": 10, "table_id": 0}`

### ryu-029 (Ryu)

Intent: Direct TCP traffic on port 80 intended for 10.0.0.3 out through port 2, assigning it to queue 0 in node 1.

- gold: `{"actions": [{"queue_id": 0, "type": "SET_QUEUE"}, {"port": 2, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6, "ipv4_dst": "10.0.0.3", "tcp_dst": 80}, "priority": 200, "table_id": 0}`
- V1_openai_source (correct=False): `{"actions": [{"port": 2, "queue_id": 0, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6, "ipv4_dst": "10.0.0.3", "tcp_dst": 80}, "priority": 100, "table_id": 0}`
- N3_new_code_haiku55 (correct=True): `{"actions": [{"queue_id": 0, "type": "SET_QUEUE"}, {"port": 2, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6, "ipv4_dst": "10.0.0.3", "tcp_dst": 80}, "priority": 100, "table_id": 0}`

### ryu-034 (Ryu)

Intent: Route TCP traffic entering switch 1 on port 1 and targeted at port 80 through interface 2, placing it in queue 0 for priority handling.

- gold: `{"actions": [{"queue_id": 0, "type": "SET_QUEUE"}, {"port": 2, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "in_port": 1, "ip_proto": 6, "tcp_dst": 80}, "priority": 200, "table_id": 0}`
- V1_openai_source (correct=False): `{"actions": [{"port": 2, "queue": 0, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "in_port": 1, "ip_proto": 6, "tcp_dst": 80}, "priority": 100, "table_id": 0}`
- N3_new_code_haiku55 (correct=True): `{"actions": [{"queue_id": 0, "type": "SET_QUEUE"}, {"port": 2, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "in_port": 1, "ip_proto": 6, "tcp_dst": 80}, "priority": 100, "table_id": 0}`

## V1_openai_source vs V3_sonnet55_native (vendor: gpt-4.1-nano to Sonnet 5.5): 18 of 30 differ

### floodlight-011 (Floodlight)

Intent: Route all packets received on port 1 of node 2 to interface 2.

- gold: `{"actions": "output=2", "active": "true", "in_port": "1", "name": "intent_11", "priority": "50", "switch": "00:00:00:00:00:00:00:02"}`
- V1_openai_source (correct=True): `{"actions": "output=2", "in_port": "1", "priority": "100", "switch": "00:00:00:00:00:00:00:02"}`
- V3_sonnet55_native (correct=True): `{"actions": "output=2", "in_port": "1", "priority": "50", "switch": "00:00:00:00:00:00:00:02"}`

### floodlight-013 (Floodlight)

Intent: Route default traffic of node 4 via interface 1.

- gold: `{"actions": "output=1", "active": "true", "name": "intent_13", "priority": "50", "switch": "00:00:00:00:00:00:00:04"}`
- V1_openai_source (correct=False): `{"actions": "output=1", "eth_type": "0x0800", "ipv4_dst": "0.0.0.0/0", "priority": "1", "switch": "00:00:00:00:00:00:00:04"}`
- V3_sonnet55_native (correct=True): `{"actions": "output=1", "priority": "1", "switch": "00:00:00:00:00:00:00:04"}`

### floodlight-036 (Floodlight)

Intent: In switch 3, assign high-priority queue 2 to video streaming traffic (UDP port 8080) destined for 10.0.0.6 through interface 3.

- gold: `{"actions": "set_queue=2,output=3", "active": "true", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.6", "name": "intent_36", "priority": "200", "switch": "00:00:00:00:00:00:00:03", "udp_dst": "8080"}`
- V1_openai_source (correct=False): `{"actions": "set_queue=2,output=3", "eth_type": "0x0800", "in_port": "3", "ip_proto": "17", "ipv4_dst": "10.0.0.6", "priority": "200", "switch": "00:00:00:00:00:00:00:03", "udp_dst": "8080"}`
- V3_sonnet55_native (correct=True): `{"actions": "set_queue=2,output=3", "eth_type": "0x0800", "ip_proto": "17", "ipv4_dst": "10.0.0.6", "priority": "100", "switch": "00:00:00:00:00:00:00:03", "udp_dst": "8080"}`

### odl-004 (ODL)

Intent: Block all IPv4 traffic from 10.0.0.1 to 10.0.0.4 with a high priority, ensuring the switch operates as a firewall.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "firewall_block_h1_to_h4", "hard-timeout": 0, "id": "1", "idle-timeout": 0, "instructions": {"instruction": [{"apply-actions": {"action": [{"drop-action": {}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 200, "table_id": 0}]}`
- V1_openai_source (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"drop-actions": {}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 200, "table_id": 0}]}`
- V3_sonnet55_native (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"drop-action": {}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 200, "table_id": 0}]}`

### odl-029 (ODL)

Intent: Direct HTTP traffic intended for 10.0.0.3 out through port 2, assigning it to queue 0.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "tcp_port80_queue0_to_h3", "id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 200, "table_id": 0}]}`
- V1_openai_source (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 100, "table_id": 0}]}`
- V3_sonnet55_native (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "2"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.3/32", "tcp-destination-port": 80}, "priority": 105, "table_id": 0}]}`

### odl-033 (ODL)

Intent: Block communication between 10.0.0.1 and 10.0.0.4.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "firewall_block_h1_to_h4", "hard-timeout": 0, "id": "1", "idle-timeout": 0, "instructions": {"instruction": [{"apply-actions": {"action": [{"drop-action": {}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 200, "table_id": 0}]}`
- V1_openai_source (correct=False): `null`
- V3_sonnet55_native (correct=False): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"drop-action": {}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.4/32", "ipv4-source": "10.0.0.1/32"}, "priority": 100, "table_id": 0}, {"id": "2", "instructions": {"instruction": [{"apply-actions": {"action": [{"drop-action": {}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ipv4-destination": "10.0.0.1/32", "ipv4-source": "10.0.0.4/32"}, "priority": 100, "table_id": 0}]}`

### odl-035 (ODL)

Intent: In switch 2, redirect all SSH traffic (TCP port 22) destined for 10.0.0.5 through port 4.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "ssh_port22_to_h5", "id": "4", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "4"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.5/32", "tcp-destination-port": 22}, "priority": 198, "table_id": 0}]}`
- V1_openai_source (correct=True): `{"flow-node-inventory:flow": [{"id": "2", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "4"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.5/32", "tcp-destination-port": 22}, "priority": 100, "table_id": 0}]}`
- V3_sonnet55_native (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "4"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 6}, "ipv4-destination": "10.0.0.5/32", "tcp-destination-port": 22}, "priority": 105, "table_id": 0}]}`

### odl-046 (ODL)

Intent: Prioritize routing SNMP traffic (UDP port 161) to port 5 using queue 0 of switch 4.

- gold: `{"flow-node-inventory:flow": [{"flow-name": "snmp_port161_queue0_to_port5", "id": "14", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "5"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 17}, "udp-destination-port": 161}, "priority": 198, "table_id": 0}]}`
- V1_openai_source (correct=False): `{"flow-node-inventory:flow": [{"id": "snmp-traffic", "instructions": {"instruction": [{"apply-actions": {"action": [{"apply-actions": {"action": [{"order": 0, "output-action": {"output-node-connector": "5"}}, {"order": 1, "set-queue": {"queue-id": 0}}]}, "order": 0}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 17}, "udp-source-port": 161}, "priority": 100, "table_id": 0}]}`
- V3_sonnet55_native (correct=True): `{"flow-node-inventory:flow": [{"id": "1", "instructions": {"instruction": [{"apply-actions": {"action": [{"order": 0, "set-queue-action": {"queue-id": 0}}, {"order": 1, "output-action": {"output-node-connector": "5"}}]}, "order": 0}]}, "match": {"ethernet-match": {"ethernet-type": {"type": 2048}}, "ip-match": {"ip-protocol": 17}, "udp-destination-port": 161}, "priority": 200, "table_id": 0}]}`

### onos-039 (ONOS)

Intent: Using openflow 2, forward IPv6 traffic (Ethernet type 0x86DD) destined for fe80::1 through port 2.

- gold: `{"flows": [{"deviceId": "of:0000000000000002", "isPermanent": "true", "priority": 100, "selector": {"criteria": [{"ethType": "0x86DD", "type": "ETH_TYPE"}, {"ip": "fe80::1/128", "type": "IPV6_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}]}}]}`
- V1_openai_source (correct=False): `{"flows": [{"deviceId": "of:0000000000000002", "isPermanent": "true", "priority": 105, "selector": {"criteria": [{"ethType": "0x86DD", "type": "ETH_TYPE"}, {"ipv6": "fe80::1/128", "type": "IPV6_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}]}}]}`
- V3_sonnet55_native (correct=True): `{"flows": [{"deviceId": "of:0000000000000002", "isPermanent": "true", "priority": 100, "selector": {"criteria": [{"ethType": "0x86DD", "type": "ETH_TYPE"}, {"ip": "fe80::1/128", "type": "IPV6_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}]}}]}`

### onos-046 (ONOS)

Intent: Prioritize routing SNMP traffic (UDP port 161) to port 5 using queue 0 of switch 4.

- gold: `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 198, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 0, "type": "QUEUE"}, {"port": "5", "type": "OUTPUT"}]}}]}`
- V1_openai_source (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 105, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"port": "5", "type": "OUTPUT"}, {"queueId": 0, "type": "SET_QUEUE"}]}}]}`
- V3_sonnet55_native (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 105, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"protocol": 17, "type": "IP_PROTO"}, {"type": "UDP_DST", "udpPort": 161}]}, "timeout": 0, "treatment": {"instructions": [{"port": "5", "queueId": 0, "type": "QUEUE"}, {"port": "5", "type": "OUTPUT"}]}}]}`

### onos-047 (ONOS)

Intent: Route HTTP traffic originating from 192.168.1.2 on port 1 of switch 4 and destined for 10.0.0.5/32 through port 2, ensuring packets are assigned to queue 0 for low-latency processing and apply VLAN tag 100.

- gold: `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 400, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 6, "type": "IP_PROTO"}, {"ip": "192.168.1.2/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.5/32", "type": "IPV4_DST"}, {"tcpPort": 80, "type": "TCP_DST"}, {"port": 1, "type": "IN_PORT"}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 0, "type": "QUEUE"}, {"subtype": "VLAN_ID", "type": "L2MODIFICATION", "vlanId": 100}, {"port": "2", "type": "OUTPUT"}]}}]}`
- V1_openai_source (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 200, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.1.2/32", "type": "IPV4_SRC"}, {"port": "1", "type": "IN_PORT"}, {"ip": "10.0.0.5/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 80, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}, {"type": "SET_VLAN", "vlanId": 100}, {"queueId": 0, "type": "SET_QUEUE"}]}}]}`
- V3_sonnet55_native (correct=False): `{"flows": [{"deviceId": "of:0000000000000004", "isPermanent": "true", "priority": 105, "selector": {"criteria": [{"port": "1", "type": "IN_PORT"}, {"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.1.2/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.5/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 80, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"subtype": "VLAN_ID", "type": "L2MODIFICATION", "vlanId": 100}, {"queueId": 0, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`

### onos-048 (ONOS)

Intent: In switch 3, create a slice for IoT devices. Route MQTT traffic (TCP port 1883) from 192.168.3.10 to 10.0.0.20/32 via port 2 and assign it to queue 1 for high-priority processing.

- gold: `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 500, "selector": {"criteria": [{"ethType": "0x800", "type": "ETH_TYPE"}, {"protocol": 6, "type": "IP_PROTO"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"queueId": 1, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`
- V1_openai_source (correct=False): `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 200, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "type": "OUTPUT"}, {"queueId": 1, "type": "QUEUE"}]}}]}`
- V3_sonnet55_native (correct=False): `{"flows": [{"deviceId": "of:0000000000000003", "isPermanent": "true", "priority": 100, "selector": {"criteria": [{"ethType": "0x0800", "type": "ETH_TYPE"}, {"ip": "192.168.3.10/32", "type": "IPV4_SRC"}, {"ip": "10.0.0.20/32", "type": "IPV4_DST"}, {"protocol": 6, "type": "IP_PROTO"}, {"tcpPort": 1883, "type": "TCP_DST"}]}, "timeout": 0, "treatment": {"instructions": [{"port": "2", "queueId": 1, "type": "QUEUE"}, {"port": "2", "type": "OUTPUT"}]}}]}`

### ryu-004 (Ryu)

Intent: In switch 4, block all IPv4 traffic from 10.0.0.1 to 10.0.0.4 with a high priority, ensuring the switch operates as a firewall.

- gold: `{"actions": [], "dpid": 4, "match": {"eth_type": 2048, "ipv4_dst": "10.0.0.4", "ipv4_src": "10.0.0.1"}, "priority": 300, "table_id": 0}`
- V1_openai_source (correct=True): `{"actions": [], "dpid": 4, "match": {"eth_type": 2048, "ipv4_dst": "10.0.0.4", "ipv4_src": "10.0.0.1"}, "priority": 200, "table_id": 0}`
- V3_sonnet55_native (correct=True): `{"actions": [], "dpid": 4, "match": {"eth_type": 2048, "ipv4_dst": "10.0.0.4", "ipv4_src": "10.0.0.1"}, "priority": 1000, "table_id": 0}`

### ryu-010 (Ryu)

Intent: In switch 1, route default TCP traffic via interface 1.

- gold: `{"actions": [{"port": 1, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6}, "priority": 50, "table_id": 0}`
- V1_openai_source (correct=True): `{"actions": [{"port": 1, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6}, "priority": 100, "table_id": 0}`
- V3_sonnet55_native (correct=True): `{"actions": [{"port": 1, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6}, "priority": 50, "table_id": 0}`

### ryu-029 (Ryu)

Intent: Direct TCP traffic on port 80 intended for 10.0.0.3 out through port 2, assigning it to queue 0 in node 1.

- gold: `{"actions": [{"queue_id": 0, "type": "SET_QUEUE"}, {"port": 2, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6, "ipv4_dst": "10.0.0.3", "tcp_dst": 80}, "priority": 200, "table_id": 0}`
- V1_openai_source (correct=False): `{"actions": [{"port": 2, "queue_id": 0, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6, "ipv4_dst": "10.0.0.3", "tcp_dst": 80}, "priority": 100, "table_id": 0}`
- V3_sonnet55_native (correct=True): `{"actions": [{"queue_id": 0, "type": "SET_QUEUE"}, {"port": 2, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 6, "ipv4_dst": "10.0.0.3", "tcp_dst": 80}, "priority": 100, "table_id": 0}`

### ryu-034 (Ryu)

Intent: Route TCP traffic entering switch 1 on port 1 and targeted at port 80 through interface 2, placing it in queue 0 for priority handling.

- gold: `{"actions": [{"queue_id": 0, "type": "SET_QUEUE"}, {"port": 2, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "in_port": 1, "ip_proto": 6, "tcp_dst": 80}, "priority": 200, "table_id": 0}`
- V1_openai_source (correct=False): `{"actions": [{"port": 2, "queue": 0, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "in_port": 1, "ip_proto": 6, "tcp_dst": 80}, "priority": 100, "table_id": 0}`
- V3_sonnet55_native (correct=True): `{"actions": [{"queue_id": 0, "type": "SET_QUEUE"}, {"port": 2, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "in_port": 1, "ip_proto": 6, "tcp_dst": 80}, "priority": 100, "table_id": 0}`

### ryu-042 (Ryu)

Intent: Block TCP traffic from 192.168.2.2 destined for 10.0.0.10 on port 443 of node 2 to prevent unauthorized HTTPS access.

- gold: `{"actions": [], "dpid": 2, "match": {"eth_type": 2048, "ip_proto": 6, "ipv4_dst": "10.0.0.10", "ipv4_src": "192.168.2.2", "tcp_dst": 443}, "priority": 300, "table_id": 0}`
- V1_openai_source (correct=True): `{"actions": [], "dpid": 2, "match": {"eth_type": 2048, "ip_proto": 6, "ipv4_dst": "10.0.0.10", "ipv4_src": "192.168.2.2", "tcp_dst": 443}, "priority": 100, "table_id": 0}`
- V3_sonnet55_native (correct=True): `{"actions": [], "dpid": 2, "match": {"eth_type": 2048, "ip_proto": 6, "ipv4_dst": "10.0.0.10", "ipv4_src": "192.168.2.2", "tcp_dst": 443}, "priority": 200, "table_id": 0}`

### ryu-049 (Ryu)

Intent: Using openflow 1, SIP signaling traffic (UDP 5060) coming from 192.168.1.50 (a VoIP server) to 10.0.0.100 (a VoIP client) should be assigned queue 3 for prioritization and forwarded via port 4.

- gold: `{"actions": [{"queue_id": 3, "type": "SET_QUEUE"}, {"port": 4, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 17, "ipv4_dst": "10.0.0.100", "ipv4_src": "192.168.1.50", "udp_dst": 5060}, "priority": 200, "table_id": 0}`
- V1_openai_source (correct=True): `{"actions": [{"queue_id": 3, "type": "SET_QUEUE"}, {"port": 4, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 17, "ipv4_dst": "10.0.0.100", "ipv4_src": "192.168.1.50", "udp_dst": 5060}, "priority": 100, "table_id": 0}`
- V3_sonnet55_native (correct=False): `{"actions": [{"queue_id": 3, "type": "SET_QUEUE"}, {"port": 4, "type": "OUTPUT"}], "dpid": 1, "match": {"eth_type": 2048, "ip_proto": 17, "ipv4_dst": "10.0.0.100", "ipv4_src": "192.168.1.50", "udp_dst": 5060, "udp_src": 5060}, "priority": 100, "table_id": 0}`

