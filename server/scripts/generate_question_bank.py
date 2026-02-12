import argparse
import json
import ipaddress
import os
from datetime import datetime, timezone

LEVELS = ["Beginner", "Intermediate", "Advanced", "Expert"]
TOPICS = [
    "Subnetting",
    "VLANs",
    "Routing protocols such as OSPF, BGP, RIP",
    "Switching and STP",
    "NAT",
    "ACLs",
    "DNS",
    "DHCP",
    "VPN",
    "Network security basics",
    "Wireshark and packet analysis",
    "Troubleshooting",
]

TOPIC_CODES = {
    "Subnetting": "SUBNET",
    "VLANs": "VLAN",
    "Routing protocols such as OSPF, BGP, RIP": "ROUTING",
    "Switching and STP": "STP",
    "NAT": "NAT",
    "ACLs": "ACL",
    "DNS": "DNS",
    "DHCP": "DHCP",
    "VPN": "VPN",
    "Network security basics": "SEC",
    "Wireshark and packet analysis": "WIRESHARK",
    "Troubleshooting": "TROUBLE",
}

COMMON_MISTAKES = {
    "Subnetting": ["Using the network or broadcast address as a host.", "Mixing up /27 and /28 sizes."],
    "VLANs": ["Confusing VLANs with routing protocols.", "Forgetting to allow a VLAN on a trunk."],
    "Routing protocols such as OSPF, BGP, RIP": ["Mixing distance-vector with link-state protocols.", "Forgetting BGP uses TCP."],
    "Switching and STP": ["Assuming STP forwards on all redundant links.", "Ignoring BPDU guard behavior."],
    "NAT": ["Confusing inside local and inside global.", "Assuming PAT is the same as static NAT."],
    "ACLs": ["Forgetting the implicit deny.", "Misusing wildcard masks."],
    "DNS": ["Mixing up A and CNAME records.", "Assuming TTL is a security control."],
    "DHCP": ["Skipping the DORA order.", "Forgetting DHCP relay on routed links."],
    "VPN": ["Confusing tunnel vs transport mode.", "Assuming SSL VPN is always site-to-site."],
    "Network security basics": ["Confusing IDS and IPS.", "Ignoring least privilege."],
    "Wireshark and packet analysis": ["Using display filters as capture filters.", "Missing the SYN/SYN-ACK sequence."],
    "Troubleshooting": ["Jumping to layer 3 before checking layer 1.", "Not isolating DNS vs IP issues."],
}


def now_iso():
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def mcq(topic, level, index, question, choices, correct, explanation, memory_tip):
    choices = list(dict.fromkeys(choices))
    if correct not in choices:
        choices.insert(0, correct)
    if len(choices) != 4:
        while len(choices) < 4:
            choices.append("Not enough data")
        choices = choices[:4]
    return {
        "id": f"{TOPIC_CODES[topic]}-{level[:3].upper()}-{index:02d}",
        "topic": topic,
        "difficulty": level,
        "questionType": "mcq",
        "question": question,
        "choices": choices,
        "correctAnswer": correct,
        "explanation": explanation,
        "gradingRubric": "Select the single best answer.",
        "reinforcementQuestion": question,
        "reinforcementAnswer": correct,
        "memoryTip": memory_tip,
        "commonMistakes": COMMON_MISTAKES.get(topic, []),
    }


def add_mcq(questions, id_offset, topic, level, question, choices, correct, explanation, memory_tip):
    questions.append(
        mcq(
            topic,
            level,
            id_offset + len(questions) + 1,
            question,
            choices,
            correct,
            explanation,
            memory_tip,
        )
    )


def subnet_mask(prefix):
    return str(ipaddress.IPv4Network(f"0.0.0.0/{prefix}").netmask)


def total_addresses(prefix):
    return 2 ** (32 - prefix)


def smallest_prefix_for_hosts(host_need):
    smallest = 32
    for prefix_len in range(32, 0, -1):
        if (2 ** (32 - prefix_len)) - 2 >= host_need:
            smallest = prefix_len
    return smallest


def first_usable(network):
    if network.num_addresses <= 2:
        return str(network.network_address)
    return str(network.network_address + 1)


def last_usable(network):
    if network.num_addresses <= 2:
        return str(network.broadcast_address)
    return str(network.broadcast_address - 1)


def subnet_choices(subnets, correct_index):
    indices = []
    for offset in [0, -1, 1, 2, -2, 3]:
        idx = correct_index + offset
        if 0 <= idx < len(subnets) and idx not in indices:
            indices.append(idx)
        if len(indices) == 4:
            break
    if len(indices) < 4:
        for idx in range(len(subnets)):
            if idx not in indices:
                indices.append(idx)
            if len(indices) == 4:
                break
    return [str(subnets[i].network_address) for i in indices]


def subnetting_questions_v1(level, id_offset):
    profiles = {
        "Beginner": [
            ("192.168.10.33", 26),
            ("10.0.5.14", 24),
        ],
        "Intermediate": [
            ("172.16.18.77", 27),
            ("192.168.50.130", 25),
        ],
        "Advanced": [
            ("10.12.44.9", 22),
            ("172.20.200.199", 23),
        ],
        "Expert": [
            ("192.0.2.201", 29),
            ("198.51.100.17", 30),
        ],
    }

    host_requirements = {
        "Beginner": [50, 20],
        "Intermediate": [100, 30],
        "Advanced": [500, 12],
        "Expert": [1000, 4],
    }

    prefix_counts = {
        "Beginner": [26, 28],
        "Intermediate": [27, 29],
        "Advanced": [23, 30],
        "Expert": [21, 31],
    }

    questions = []
    for variant in range(2):
        ip, prefix = profiles[level][variant]
        interface = ipaddress.ip_interface(f"{ip}/{prefix}")
        network = interface.network
        network_address = str(network.network_address)
        broadcast_address = str(network.broadcast_address)
        hosts = list(network.hosts())
        host_range = f"{hosts[0]} - {hosts[-1]}" if hosts else "No usable hosts"
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"What is the network address for {ip}/{prefix}?",
            [
                network_address,
                broadcast_address,
                str(hosts[0]) if hosts else "0.0.0.0",
                str(hosts[-1]) if hosts else "0.0.0.0",
            ],
            network_address,
            "The network address is the first address in the subnet.",
            "Network address is the subnet's starting point.",
        )
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"What is the broadcast address for {ip}/{prefix}?",
            [
                broadcast_address,
                network_address,
                str(hosts[0]) if hosts else "0.0.0.0",
                str(hosts[-1]) if hosts else "0.0.0.0",
            ],
            broadcast_address,
            "The broadcast address is the last address in the subnet.",
            "Broadcast = last address in the subnet.",
        )
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"What is the usable host range for {ip}/{prefix}?",
            [
                host_range,
                f"{network_address} - {broadcast_address}",
                f"{hosts[0]} - {broadcast_address}" if hosts else "No usable hosts",
                f"{network_address} - {hosts[-1]}" if hosts else "No usable hosts",
            ],
            host_range,
            "Usable hosts exclude the network and broadcast addresses.",
            "Usable hosts are between network and broadcast.",
        )
        host_need = host_requirements[level][variant]
        smallest_prefix = smallest_prefix_for_hosts(host_need)
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"What is the smallest prefix length that supports at least {host_need} usable hosts?",
            [
                f"/{smallest_prefix}",
                f"/{smallest_prefix + 1}",
                f"/{smallest_prefix - 1}",
                "/30",
            ],
            f"/{smallest_prefix}",
            "Choose the smallest subnet that provides enough usable hosts.",
            "Hosts = 2^(32-prefix) - 2.",
        )
        prefix_len = prefix_counts[level][variant]
        usable_hosts = (2 ** (32 - prefix_len)) - 2
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"How many usable hosts are available in a /{prefix_len} subnet?",
            [
                str(usable_hosts),
                str(usable_hosts + 2),
                str(usable_hosts - 2 if usable_hosts > 2 else usable_hosts),
                str(2 ** (32 - prefix_len)),
            ],
            str(usable_hosts),
            "Usable hosts are total addresses minus network and broadcast.",
            "Usable = 2^(32-prefix) - 2.",
        )
    return questions


def subnetting_questions_v2(level, id_offset):
    profiles = {
        "Beginner": [
            {
                "mask_prefix": 25,
                "total_prefix": 27,
                "base": "192.168.40.0/24",
                "sub_prefix": 26,
                "host_ip": "192.168.40.70",
                "host_need": 60,
            },
            {
                "mask_prefix": 28,
                "total_prefix": 28,
                "base": "192.168.50.0/24",
                "sub_prefix": 27,
                "host_ip": "192.168.50.129",
                "host_need": 14,
            },
        ],
        "Intermediate": [
            {
                "mask_prefix": 26,
                "total_prefix": 26,
                "base": "172.16.80.0/24",
                "sub_prefix": 27,
                "host_ip": "172.16.80.200",
                "host_need": 110,
            },
            {
                "mask_prefix": 27,
                "total_prefix": 29,
                "base": "10.10.20.0/24",
                "sub_prefix": 28,
                "host_ip": "10.10.20.35",
                "host_need": 28,
            },
        ],
        "Advanced": [
            {
                "mask_prefix": 23,
                "total_prefix": 23,
                "base": "10.5.0.0/22",
                "sub_prefix": 24,
                "host_ip": "10.5.2.45",
                "host_need": 700,
            },
            {
                "mask_prefix": 24,
                "total_prefix": 25,
                "base": "172.20.40.0/23",
                "sub_prefix": 25,
                "host_ip": "172.20.41.10",
                "host_need": 120,
            },
        ],
        "Expert": [
            {
                "mask_prefix": 27,
                "total_prefix": 30,
                "base": "192.0.2.0/24",
                "sub_prefix": 28,
                "host_ip": "192.0.2.237",
                "host_need": 6,
            },
            {
                "mask_prefix": 25,
                "total_prefix": 26,
                "base": "198.51.100.0/24",
                "sub_prefix": 29,
                "host_ip": "198.51.100.18",
                "host_need": 2000,
            },
        ],
    }

    questions = []
    for profile in profiles[level]:
        mask_prefix = profile["mask_prefix"]
        total_prefix = profile["total_prefix"]
        base = profile["base"]
        sub_prefix = profile["sub_prefix"]
        host_ip = profile["host_ip"]
        host_need = profile["host_need"]

        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"What is the subnet mask for /{mask_prefix}?",
            [
                subnet_mask(mask_prefix),
                subnet_mask(max(mask_prefix - 1, 1)),
                subnet_mask(min(mask_prefix + 1, 30)),
                subnet_mask(24 if mask_prefix != 24 else 26),
            ],
            subnet_mask(mask_prefix),
            "Subnet masks convert the prefix length into dotted-decimal form.",
            "Prefix length maps directly to the subnet mask.",
        )

        total = total_addresses(total_prefix)
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"How many total addresses are in a /{total_prefix} subnet?",
            [
                str(total),
                str(total * 2),
                str(max(total // 2, 1)),
                str(max(total - 2, 0)),
            ],
            str(total),
            "Total addresses include network and broadcast.",
            "Total addresses = 2^(32-prefix).",
        )

        base_net = ipaddress.ip_network(base)
        subnets = list(base_net.subnets(new_prefix=sub_prefix))
        host = ipaddress.ip_address(host_ip)
        correct_index = 0
        for idx, net in enumerate(subnets):
            if host in net:
                correct_index = idx
                break
        host_subnet = subnets[correct_index]

        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"Which subnet contains host {host_ip} when {base} is subnetted to /{sub_prefix}?",
            subnet_choices(subnets, correct_index),
            str(host_subnet.network_address),
            "Find the subnet range that includes the host IP.",
            "Hosts belong to the subnet whose range contains the IP.",
        )

        valid_host = first_usable(host_subnet)
        network_addr = str(host_subnet.network_address)
        broadcast_addr = str(host_subnet.broadcast_address)
        outside_ip = None
        try:
            outside_ip = str(host_subnet.broadcast_address + 1)
        except ValueError:
            outside_ip = str(host_subnet.network_address - 1)
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"Which IP is a valid host in subnet {host_subnet}?",
            [valid_host, network_addr, broadcast_addr, outside_ip],
            valid_host,
            "Usable hosts exclude the network and broadcast addresses.",
            "Valid hosts are between network and broadcast.",
        )

        smallest_prefix = smallest_prefix_for_hosts(host_need)
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"What is the smallest prefix length that supports at least {host_need} usable hosts?",
            [
                f"/{smallest_prefix}",
                f"/{smallest_prefix + 1}",
                f"/{smallest_prefix - 1}",
                "/30",
            ],
            f"/{smallest_prefix}",
            "Pick the smallest subnet that still meets the host requirement.",
            "Usable hosts = 2^(32-prefix) - 2.",
        )

    return questions


def vlan_questions_v1(level, id_offset):
    vlan_ids = {
        "Beginner": [(10, 20), (30, 40)],
        "Intermediate": [(50, 60), (70, 80)],
        "Advanced": [(100, 110), (120, 130)],
        "Expert": [(200, 210), (220, 230)],
    }
    questions = []
    for variant in range(2):
        access_vlan, native_vlan = vlan_ids[level][variant]
        add_mcq(
            questions,
            id_offset,
            "VLANs",
            level,
            "Which statement best describes a VLAN?",
            [
                "A logical Layer 2 broadcast domain",
                "A Layer 3 routing protocol",
                "A WAN encapsulation method",
                "A firewall policy",
            ],
            "A logical Layer 2 broadcast domain",
            "VLANs segment broadcast domains at Layer 2.",
            "VLAN = logical Layer 2 segmentation.",
        )
        add_mcq(
            questions,
            id_offset,
            "VLANs",
            level,
            "On an 802.1Q trunk, which frames are typically untagged?",
            [
                "Frames in the native VLAN",
                "Frames in all VLANs",
                "Only voice VLAN frames",
                "Only management VLAN frames",
            ],
            "Frames in the native VLAN",
            "Native VLAN traffic is sent untagged on 802.1Q trunks.",
            "Native VLAN = untagged on 802.1Q.",
        )
        add_mcq(
            questions,
            id_offset,
            "VLANs",
            level,
            f"Which configuration enables inter-VLAN routing for VLAN {access_vlan}?",
            [
                "A Layer 3 SVI on a multilayer switch",
                "An access port in VLAN 1",
                "Disabling spanning tree",
                "A trunk without IP routing",
            ],
            "A Layer 3 SVI on a multilayer switch",
            "SVIs provide Layer 3 gateways for VLANs.",
            "Use an SVI or router-on-a-stick for inter-VLAN routing.",
        )
        add_mcq(
            questions,
            id_offset,
            "VLANs",
            level,
            f"If VLAN {access_vlan} is missing from a trunk allowed list, what happens?",
            [
                f"Traffic for VLAN {access_vlan} is dropped on that trunk",
                f"VLAN {access_vlan} becomes the native VLAN",
                "The trunk converts to an access port",
                "Spanning tree disables all ports",
            ],
            f"Traffic for VLAN {access_vlan} is dropped on that trunk",
            "Only VLANs in the allowed list are forwarded on a trunk.",
            "Allowed list controls which VLANs traverse the trunk.",
        )
        add_mcq(
            questions,
            id_offset,
            "VLANs",
            level,
            f"Which VLAN is typically used for untagged traffic on a trunk when native VLAN is {native_vlan}?",
            [
                f"VLAN {native_vlan}",
                f"VLAN {access_vlan}",
                "VLAN 1 always",
                "None; all frames are tagged",
            ],
            f"VLAN {native_vlan}",
            "The configured native VLAN carries untagged traffic.",
            "Native VLAN carries untagged frames.",
        )
    return questions


def vlan_questions_v2(level, id_offset):
    base_by_level = {"Beginner": 10, "Intermediate": 50, "Advanced": 100, "Expert": 200}
    native_by_level = {"Beginner": 99, "Intermediate": 100, "Advanced": 900, "Expert": 999}
    voice_by_level = {"Beginner": 150, "Intermediate": 160, "Advanced": 170, "Expert": 180}

    base = base_by_level[level]
    native = native_by_level[level]
    voice = voice_by_level[level]

    profiles = [
        {"access": base, "native": native, "voice": voice},
        {"access": base + 10, "native": native, "voice": voice + 10},
    ]

    questions = []
    for profile in profiles:
        access_vlan = profile["access"]
        native_vlan = profile["native"]
        voice_vlan = profile["voice"]

        add_mcq(
            questions,
            id_offset,
            "VLANs",
            level,
            "Which VLAN ID range is valid in 802.1Q (excluding reserved IDs 0 and 4095)?",
            ["1-4094", "0-4095", "1-1005", "1006-4096"],
            "1-4094",
            "802.1Q supports VLAN IDs 1 through 4094.",
            "Valid VLAN IDs are 1-4094.",
        )
        add_mcq(
            questions,
            id_offset,
            "VLANs",
            level,
            f"An access port assigned to VLAN {access_vlan} will:",
            [
                "Carry traffic for a single VLAN and send frames untagged",
                "Carry all VLANs and tag frames",
                "Drop untagged frames",
                "Act as a routed port",
            ],
            "Carry traffic for a single VLAN and send frames untagged",
            "Access ports belong to one VLAN and send untagged frames.",
            "Access ports = single VLAN, untagged frames.",
        )
        add_mcq(
            questions,
            id_offset,
            "VLANs",
            level,
            f"Why configure a voice VLAN (e.g., VLAN {voice_vlan}) on an access port?",
            [
                "Separate voice traffic and enable QoS prioritization",
                "Disable STP on the port",
                "Encrypt all voice traffic",
                "Allow multiple native VLANs",
            ],
            "Separate voice traffic and enable QoS prioritization",
            "Voice VLANs separate voice traffic and apply QoS policies.",
            "Voice VLANs isolate and prioritize voice traffic.",
        )
        add_mcq(
            questions,
            id_offset,
            "VLANs",
            level,
            f"A native VLAN mismatch on a trunk (native VLAN {native_vlan} on one side, different on the other) most likely causes:",
            [
                "Untagged traffic to land in different VLANs on each side",
                "The trunk to convert to an access port",
                "All tagged traffic to be dropped",
                "STP to disable all trunk ports",
            ],
            "Untagged traffic to land in different VLANs on each side",
            "Native VLAN mismatches misclassify untagged frames across the trunk.",
            "Mismatch = untagged traffic mapped to different VLANs.",
        )
        add_mcq(
            questions,
            id_offset,
            "VLANs",
            level,
            "Which standard adds VLAN tags to Ethernet frames on trunk links?",
            ["IEEE 802.1Q", "IEEE 802.3ad", "IEEE 802.11ax", "IEEE 802.1X"],
            "IEEE 802.1Q",
            "802.1Q inserts a VLAN tag into Ethernet frames on trunks.",
            "802.1Q is the VLAN tagging standard.",
        )
    return questions


def routing_questions_v1(level, id_offset):
    questions = []
    for _ in range(2):
        add_mcq(
            questions,
            id_offset,
            "Routing protocols such as OSPF, BGP, RIP",
            level,
            "Which routing protocol is link-state?",
            ["OSPF", "RIP", "EIGRP", "BGP"],
            "OSPF",
            "OSPF builds a link-state database and runs SPF.",
            "OSPF = link-state protocol.",
        )
        add_mcq(
            questions,
            id_offset,
            "Routing protocols such as OSPF, BGP, RIP",
            level,
            "BGP uses which transport protocol and port?",
            ["TCP 179", "UDP 179", "TCP 520", "UDP 520"],
            "TCP 179",
            "BGP sessions are established over TCP port 179.",
            "BGP rides on TCP 179.",
        )
        add_mcq(
            questions,
            id_offset,
            "Routing protocols such as OSPF, BGP, RIP",
            level,
            "What is the maximum hop count for RIP?",
            ["15", "16", "255", "Unlimited"],
            "15",
            "RIP considers 16 hops unreachable.",
            "RIP max hop count is 15.",
        )
        add_mcq(
            questions,
            id_offset,
            "Routing protocols such as OSPF, BGP, RIP",
            level,
            "Which statement about OSPF area 0 is correct?",
            [
                "Area 0 is the backbone area",
                "Area 0 is used only for EIGRP redistribution",
                "Area 0 replaces static routes",
                "Area 0 disables SPF",
            ],
            "Area 0 is the backbone area",
            "OSPF requires a backbone area for inter-area routing.",
            "OSPF backbone = area 0.",
        )
        add_mcq(
            questions,
            id_offset,
            "Routing protocols such as OSPF, BGP, RIP",
            level,
            "Which BGP attribute is commonly used to prefer one outbound path over another?",
            ["Local Preference", "AS_PATH length", "MED", "Origin code"],
            "Local Preference",
            "Local Preference is evaluated within an AS to select outbound paths.",
            "BGP local preference controls outbound path choice.",
        )
    return questions


def routing_questions_v2(level, id_offset):
    questions = []
    add_mcq(
        questions,
        id_offset,
        "Routing protocols such as OSPF, BGP, RIP",
        level,
        "Which metric does OSPF use to select the best path?",
        ["Cost (based on bandwidth)", "Hop count", "AS_PATH length", "Composite vector"],
        "Cost (based on bandwidth)",
        "OSPF calculates cost primarily from interface bandwidth.",
        "OSPF chooses the lowest cost path.",
    )
    add_mcq(
        questions,
        id_offset,
        "Routing protocols such as OSPF, BGP, RIP",
        level,
        "Which BGP attribute helps prevent routing loops between autonomous systems?",
        ["AS_PATH", "Local Preference", "MED", "Origin"],
        "AS_PATH",
        "AS_PATH shows the sequence of ASes a route has traversed.",
        "AS_PATH prevents BGP loops.",
    )
    add_mcq(
        questions,
        id_offset,
        "Routing protocols such as OSPF, BGP, RIP",
        level,
        "RIP is categorized as which type of routing protocol?",
        ["Distance-vector", "Link-state", "Path-vector", "Flooding-based"],
        "Distance-vector",
        "RIP exchanges routes based on hop count distance vectors.",
        "RIP = distance-vector.",
    )
    add_mcq(
        questions,
        id_offset,
        "Routing protocols such as OSPF, BGP, RIP",
        level,
        "BGP is categorized as which type of routing protocol?",
        ["Path-vector", "Link-state", "Distance-vector", "Flooding-based"],
        "Path-vector",
        "BGP advertises paths (AS_PATH) rather than full link state.",
        "BGP = path-vector.",
    )
    add_mcq(
        questions,
        id_offset,
        "Routing protocols such as OSPF, BGP, RIP",
        level,
        "OSPF uses which IP protocol number?",
        ["89", "6", "17", "47"],
        "89",
        "OSPF runs directly over IP protocol 89.",
        "OSPF uses IP protocol 89.",
    )
    add_mcq(
        questions,
        id_offset,
        "Routing protocols such as OSPF, BGP, RIP",
        level,
        "Which multicast address is used by OSPF AllSPFRouters?",
        ["224.0.0.5", "224.0.0.6", "224.0.0.9", "224.0.1.1"],
        "224.0.0.5",
        "OSPF uses 224.0.0.5 for all OSPF routers.",
        "AllSPFRouters = 224.0.0.5.",
    )
    add_mcq(
        questions,
        id_offset,
        "Routing protocols such as OSPF, BGP, RIP",
        level,
        "Which routing protocol establishes neighbor relationships over TCP?",
        ["BGP", "OSPF", "RIP", "EIGRP"],
        "BGP",
        "BGP uses TCP to establish and maintain sessions.",
        "BGP neighbors use TCP.",
    )
    add_mcq(
        questions,
        id_offset,
        "Routing protocols such as OSPF, BGP, RIP",
        level,
        "Which mechanism helps prevent loops in distance-vector protocols like RIP?",
        ["Split horizon", "DR/BDR election", "LSA flooding", "Route reflection"],
        "Split horizon",
        "Split horizon stops a route from being advertised back out the interface it came in on.",
        "Split horizon helps avoid loops.",
    )
    add_mcq(
        questions,
        id_offset,
        "Routing protocols such as OSPF, BGP, RIP",
        level,
        "Which settings must match for OSPF neighbors to become fully adjacent?",
        [
            "Area ID and hello/dead timers",
            "Router ID and hostname",
            "AS number and MED",
            "MTU and VLAN ID only",
        ],
        "Area ID and hello/dead timers",
        "OSPF neighbors must agree on key parameters such as area and timers.",
        "Match area and timers for OSPF adjacency.",
    )
    add_mcq(
        questions,
        id_offset,
        "Routing protocols such as OSPF, BGP, RIP",
        level,
        "Which BGP attribute is commonly used to influence inbound traffic from a neighboring AS?",
        ["MED", "Local Preference", "Next Hop", "Origin"],
        "MED",
        "MED suggests a preferred inbound path to neighboring ASes.",
        "MED can influence inbound path selection.",
    )
    return questions


def stp_questions_v1(level, id_offset):
    questions = []
    for _ in range(2):
        add_mcq(
            questions,
            id_offset,
            "Switching and STP",
            level,
            "How does STP choose the root bridge?",
            [
                "Lowest bridge ID (priority + MAC)",
                "Highest port speed",
                "Lowest VLAN ID",
                "Highest MAC address",
            ],
            "Lowest bridge ID (priority + MAC)",
            "STP elects the switch with the lowest bridge ID as root.",
            "Root bridge = lowest bridge ID.",
        )
        add_mcq(
            questions,
            id_offset,
            "Switching and STP",
            level,
            "What is the purpose of PortFast?",
            [
                "Immediately transition an access port to forwarding",
                "Elect a new root bridge",
                "Block all BPDUs",
                "Increase path cost",
            ],
            "Immediately transition an access port to forwarding",
            "PortFast speeds up access ports connected to end devices.",
            "PortFast is for edge ports only.",
        )
        add_mcq(
            questions,
            id_offset,
            "Switching and STP",
            level,
            "What does BPDU Guard do when it receives a BPDU on an edge port?",
            [
                "Err-disables the port",
                "Elects a new root bridge",
                "Enables trunking",
                "Increases STP timers",
            ],
            "Err-disables the port",
            "BPDU Guard shuts down edge ports that receive BPDUs.",
            "BPDU Guard protects edge ports.",
        )
        add_mcq(
            questions,
            id_offset,
            "Switching and STP",
            level,
            "Why does STP block some ports in a switched network?",
            [
                "To prevent Layer 2 loops",
                "To enforce VLAN membership",
                "To increase bandwidth",
                "To enable routing",
            ],
            "To prevent Layer 2 loops",
            "STP blocks redundant paths to prevent loops.",
            "STP stops loops by blocking redundant links.",
        )
        add_mcq(
            questions,
            id_offset,
            "Switching and STP",
            level,
            "Which RSTP port state immediately forwards frames?",
            ["Forwarding", "Blocking", "Learning", "Discarding"],
            "Forwarding",
            "RSTP forwards user traffic only in the forwarding state.",
            "Forwarding state carries user traffic.",
        )
    return questions


def stp_questions_v2(level, id_offset):
    questions = []
    add_mcq(
        questions,
        id_offset,
        "Switching and STP",
        level,
        "What is the role of a root port on a non-root switch?",
        [
            "Port with the lowest path cost to the root bridge",
            "Port with the highest port speed",
            "Port that blocks all BPDUs",
            "Port used only for trunking",
        ],
        "Port with the lowest path cost to the root bridge",
        "Root ports provide the best path to the root bridge.",
        "Root port = lowest cost path to root.",
    )
    add_mcq(
        questions,
        id_offset,
        "Switching and STP",
        level,
        "What is a designated port in STP?",
        [
            "The port that forwards on a segment with the lowest path cost",
            "The port that always blocks",
            "The port that connects to an end device",
            "The port that is administratively down",
        ],
        "The port that forwards on a segment with the lowest path cost",
        "Designated ports forward traffic for each LAN segment.",
        "Designated ports forward for their segment.",
    )
    add_mcq(
        questions,
        id_offset,
        "Switching and STP",
        level,
        "How does STP determine path cost?",
        [
            "Based on link bandwidth (lower cost is better)",
            "Based on port number only",
            "Based on MAC address only",
            "Based on VLAN ID",
        ],
        "Based on link bandwidth (lower cost is better)",
        "STP assigns lower costs to faster links.",
        "Lower cost is preferred; cost is based on bandwidth.",
    )
    add_mcq(
        questions,
        id_offset,
        "Switching and STP",
        level,
        "What does Root Guard do?",
        [
            "Prevents a port from becoming a root port",
            "Automatically enables PortFast",
            "Blocks all BPDUs on a port",
            "Elects a new root bridge",
        ],
        "Prevents a port from becoming a root port",
        "Root Guard keeps the current root by blocking superior BPDUs.",
        "Root Guard stops ports from becoming root ports.",
    )
    add_mcq(
        questions,
        id_offset,
        "Switching and STP",
        level,
        "What does Loop Guard prevent?",
        [
            "Alternate ports from becoming forwarding when BPDUs stop",
            "Root bridges from being elected",
            "Access ports from forwarding",
            "MAC table aging",
        ],
        "Alternate ports from becoming forwarding when BPDUs stop",
        "Loop Guard prevents loops caused by missing BPDUs.",
        "Loop Guard protects against unidirectional link failures.",
    )
    add_mcq(
        questions,
        id_offset,
        "Switching and STP",
        level,
        "In RSTP, which port role provides an alternate path to the root?",
        ["Alternate", "Designated", "Root", "Disabled"],
        "Alternate",
        "Alternate ports offer a backup path to the root bridge.",
        "Alternate ports are backup root paths.",
    )
    add_mcq(
        questions,
        id_offset,
        "Switching and STP",
        level,
        "If two switches have the same STP priority, how is the root bridge chosen?",
        [
            "Lowest MAC address wins",
            "Highest MAC address wins",
            "Highest port speed wins",
            "Lowest VLAN ID wins",
        ],
        "Lowest MAC address wins",
        "When priorities tie, the lowest MAC address becomes root.",
        "Tie-breaker = lowest MAC address.",
    )
    add_mcq(
        questions,
        id_offset,
        "Switching and STP",
        level,
        "What is the default STP hello time?",
        ["2 seconds", "5 seconds", "10 seconds", "30 seconds"],
        "2 seconds",
        "STP hellos are sent every 2 seconds by default.",
        "Default hello time is 2 seconds.",
    )
    add_mcq(
        questions,
        id_offset,
        "Switching and STP",
        level,
        "What happens when Root Guard receives a superior BPDU on a protected port?",
        [
            "The port goes into root-inconsistent (blocking) state",
            "The switch becomes the new root bridge",
            "The port immediately forwards all traffic",
            "The port is permanently disabled",
        ],
        "The port goes into root-inconsistent (blocking) state",
        "Root Guard blocks the port to prevent a new root election.",
        "Root Guard blocks the port on superior BPDUs.",
    )
    add_mcq(
        questions,
        id_offset,
        "Switching and STP",
        level,
        "What does BPDU Filter do when enabled on a port?",
        [
            "Suppresses sending and receiving BPDUs on that port",
            "Encrypts BPDUs before sending",
            "Elects a new root bridge",
            "Raises STP path cost",
        ],
        "Suppresses sending and receiving BPDUs on that port",
        "BPDU Filter effectively disables STP on the port.",
        "BPDU Filter suppresses BPDUs (use cautiously).",
    )
    return questions


def nat_questions_v1(level, id_offset):
    questions = []
    for _ in range(2):
        add_mcq(
            questions,
            id_offset,
            "NAT",
            level,
            "Which NAT type maps one private address to one public address permanently?",
            ["Static NAT", "Dynamic NAT", "PAT", "NAT66"],
            "Static NAT",
            "Static NAT creates a one-to-one mapping.",
            "Static NAT = fixed 1:1 mapping.",
        )
        add_mcq(
            questions,
            id_offset,
            "NAT",
            level,
            "What is NAT overload commonly called?",
            ["PAT", "Static NAT", "Destination NAT", "NAT64"],
            "PAT",
            "PAT allows many hosts to share one public IP using ports.",
            "NAT overload = PAT.",
        )
        add_mcq(
            questions,
            id_offset,
            "NAT",
            level,
            "Which address is the inside local in a NAT scenario?",
            [
                "The private IP inside the network",
                "The public IP on the Internet",
                "The ISP router IP",
                "The DNS server IP",
            ],
            "The private IP inside the network",
            "Inside local refers to the original private address.",
            "Inside local = private address.",
        )
        add_mcq(
            questions,
            id_offset,
            "NAT",
            level,
            "What happens to outbound traffic when PAT is enabled?",
            [
                "Multiple inside hosts share one public IP with unique ports",
                "Each inside host gets a unique public IP",
                "Traffic bypasses NAT",
                "Only inbound traffic is translated",
            ],
            "Multiple inside hosts share one public IP with unique ports",
            "PAT multiplexes many sessions on one public IP.",
            "PAT uses ports to share one public IP.",
        )
        add_mcq(
            questions,
            id_offset,
            "NAT",
            level,
            "Which NAT term describes the translated public address of an internal host?",
            ["Inside global", "Inside local", "Outside local", "Outside global"],
            "Inside global",
            "Inside global is the public address representing an inside host.",
            "Inside global = public translated IP.",
        )
    return questions


def nat_questions_v2(level, id_offset):
    questions = []
    add_mcq(
        questions,
        id_offset,
        "NAT",
        level,
        "Which NAT term refers to the public IP address of an external host?",
        ["Outside global", "Outside local", "Inside local", "Inside global"],
        "Outside global",
        "Outside global is the real public address of the outside host.",
        "Outside global = public outside host address.",
    )
    add_mcq(
        questions,
        id_offset,
        "NAT",
        level,
        "Which NAT term describes the outside host address as seen from inside the network?",
        ["Outside local", "Outside global", "Inside local", "Inside global"],
        "Outside local",
        "Outside local is how the inside network views the outside host.",
        "Outside local = outside host as seen internally.",
    )
    add_mcq(
        questions,
        id_offset,
        "NAT",
        level,
        "What does Source NAT (SNAT) change on outbound traffic?",
        ["The source IP address", "The destination IP address", "The TCP window size", "The VLAN tag"],
        "The source IP address",
        "SNAT translates the source IP of outbound packets.",
        "SNAT changes the source address on outbound traffic.",
    )
    add_mcq(
        questions,
        id_offset,
        "NAT",
        level,
        "What does Destination NAT (DNAT) change on inbound traffic?",
        ["The destination IP address", "The source IP address", "The TTL", "The subnet mask"],
        "The destination IP address",
        "DNAT translates the destination IP of inbound packets.",
        "DNAT changes the destination address.",
    )
    add_mcq(
        questions,
        id_offset,
        "NAT",
        level,
        "Which NAT type uses a pool of public IPs for many inside hosts (one-to-one while in use)?",
        ["Dynamic NAT", "Static NAT", "PAT", "NAT64"],
        "Dynamic NAT",
        "Dynamic NAT assigns addresses from a pool as needed.",
        "Dynamic NAT uses a public IP pool.",
    )
    add_mcq(
        questions,
        id_offset,
        "NAT",
        level,
        "NAT64 is used to translate:",
        ["IPv6 to IPv4", "IPv4 to IPv6", "IPv4 to IPv4", "IPv6 to IPv6"],
        "IPv6 to IPv4",
        "NAT64 enables IPv6-only clients to reach IPv4 resources.",
        "NAT64 = IPv6 to IPv4 translation.",
    )
    add_mcq(
        questions,
        id_offset,
        "NAT",
        level,
        "NAT46 is used to translate:",
        ["IPv4 to IPv6", "IPv6 to IPv4", "IPv4 to IPv4", "IPv6 to IPv6"],
        "IPv4 to IPv6",
        "NAT46 enables IPv4 resources to reach IPv6 networks.",
        "NAT46 = IPv4 to IPv6 translation.",
    )
    add_mcq(
        questions,
        id_offset,
        "NAT",
        level,
        "What is port forwarding?",
        [
            "Mapping a public port to an internal host and port",
            "Encrypting traffic between routers",
            "Disabling NAT on all interfaces",
            "Routing traffic based on VLAN tags",
        ],
        "Mapping a public port to an internal host and port",
        "Port forwarding maps a specific port to an internal service.",
        "Port forwarding maps a public port to an internal service.",
    )
    add_mcq(
        questions,
        id_offset,
        "NAT",
        level,
        "Why is static NAT commonly used for internal servers?",
        [
            "It provides a consistent public address for inbound access",
            "It randomizes public addresses per session",
            "It blocks all inbound traffic",
            "It only works for IPv6",
        ],
        "It provides a consistent public address for inbound access",
        "Static NAT maps a fixed public IP to a server for inbound access.",
        "Static NAT provides a stable public IP for servers.",
    )
    add_mcq(
        questions,
        id_offset,
        "NAT",
        level,
        "What is the main benefit of PAT (NAT overload)?",
        [
            "Many inside hosts share one public IP using ports",
            "Each host gets a unique public IP",
            "It disables NAT for trusted hosts",
            "It converts IPv4 to IPv6",
        ],
        "Many inside hosts share one public IP using ports",
        "PAT conserves public IPs by multiplexing sessions with ports.",
        "PAT allows many-to-one using ports.",
    )
    return questions


def acl_questions_v1(level, id_offset):
    questions = []
    for variant in range(2):
        add_mcq(
            questions,
            id_offset,
            "ACLs",
            level,
            "What happens if no ACL rule matches a packet?",
            [
                "It is implicitly denied",
                "It is implicitly permitted",
                "It is logged and forwarded",
                "It is redirected",
            ],
            "It is implicitly denied",
            "ACLs end with an implicit deny.",
            "ACLs have an implicit deny at the end.",
        )
        add_mcq(
            questions,
            id_offset,
            "ACLs",
            level,
            "In what order are ACL entries processed?",
            [
                "Top-down, first match wins",
                "Bottom-up",
                "Random order",
                "By longest prefix",
            ],
            "Top-down, first match wins",
            "ACLs are evaluated sequentially from top to bottom.",
            "ACLs are processed top-down.",
        )
        add_mcq(
            questions,
            id_offset,
            "ACLs",
            level,
            "What does a standard ACL match?",
            ["Source IP only", "Destination IP only", "Ports only", "MAC address"],
            "Source IP only",
            "Standard ACLs filter based on source IP.",
            "Standard ACL = source IP.",
        )
        wildcard = "0.0.0.255" if variant == 0 else "0.0.0.15"
        mask_answer = "/24" if variant == 0 else "/28"
        add_mcq(
            questions,
            id_offset,
            "ACLs",
            level,
            f"A wildcard mask of {wildcard} corresponds to which subnet size?",
            [mask_answer, "/30", "/27", "/25"],
            mask_answer,
            "Wildcard masks are the inverse of subnet masks.",
            "Wildcard = inverse of subnet mask.",
        )
        add_mcq(
            questions,
            id_offset,
            "ACLs",
            level,
            "Which entry should be placed first in an ACL to block a specific host?",
            [
                "Deny host statement",
                "Permit any",
                "Deny any",
                "Permit host statement",
            ],
            "Deny host statement",
            "Specific denies should appear before broader permits.",
            "Specific rules go before broad rules.",
        )
    return questions


def acl_questions_v2(level, id_offset):
    questions = []
    add_mcq(
        questions,
        id_offset,
        "ACLs",
        level,
        "Which ACL type can match protocols and TCP/UDP ports?",
        ["Extended ACL", "Standard ACL", "MAC ACL only", "VLAN ACL only"],
        "Extended ACL",
        "Extended ACLs can filter by protocol, IP, and port.",
        "Use extended ACLs for port filtering.",
    )
    add_mcq(
        questions,
        id_offset,
        "ACLs",
        level,
        "Where should extended ACLs generally be placed?",
        ["Close to the source", "Close to the destination", "Only on core switches", "Only on access ports"],
        "Close to the source",
        "Place extended ACLs near the source to stop unwanted traffic early.",
        "Extended ACLs go near the source.",
    )
    add_mcq(
        questions,
        id_offset,
        "ACLs",
        level,
        "Where should standard ACLs generally be placed?",
        ["Close to the destination", "Close to the source", "Only on WAN links", "Only on trunks"],
        "Close to the destination",
        "Standard ACLs filter only by source IP, so place them near the destination.",
        "Standard ACLs go near the destination.",
    )
    add_mcq(
        questions,
        id_offset,
        "ACLs",
        level,
        "What does a wildcard mask of 0.0.0.0 mean in an ACL?",
        ["Match this exact IP address", "Match any IP address", "Match any subnet", "Match only broadcasts"],
        "Match this exact IP address",
        "A wildcard of 0.0.0.0 requires all bits to match exactly.",
        "0.0.0.0 wildcard = exact match.",
    )
    add_mcq(
        questions,
        id_offset,
        "ACLs",
        level,
        "What does a wildcard mask of 255.255.255.255 mean in an ACL?",
        ["Match any IP address", "Match only one IP address", "Match only the network address", "Match only host bits"],
        "Match any IP address",
        "All 1s in the wildcard mask ignore all bits.",
        "255.255.255.255 wildcard = any.",
    )
    add_mcq(
        questions,
        id_offset,
        "ACLs",
        level,
        "Which wildcard mask matches the 10.1.0.0/16 network?",
        ["0.0.255.255", "0.0.0.255", "0.0.15.255", "0.255.255.255"],
        "0.0.255.255",
        "Wildcard masks are the inverse of subnet masks.",
        "/16 subnet mask 255.255.0.0 -> wildcard 0.0.255.255.",
    )
    add_mcq(
        questions,
        id_offset,
        "ACLs",
        level,
        "What does the ACL entry `deny tcp any any eq 23` block?",
        ["Telnet (TCP 23)", "SSH (TCP 22)", "HTTP (TCP 80)", "DNS (UDP 53)"],
        "Telnet (TCP 23)",
        "TCP port 23 is Telnet.",
        "TCP 23 = Telnet.",
    )
    add_mcq(
        questions,
        id_offset,
        "ACLs",
        level,
        "Which ACL statement permits HTTPS traffic to server 10.1.1.10 from any source?",
        [
            "permit tcp any host 10.1.1.10 eq 443",
            "permit ip any host 10.1.1.10",
            "permit tcp host 10.1.1.10 any eq 443",
            "permit udp any host 10.1.1.10 eq 443",
        ],
        "permit tcp any host 10.1.1.10 eq 443",
        "HTTPS uses TCP port 443 toward the server.",
        "Allow TCP 443 to the server.",
    )
    add_mcq(
        questions,
        id_offset,
        "ACLs",
        level,
        "What is the purpose of a `remark` line in an ACL?",
        ["Add a comment", "Permit all traffic", "Log packets", "Change ACL order"],
        "Add a comment",
        "ACL remarks are comments for documentation.",
        "Remark lines are comments.",
    )
    add_mcq(
        questions,
        id_offset,
        "ACLs",
        level,
        "What must be done for an ACL to take effect?",
        [
            "Apply it to an interface with an inbound or outbound direction",
            "Enable spanning tree",
            "Reboot the switch",
            "Assign it a VLAN ID",
        ],
        "Apply it to an interface with an inbound or outbound direction",
        "ACLs must be applied to an interface and direction.",
        "ACLs only work when applied to an interface.",
    )
    return questions


def dns_questions_v1(level, id_offset):
    questions = []
    for _ in range(2):
        add_mcq(
            questions,
            id_offset,
            "DNS",
            level,
            "Which DNS record maps a hostname to an IPv4 address?",
            ["A", "AAAA", "CNAME", "MX"],
            "A",
            "A records map hostnames to IPv4 addresses.",
            "A = IPv4 address record.",
        )
        add_mcq(
            questions,
            id_offset,
            "DNS",
            level,
            "Which DNS record is used for mail delivery?",
            ["MX", "A", "PTR", "TXT"],
            "MX",
            "MX records identify mail servers for a domain.",
            "MX points to mail servers.",
        )
        add_mcq(
            questions,
            id_offset,
            "DNS",
            level,
            "What does a CNAME record provide?",
            [
                "An alias to another hostname",
                "A numeric IP address",
                "A reverse lookup",
                "Mail server priority",
            ],
            "An alias to another hostname",
            "CNAME records alias one name to another.",
            "CNAME = alias record.",
        )
        add_mcq(
            questions,
            id_offset,
            "DNS",
            level,
            "What is the role of TTL in DNS?",
            [
                "Controls how long responses are cached",
                "Encrypts DNS responses",
                "Defines DNS server priority",
                "Sets recursion limits",
            ],
            "Controls how long responses are cached",
            "TTL determines cache duration for DNS responses.",
            "TTL controls cache lifetime.",
        )
        add_mcq(
            questions,
            id_offset,
            "DNS",
            level,
            "What is the difference between recursive and iterative DNS queries?",
            [
                "Recursive queries return a final answer; iterative return referrals",
                "Iterative queries return a final answer; recursive return referrals",
                "They are identical",
                "Recursive queries are only for IPv6",
            ],
            "Recursive queries return a final answer; iterative return referrals",
            "Recursive queries require the resolver to obtain the final answer.",
            "Recursive = resolver gets final answer.",
        )
    return questions


def dns_questions_v2(level, id_offset):
    questions = []
    add_mcq(
        questions,
        id_offset,
        "DNS",
        level,
        "Which DNS record maps a hostname to an IPv6 address?",
        ["AAAA", "A", "CNAME", "MX"],
        "AAAA",
        "AAAA records map hostnames to IPv6 addresses.",
        "AAAA = IPv6 address record.",
    )
    add_mcq(
        questions,
        id_offset,
        "DNS",
        level,
        "Which DNS record is used for reverse lookups (IP to hostname)?",
        ["PTR", "NS", "TXT", "SRV"],
        "PTR",
        "PTR records map IP addresses back to hostnames.",
        "PTR = reverse lookup record.",
    )
    add_mcq(
        questions,
        id_offset,
        "DNS",
        level,
        "Which DNS record lists the authoritative name servers for a zone?",
        ["NS", "MX", "A", "CNAME"],
        "NS",
        "NS records identify the authoritative name servers for a zone.",
        "NS = authoritative name servers.",
    )
    add_mcq(
        questions,
        id_offset,
        "DNS",
        level,
        "Zone transfers typically use which transport protocol and port?",
        ["TCP 53", "UDP 53", "TCP 179", "UDP 123"],
        "TCP 53",
        "Zone transfers use TCP to ensure reliable delivery.",
        "Zone transfers = TCP 53.",
    )
    add_mcq(
        questions,
        id_offset,
        "DNS",
        level,
        "Which server is authoritative for a DNS zone?",
        ["The server that stores the zone data", "Any caching resolver", "Any client workstation", "A DHCP server"],
        "The server that stores the zone data",
        "Authoritative servers hold and serve the zone records.",
        "Authoritative servers store zone data.",
    )
    add_mcq(
        questions,
        id_offset,
        "DNS",
        level,
        "What does a recursive resolver do?",
        [
            "Queries other DNS servers to obtain the final answer",
            "Stores zone files and signs records",
            "Blocks all DNS responses",
            "Acts only as a root server",
        ],
        "Queries other DNS servers to obtain the final answer",
        "Recursive resolvers chase referrals until they find the answer.",
        "Recursive resolvers obtain final answers.",
    )
    add_mcq(
        questions,
        id_offset,
        "DNS",
        level,
        "Why does DNS caching improve performance?",
        [
            "It reduces repeated queries and lowers response time",
            "It encrypts DNS responses",
            "It increases TTL values",
            "It disables recursion",
        ],
        "It reduces repeated queries and lowers response time",
        "Caching reduces load and speeds up DNS resolution.",
        "Caching reduces DNS query latency.",
    )
    add_mcq(
        questions,
        id_offset,
        "DNS",
        level,
        "Which DNS record type is commonly used to advertise a service and port?",
        ["SRV", "PTR", "A", "NS"],
        "SRV",
        "SRV records specify service location and port information.",
        "SRV records advertise services and ports.",
    )
    add_mcq(
        questions,
        id_offset,
        "DNS",
        level,
        "Which DNS record type is often used for SPF or verification strings?",
        ["TXT", "A", "MX", "PTR"],
        "TXT",
        "TXT records store arbitrary text such as SPF or verification data.",
        "TXT records store text data like SPF.",
    )
    add_mcq(
        questions,
        id_offset,
        "DNS",
        level,
        "Which component of DNS is responsible for caching previously resolved answers?",
        ["Recursive resolver", "Authoritative server", "Root server", "DHCP relay"],
        "Recursive resolver",
        "Resolvers cache responses to speed up future queries.",
        "Resolvers cache DNS answers.",
    )
    return questions


def dhcp_questions_v1(level, id_offset):
    questions = []
    for _ in range(2):
        add_mcq(
            questions,
            id_offset,
            "DHCP",
            level,
            "What is the correct DHCP process order?",
            ["Discover, Offer, Request, Acknowledge", "Offer, Discover, Request, Acknowledge", "Discover, Request, Offer, Acknowledge", "Request, Offer, Discover, Acknowledge"],
            "Discover, Offer, Request, Acknowledge",
            "DHCP follows the DORA sequence.",
            "Remember DORA: Discover, Offer, Request, Acknowledge.",
        )
        add_mcq(
            questions,
            id_offset,
            "DHCP",
            level,
            "Why is a DHCP relay used?",
            [
                "To forward DHCP messages across subnets",
                "To encrypt DHCP traffic",
                "To assign static IPs",
                "To disable broadcasts",
            ],
            "To forward DHCP messages across subnets",
            "DHCP relay forwards requests to a server on another network.",
            "Relay = forward DHCP across subnets.",
        )
        add_mcq(
            questions,
            id_offset,
            "DHCP",
            level,
            "Which DHCP option provides the default gateway?",
            ["Option 3", "Option 6", "Option 15", "Option 66"],
            "Option 3",
            "Option 3 supplies the default gateway address.",
            "Option 3 = default gateway.",
        )
        add_mcq(
            questions,
            id_offset,
            "DHCP",
            level,
            "When does a DHCP client typically try to renew its lease?",
            ["At 50% of the lease time", "At 10% of the lease time", "At lease expiration", "Only after reboot"],
            "At 50% of the lease time",
            "Clients renew at the T1 timer, typically 50%.",
            "T1 renewal is at 50% of lease time.",
        )
        add_mcq(
            questions,
            id_offset,
            "DHCP",
            level,
            "What is a DHCP reservation?",
            [
                "A fixed IP assigned to a specific MAC address",
                "A temporary IP from the pool",
                "A DNS alias",
                "A VPN tunnel",
            ],
            "A fixed IP assigned to a specific MAC address",
            "Reservations bind a MAC address to a specific IP.",
            "Reservation = MAC-to-IP binding.",
        )
    return questions


def dhcp_questions_v2(level, id_offset):
    questions = []
    add_mcq(
        questions,
        id_offset,
        "DHCP",
        level,
        "Which DHCP option provides DNS server addresses?",
        ["Option 6", "Option 3", "Option 15", "Option 66"],
        "Option 6",
        "Option 6 supplies DNS server IP addresses.",
        "Option 6 = DNS servers.",
    )
    add_mcq(
        questions,
        id_offset,
        "DHCP",
        level,
        "Which DHCP option provides the domain name?",
        ["Option 15", "Option 3", "Option 6", "Option 43"],
        "Option 15",
        "Option 15 supplies the DNS domain name.",
        "Option 15 = domain name.",
    )
    add_mcq(
        questions,
        id_offset,
        "DHCP",
        level,
        "What address range is typically used by APIPA when DHCP fails?",
        ["169.254.0.0/16", "192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12"],
        "169.254.0.0/16",
        "APIPA assigns addresses in the 169.254.0.0/16 range.",
        "APIPA uses 169.254.0.0/16.",
    )
    add_mcq(
        questions,
        id_offset,
        "DHCP",
        level,
        "What does a DHCP ACK indicate?",
        ["The lease has been granted", "The lease was denied", "The server is offline", "The client must reboot"],
        "The lease has been granted",
        "DHCP ACK confirms the assigned address and options.",
        "ACK = lease granted.",
    )
    add_mcq(
        questions,
        id_offset,
        "DHCP",
        level,
        "What does a DHCP NACK indicate?",
        ["The requested address is invalid", "The lease is permanent", "The DNS server is unreachable", "The subnet mask is missing"],
        "The requested address is invalid",
        "DHCP NACK tells the client to restart the DHCP process.",
        "NACK = request rejected.",
    )
    add_mcq(
        questions,
        id_offset,
        "DHCP",
        level,
        "Which DHCP message is sent by the server to offer an address?",
        ["DHCPOFFER", "DHCPDISCOVER", "DHCPREQUEST", "DHCPDECLINE"],
        "DHCPOFFER",
        "Servers respond with DHCPOFFER messages.",
        "Offer = server proposes an IP.",
    )
    add_mcq(
        questions,
        id_offset,
        "DHCP",
        level,
        "Which DHCP message is typically broadcast by the client to start the process?",
        ["DHCPDISCOVER", "DHCPOFFER", "DHCPACK", "DHCPINFORM"],
        "DHCPDISCOVER",
        "Clients broadcast DHCPDISCOVER when seeking a lease.",
        "Discover = client broadcast.",
    )
    add_mcq(
        questions,
        id_offset,
        "DHCP",
        level,
        "What is a DHCP scope?",
        [
            "A pool of IP addresses and options available for assignment",
            "A DNS zone file",
            "A routing table",
            "An ACL applied to DHCP traffic",
        ],
        "A pool of IP addresses and options available for assignment",
        "Scopes define the range of addresses a DHCP server can lease.",
        "Scope = address pool with options.",
    )
    add_mcq(
        questions,
        id_offset,
        "DHCP",
        level,
        "What does the DHCP lease time control?",
        [
            "How long an IP address is valid for a client",
            "The DNS TTL value",
            "The subnet mask size",
            "The default gateway address",
        ],
        "How long an IP address is valid for a client",
        "Lease time defines how long a client can use the address before renewing.",
        "Lease time = address validity period.",
    )
    add_mcq(
        questions,
        id_offset,
        "DHCP",
        level,
        "Why is DHCP relay (IP helper) commonly configured on routers?",
        [
            "To forward DHCP broadcasts to a server on another subnet",
            "To encrypt DHCP traffic",
            "To assign static IPs",
            "To block DHCP requests",
        ],
        "To forward DHCP broadcasts to a server on another subnet",
        "Relays forward DHCP requests across routed boundaries.",
        "DHCP relay forwards broadcasts across subnets.",
    )
    return questions


def vpn_questions_v1(level, id_offset):
    questions = []
    for _ in range(2):
        add_mcq(
            questions,
            id_offset,
            "VPN",
            level,
            "Which VPN type is commonly used for site-to-site connectivity?",
            ["IPsec VPN", "SSL VPN", "PPTP", "FTP"],
            "IPsec VPN",
            "Site-to-site VPNs typically use IPsec tunnels.",
            "Site-to-site VPNs are usually IPsec.",
        )
        add_mcq(
            questions,
            id_offset,
            "VPN",
            level,
            "What is the difference between tunnel and transport mode in IPsec?",
            [
                "Tunnel mode encrypts the entire IP packet",
                "Transport mode adds a new IP header",
                "Transport mode encrypts the entire IP packet",
                "They are identical",
            ],
            "Tunnel mode encrypts the entire IP packet",
            "Tunnel mode protects the whole original packet.",
            "Tunnel mode encapsulates the original packet.",
        )
        add_mcq(
            questions,
            id_offset,
            "VPN",
            level,
            "Which protocol negotiates IPsec security associations?",
            ["IKE", "BGP", "RIP", "HTTP"],
            "IKE",
            "IKE negotiates keys and security associations for IPsec.",
            "IKE negotiates IPsec security associations.",
        )
        add_mcq(
            questions,
            id_offset,
            "VPN",
            level,
            "Which VPN type is most common for remote user access via a browser?",
            ["SSL VPN", "IPsec site-to-site", "GRE", "L2TP only"],
            "SSL VPN",
            "SSL VPNs commonly support remote user access via browsers.",
            "Remote access often uses SSL VPN.",
        )
        add_mcq(
            questions,
            id_offset,
            "VPN",
            level,
            "What UDP port does IKE typically use?",
            ["500", "1701", "1194", "4500"],
            "500",
            "IKE uses UDP port 500; NAT-T often uses 4500.",
            "IKE = UDP 500 (NAT-T uses 4500).",
        )
    return questions


def vpn_questions_v2(level, id_offset):
    questions = []
    add_mcq(
        questions,
        id_offset,
        "VPN",
        level,
        "What UDP port is typically used for IPsec NAT traversal (NAT-T)?",
        ["4500", "500", "1701", "1194"],
        "4500",
        "NAT-T encapsulates IPsec in UDP 4500.",
        "NAT-T uses UDP 4500.",
    )
    add_mcq(
        questions,
        id_offset,
        "VPN",
        level,
        "Which IPsec protocol provides confidentiality and integrity?",
        ["ESP", "AH", "GRE", "SSL"],
        "ESP",
        "ESP can provide encryption and integrity protection.",
        "ESP provides encryption and integrity.",
    )
    add_mcq(
        questions,
        id_offset,
        "VPN",
        level,
        "Which IPsec protocol provides integrity and authentication but no encryption?",
        ["AH", "ESP", "L2TP", "SSH"],
        "AH",
        "AH provides integrity and authentication without encryption.",
        "AH = integrity without encryption.",
    )
    add_mcq(
        questions,
        id_offset,
        "VPN",
        level,
        "SSL VPNs typically use which TCP port?",
        ["443", "500", "1701", "3389"],
        "443",
        "SSL VPNs commonly use HTTPS over TCP 443.",
        "SSL VPNs often use TCP 443.",
    )
    add_mcq(
        questions,
        id_offset,
        "VPN",
        level,
        "What does split tunneling mean in a VPN context?",
        [
            "Only corporate traffic goes through the VPN",
            "All traffic goes through the VPN",
            "VPN uses two tunnels for redundancy",
            "VPN is disabled for Wi-Fi",
        ],
        "Only corporate traffic goes through the VPN",
        "Split tunneling sends only specific traffic through the VPN.",
        "Split tunneling sends only selected traffic via VPN.",
    )
    add_mcq(
        questions,
        id_offset,
        "VPN",
        level,
        "What does full tunneling mean in a VPN context?",
        [
            "All traffic goes through the VPN",
            "Only corporate traffic goes through the VPN",
            "VPN is used only for DNS",
            "VPN is disabled for cloud traffic",
        ],
        "All traffic goes through the VPN",
        "Full tunneling routes all client traffic through the VPN.",
        "Full tunnel = all traffic via VPN.",
    )
    add_mcq(
        questions,
        id_offset,
        "VPN",
        level,
        "Which VPN type is typically used for remote access with a client application?",
        ["SSL VPN", "IPsec site-to-site", "MPLS", "PPP"],
        "SSL VPN",
        "SSL VPNs are commonly used for remote user access.",
        "Remote access often uses SSL VPN.",
    )
    add_mcq(
        questions,
        id_offset,
        "VPN",
        level,
        "Which protocol is commonly paired with L2TP to add encryption?",
        ["IPsec", "OSPF", "RIP", "HTTP"],
        "IPsec",
        "L2TP provides tunneling; IPsec provides encryption.",
        "L2TP + IPsec = encrypted tunnels.",
    )
    add_mcq(
        questions,
        id_offset,
        "VPN",
        level,
        "What is a common use case for a site-to-site VPN?",
        [
            "Connect two offices over the Internet",
            "Provide local Wi-Fi authentication",
            "Replace VLAN tagging",
            "Disable routing between sites",
        ],
        "Connect two offices over the Internet",
        "Site-to-site VPNs connect networks over public links.",
        "Site-to-site VPNs link offices securely.",
    )
    add_mcq(
        questions,
        id_offset,
        "VPN",
        level,
        "Which component negotiates keys for an IPsec tunnel?",
        ["IKE", "ARP", "DNS", "SNMP"],
        "IKE",
        "IKE handles key exchange and SA negotiation.",
        "IKE negotiates IPsec keys.",
    )
    return questions


def security_questions_v1(level, id_offset):
    questions = []
    for _ in range(2):
        add_mcq(
            questions,
            id_offset,
            "Network security basics",
            level,
            "Which elements make up the CIA triad?",
            [
                "Confidentiality, Integrity, Availability",
                "Confidentiality, Internet, Access",
                "Control, Inspection, Authorization",
                "Caching, Indexing, Availability",
            ],
            "Confidentiality, Integrity, Availability",
            "CIA triad defines core security objectives.",
            "CIA = Confidentiality, Integrity, Availability.",
        )
        add_mcq(
            questions,
            id_offset,
            "Network security basics",
            level,
            "What does the principle of least privilege mean?",
            [
                "Grant only the minimum access required",
                "Grant admin access by default",
                "Use the strongest encryption only",
                "Allow all outbound traffic",
            ],
            "Grant only the minimum access required",
            "Least privilege limits access to what is necessary.",
            "Least privilege = minimal required access.",
        )
        add_mcq(
            questions,
            id_offset,
            "Network security basics",
            level,
            "What is the difference between IDS and IPS?",
            [
                "IDS detects; IPS detects and blocks",
                "IDS blocks; IPS detects only",
                "They are identical",
                "IPS is only for wireless",
            ],
            "IDS detects; IPS detects and blocks",
            "IDS is passive; IPS can actively block traffic.",
            "IDS = detect, IPS = detect + block.",
        )
        add_mcq(
            questions,
            id_offset,
            "Network security basics",
            level,
            "What security goal does MFA primarily improve?",
            [
                "Authentication strength",
                "Network bandwidth",
                "Routing convergence",
                "Broadcast control",
            ],
            "Authentication strength",
            "MFA adds additional proof factors for authentication.",
            "MFA strengthens authentication.",
        )
        add_mcq(
            questions,
            id_offset,
            "Network security basics",
            level,
            "Why is network segmentation used?",
            [
                "To limit lateral movement and contain breaches",
                "To increase broadcast storms",
                "To disable routing",
                "To avoid NAT",
            ],
            "To limit lateral movement and contain breaches",
            "Segmentation reduces the blast radius of incidents.",
            "Segmentation limits lateral movement.",
        )
    return questions


def security_questions_v2(level, id_offset):
    questions = []
    add_mcq(
        questions,
        id_offset,
        "Network security basics",
        level,
        "What is the purpose of a DMZ?",
        [
            "Host public-facing services in a controlled segment",
            "Replace VLAN tagging",
            "Provide DHCP to all clients",
            "Disable inbound traffic",
        ],
        "Host public-facing services in a controlled segment",
        "A DMZ isolates public services from the internal network.",
        "DMZ = isolated segment for public services.",
    )
    add_mcq(
        questions,
        id_offset,
        "Network security basics",
        level,
        "What security property does hashing primarily provide?",
        ["Integrity", "Confidentiality", "Availability", "Non-repudiation only"],
        "Integrity",
        "Hashes detect changes to data.",
        "Hashing provides integrity checks.",
    )
    add_mcq(
        questions,
        id_offset,
        "Network security basics",
        level,
        "What security property does encryption primarily provide?",
        ["Confidentiality", "Integrity", "Availability", "Routing"],
        "Confidentiality",
        "Encryption protects data from unauthorized viewing.",
        "Encryption = confidentiality.",
    )
    add_mcq(
        questions,
        id_offset,
        "Network security basics",
        level,
        "How does a stateful firewall differ from a stateless firewall?",
        [
            "Stateful firewalls track sessions and allow related traffic",
            "Stateful firewalls block all outbound traffic",
            "Stateless firewalls track sessions",
            "There is no difference",
        ],
        "Stateful firewalls track sessions and allow related traffic",
        "Stateful firewalls maintain connection state.",
        "Stateful firewalls track sessions.",
    )
    add_mcq(
        questions,
        id_offset,
        "Network security basics",
        level,
        "Why is patch management important?",
        [
            "It reduces exposure to known vulnerabilities",
            "It increases routing convergence",
            "It disables MFA",
            "It replaces IDS",
        ],
        "It reduces exposure to known vulnerabilities",
        "Patches fix security issues before they can be exploited.",
        "Patch management reduces known risks.",
    )
    add_mcq(
        questions,
        id_offset,
        "Network security basics",
        level,
        "What does defense in depth mean?",
        [
            "Using multiple layers of security controls",
            "Using only one strong firewall",
            "Placing all services in one VLAN",
            "Disabling monitoring",
        ],
        "Using multiple layers of security controls",
        "Layered controls reduce risk if one fails.",
        "Defense in depth = layered security.",
    )
    add_mcq(
        questions,
        id_offset,
        "Network security basics",
        level,
        "Which control is primarily detective rather than preventive?",
        ["IDS", "Firewall", "ACL", "MFA"],
        "IDS",
        "IDS detects and alerts but does not block by default.",
        "IDS is a detective control.",
    )
    add_mcq(
        questions,
        id_offset,
        "Network security basics",
        level,
        "What is the main goal of zero trust?",
        [
            "Verify explicitly and trust no device by default",
            "Trust all internal traffic",
            "Disable authentication",
            "Allow all outbound traffic",
        ],
        "Verify explicitly and trust no device by default",
        "Zero trust assumes no implicit trust and validates every request.",
        "Zero trust = verify every request.",
    )
    add_mcq(
        questions,
        id_offset,
        "Network security basics",
        level,
        "Why is logging and monitoring important?",
        [
            "It helps detect incidents and supports investigations",
            "It increases VLAN capacity",
            "It replaces encryption",
            "It disables malware",
        ],
        "It helps detect incidents and supports investigations",
        "Logs provide visibility and evidence during incidents.",
        "Monitoring improves detection and response.",
    )
    add_mcq(
        questions,
        id_offset,
        "Network security basics",
        level,
        "What is a common benefit of network segmentation?",
        [
            "Limits lateral movement during a breach",
            "Increases broadcast storms",
            "Disables routing",
            "Eliminates the need for ACLs",
        ],
        "Limits lateral movement during a breach",
        "Segmentation reduces the impact of compromise.",
        "Segmentation limits lateral movement.",
    )
    return questions


def wireshark_questions_v1(level, id_offset):
    questions = []
    for _ in range(2):
        add_mcq(
            questions,
            id_offset,
            "Wireshark and packet analysis",
            level,
            "Which display filter shows HTTPS traffic?",
            ["tcp.port == 443", "udp.port == 53", "ip.addr == 10.0.0.1", "tcp.port == 80"],
            "tcp.port == 443",
            "HTTPS typically uses TCP port 443.",
            "HTTPS = TCP 443.",
        )
        add_mcq(
            questions,
            id_offset,
            "Wireshark and packet analysis",
            level,
            "What is the correct TCP three-way handshake order?",
            ["SYN, SYN-ACK, ACK", "SYN, ACK, SYN-ACK", "ACK, SYN, SYN-ACK", "FIN, ACK, SYN"],
            "SYN, SYN-ACK, ACK",
            "TCP establishes sessions with SYN, SYN-ACK, ACK.",
            "Handshake = SYN, SYN-ACK, ACK.",
        )
        add_mcq(
            questions,
            id_offset,
            "Wireshark and packet analysis",
            level,
            "Which protocol resolves an IP address to a MAC address?",
            ["ARP", "ICMP", "DNS", "DHCP"],
            "ARP",
            "ARP resolves IPv4 addresses to MAC addresses.",
            "ARP maps IP to MAC.",
        )
        add_mcq(
            questions,
            id_offset,
            "Wireshark and packet analysis",
            level,
            "What does a TCP retransmission often indicate?",
            [
                "Packet loss or timeout",
                "Successful encryption",
                "VLAN tagging",
                "ARP cache hit",
            ],
            "Packet loss or timeout",
            "Retransmissions are triggered by loss or missing ACKs.",
            "Retransmissions usually mean loss or delay.",
        )
        add_mcq(
            questions,
            id_offset,
            "Wireshark and packet analysis",
            level,
            "Which field identifies the destination port in TCP?",
            ["Destination Port", "Sequence Number", "Window Size", "TTL"],
            "Destination Port",
            "The TCP header contains source and destination ports.",
            "Ports identify application endpoints.",
        )
    return questions


def wireshark_questions_v2(level, id_offset):
    questions = []
    add_mcq(
        questions,
        id_offset,
        "Wireshark and packet analysis",
        level,
        "Which display filter shows DNS queries and responses?",
        ["udp.port == 53", "tcp.port == 443", "ip.addr == 1.1.1.1", "tcp.port == 22"],
        "udp.port == 53",
        "DNS typically uses UDP port 53 for queries.",
        "DNS = UDP 53.",
    )
    add_mcq(
        questions,
        id_offset,
        "Wireshark and packet analysis",
        level,
        "Which display filter shows traffic to or from IP 192.168.1.10?",
        ["ip.addr == 192.168.1.10", "ip.src == 192.168.1.10 and ip.dst == 192.168.1.10", "tcp.port == 192.168.1.10", "eth.addr == 192.168.1.10"],
        "ip.addr == 192.168.1.10",
        "ip.addr matches either source or destination IP.",
        "ip.addr filters on source or destination IP.",
    )
    add_mcq(
        questions,
        id_offset,
        "Wireshark and packet analysis",
        level,
        "Which capture filter limits captures to HTTP traffic?",
        ["tcp port 80", "tcp.port == 80", "http", "ip.addr == 80"],
        "tcp port 80",
        "Capture filters use BPF syntax such as 'tcp port 80'.",
        "Capture filters use BPF: tcp port 80.",
    )
    add_mcq(
        questions,
        id_offset,
        "Wireshark and packet analysis",
        level,
        "Which protocol uses UDP ports 67 and 68?",
        ["DHCP", "DNS", "SNMP", "NTP"],
        "DHCP",
        "DHCP uses UDP 67 (server) and 68 (client).",
        "DHCP = UDP 67/68.",
    )
    add_mcq(
        questions,
        id_offset,
        "Wireshark and packet analysis",
        level,
        "What does the SYN flag indicate in TCP?",
        ["Start of a TCP connection", "End of a TCP connection", "A retransmission only", "A UDP session"],
        "Start of a TCP connection",
        "SYN is used to initiate a TCP session.",
        "SYN starts a TCP connection.",
    )
    add_mcq(
        questions,
        id_offset,
        "Wireshark and packet analysis",
        level,
        "What does the FIN flag indicate in TCP?",
        ["Graceful connection termination", "Connection establishment", "Packet loss", "ARP resolution"],
        "Graceful connection termination",
        "FIN is used to close a TCP session gracefully.",
        "FIN indicates session termination.",
    )
    add_mcq(
        questions,
        id_offset,
        "Wireshark and packet analysis",
        level,
        "Which header contains the source and destination MAC addresses?",
        ["Ethernet II", "IP", "TCP", "UDP"],
        "Ethernet II",
        "MAC addresses are in the Ethernet frame header.",
        "MAC addresses live in the Ethernet header.",
    )
    add_mcq(
        questions,
        id_offset,
        "Wireshark and packet analysis",
        level,
        "Which ICMP message type is an Echo Request?",
        ["Type 8", "Type 0", "Type 3", "Type 11"],
        "Type 8",
        "ICMP Echo Request is type 8; Echo Reply is type 0.",
        "Echo Request = ICMP type 8.",
    )
    add_mcq(
        questions,
        id_offset,
        "Wireshark and packet analysis",
        level,
        "Which ICMP message type is an Echo Reply?",
        ["Type 0", "Type 8", "Type 3", "Type 5"],
        "Type 0",
        "ICMP Echo Reply is type 0.",
        "Echo Reply = ICMP type 0.",
    )
    add_mcq(
        questions,
        id_offset,
        "Wireshark and packet analysis",
        level,
        "Which filter shows only ARP traffic?",
        ["arp", "icmp", "tcp.port == 53", "eth.type == 0x86dd"],
        "arp",
        "The display filter 'arp' matches ARP frames.",
        "Use 'arp' to show ARP traffic.",
    )
    return questions


def troubleshooting_questions_v1(level, id_offset):
    questions = []
    for _ in range(2):
        add_mcq(
            questions,
            id_offset,
            "Troubleshooting",
            level,
            "A host can ping an IP but not a hostname. What is the likely issue?",
            ["DNS resolution", "Default gateway", "Layer 1 cabling", "Subnet mask"],
            "DNS resolution",
            "If IP works but name fails, DNS is the likely issue.",
            "Name failures usually indicate DNS.",
        )
        add_mcq(
            questions,
            id_offset,
            "Troubleshooting",
            level,
            "Which layer should you check first when there is no link light?",
            ["Layer 1", "Layer 3", "Layer 7", "Layer 4"],
            "Layer 1",
            "No link light points to physical layer issues.",
            "Start at Layer 1 for physical issues.",
        )
        add_mcq(
            questions,
            id_offset,
            "Troubleshooting",
            level,
            "A user can reach internal networks but not the Internet. What is most likely missing?",
            ["A default route or NAT", "A VLAN", "A DNS server", "An ACL permit for ICMP only"],
            "A default route or NAT",
            "External access often requires a default route and NAT.",
            "Internet reachability often needs default route + NAT.",
        )
        add_mcq(
            questions,
            id_offset,
            "Troubleshooting",
            level,
            "Which symptom commonly indicates a duplex mismatch?",
            ["CRC errors and late collisions", "High CPU only", "Perfect throughput", "No ARP entries"],
            "CRC errors and late collisions",
            "Duplex mismatch causes errors and collisions.",
            "Duplex mismatch = CRC and collisions.",
        )
        add_mcq(
            questions,
            id_offset,
            "Troubleshooting",
            level,
            "Traceroute fails at the first hop. What is the likely cause?",
            ["Default gateway unreachable", "DNS timeout", "MTU too large", "STP loop"],
            "Default gateway unreachable",
            "If hop 1 fails, the default gateway is likely unreachable.",
            "First hop failure points to default gateway.",
        )
    return questions


def troubleshooting_questions_v2(level, id_offset):
    questions = []
    add_mcq(
        questions,
        id_offset,
        "Troubleshooting",
        level,
        "A client self-assigns 169.254.x.x. What is the most likely issue?",
        ["DHCP failure", "Duplicate IP", "DNS failure", "Bad default gateway"],
        "DHCP failure",
        "APIPA addresses indicate the client could not reach a DHCP server.",
        "169.254.x.x usually means DHCP failed.",
    )
    add_mcq(
        questions,
        id_offset,
        "Troubleshooting",
        level,
        "Hosts in VLAN 20 cannot reach VLAN 10, but same-VLAN traffic works. What is most likely missing?",
        ["Inter-VLAN routing (SVI or router)", "A trunk port", "Spanning tree", "DNS"],
        "Inter-VLAN routing (SVI or router)",
        "VLAN-to-VLAN communication requires Layer 3 routing.",
        "Inter-VLAN routing is required between VLANs.",
    )
    add_mcq(
        questions,
        id_offset,
        "Troubleshooting",
        level,
        "Only one host on a subnet cannot reach the default gateway. What is the most likely cause?",
        ["Incorrect IP/mask/gateway on that host", "Routing protocol failure", "Bad DNS server", "Spanning tree loop"],
        "Incorrect IP/mask/gateway on that host",
        "If only one host fails, check its local configuration.",
        "Single-host issues usually mean local config problems.",
    )
    add_mcq(
        questions,
        id_offset,
        "Troubleshooting",
        level,
        "Users get IP addresses but cannot resolve names. What is the likely issue?",
        ["Missing or wrong DNS server option", "Bad default gateway", "Duplicate IPs", "STP blocking"],
        "Missing or wrong DNS server option",
        "If DHCP works but DNS fails, check option 6 or DNS settings.",
        "Name resolution issues often point to DNS settings.",
    )
    add_mcq(
        questions,
        id_offset,
        "Troubleshooting",
        level,
        "A switch port shows many CRC errors. What is the most likely cause?",
        ["Bad cable or physical issue", "Incorrect VLAN", "DNS failure", "Routing loop"],
        "Bad cable or physical issue",
        "CRC errors commonly indicate physical layer problems.",
        "CRC errors often mean cabling issues.",
    )
    add_mcq(
        questions,
        id_offset,
        "Troubleshooting",
        level,
        "What is a common symptom of a duplicate IP address on a LAN?",
        ["Intermittent connectivity", "Perfect throughput", "Faster DNS", "No ARP entries"],
        "Intermittent connectivity",
        "Duplicate IPs cause ARP conflicts and unstable connectivity.",
        "Duplicate IPs often cause intermittent access.",
    )
    add_mcq(
        questions,
        id_offset,
        "Troubleshooting",
        level,
        "A host can reach local subnets but not a specific remote network. What is a likely cause?",
        ["Missing route to the remote network", "DNS cache", "VLAN mismatch", "Bad Ethernet cable"],
        "Missing route to the remote network",
        "If only one remote network is unreachable, check routing to it.",
        "Missing routes commonly block specific destinations.",
    )
    add_mcq(
        questions,
        id_offset,
        "Troubleshooting",
        level,
        "What is the first step in a structured troubleshooting approach?",
        ["Identify the problem and gather symptoms", "Replace the router", "Rebuild the network", "Disable routing"],
        "Identify the problem and gather symptoms",
        "Start by defining the problem and gathering facts.",
        "Start by identifying the problem.",
    )
    add_mcq(
        questions,
        id_offset,
        "Troubleshooting",
        level,
        "A workstation has the wrong subnet mask. What symptom is most likely?",
        ["It can reach some local hosts but not others", "It cannot power on", "It resolves DNS faster", "It avoids ARP"],
        "It can reach some local hosts but not others",
        "A wrong mask causes incorrect local/remote decisions.",
        "Bad subnet mask leads to partial connectivity.",
    )
    add_mcq(
        questions,
        id_offset,
        "Troubleshooting",
        level,
        "A router has no route back to a client subnet. What symptom is most likely?",
        ["Traffic reaches the destination but replies never return", "DNS fails only", "Only SSH works", "No ARP entries"],
        "Traffic reaches the destination but replies never return",
        "Asymmetric routing causes return traffic to fail.",
        "Missing return route breaks replies.",
    )
    return questions


def subnetting_questions_v3(level, id_offset):
    profiles = {
        "Beginner": [("192.168.12.77", 27), ("10.1.4.20", 24)],
        "Intermediate": [("172.16.33.200", 26), ("192.168.88.5", 28)],
        "Advanced": [("10.22.100.17", 21), ("172.31.200.99", 22)],
        "Expert": [("198.51.100.129", 29), ("203.0.113.66", 30)],
    }

    questions = []
    for ip, prefix in profiles[level]:
        interface = ipaddress.ip_interface(f"{ip}/{prefix}")
        network = interface.network
        network_address = str(network.network_address)
        broadcast_address = str(network.broadcast_address)
        first_host = first_usable(network)
        last_host = last_usable(network)
        usable_hosts = max(network.num_addresses - 2, 0)
        total_hosts = network.num_addresses

        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"For {ip}/{prefix}, what is the network address?",
            [network_address, broadcast_address, first_host, last_host],
            network_address,
            "The network address is the first address in the subnet.",
            "Network address = first address of the subnet.",
        )
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"For {ip}/{prefix}, what is the broadcast address?",
            [broadcast_address, network_address, first_host, last_host],
            broadcast_address,
            "The broadcast address is the last address in the subnet.",
            "Broadcast address = last address of the subnet.",
        )
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"Which is the first usable host address in {ip}/{prefix}?",
            [first_host, network_address, last_host, broadcast_address],
            first_host,
            "The first usable host is the network address plus one.",
            "First usable host = network + 1.",
        )
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"Which is the last usable host address in {ip}/{prefix}?",
            [last_host, first_host, network_address, broadcast_address],
            last_host,
            "The last usable host is the broadcast address minus one.",
            "Last usable host = broadcast - 1.",
        )
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"How many usable hosts are in a /{prefix} subnet?",
            [str(usable_hosts), str(total_hosts), str(max(usable_hosts - 2, 0)), str(usable_hosts + 2)],
            str(usable_hosts),
            "Usable hosts equal total addresses minus network and broadcast.",
            "Usable hosts = 2^(32-prefix) - 2.",
        )
    return questions


def vlan_questions_v3(level, id_offset):
    items = [
        (
            "Which statement best describes an access port?",
            [
                "Carries traffic for one VLAN and sends frames untagged",
                "Carries multiple VLANs using 802.1Q tags",
                "Routes between VLANs",
                "Drops all untagged frames",
            ],
            "Carries traffic for one VLAN and sends frames untagged",
            "Access ports belong to a single VLAN and send untagged frames.",
            "Access port = one VLAN, untagged frames.",
        ),
        (
            "Which statement best describes a trunk port?",
            [
                "Carries multiple VLANs using 802.1Q tags",
                "Carries one VLAN only",
                "Disables VLAN tagging",
                "Operates only at Layer 3",
            ],
            "Carries multiple VLANs using 802.1Q tags",
            "Trunks carry multiple VLANs with tags to identify VLAN membership.",
            "Trunk = multiple VLANs with tags.",
        ),
        (
            "How many usable VLAN IDs exist in 802.1Q (excluding 0 and 4095)?",
            ["4094", "4096", "1005", "1024"],
            "4094",
            "VLAN IDs 1 through 4094 are usable in 802.1Q.",
            "Valid VLAN IDs = 1-4094.",
        ),
        (
            "What is the purpose of the native VLAN on an 802.1Q trunk?",
            [
                "Carries untagged frames",
                "Encrypts voice traffic",
                "Routes between VLANs",
                "Blocks all broadcast traffic",
            ],
            "Carries untagged frames",
            "The native VLAN carries untagged frames on a trunk.",
            "Native VLAN = untagged traffic.",
        ),
        (
            "What does an allowed VLAN list on a trunk control?",
            [
                "Which VLANs are forwarded on the trunk",
                "Which VLANs are created in the VLAN database",
                "Which ports run STP",
                "Which VLANs use DHCP",
            ],
            "Which VLANs are forwarded on the trunk",
            "The allowed list restricts which VLANs traverse the trunk link.",
            "Allowed list limits VLANs on the trunk.",
        ),
        (
            "Why configure a dedicated management VLAN?",
            [
                "Isolate management traffic from user data",
                "Increase trunk bandwidth",
                "Disable STP",
                "Convert trunks to access ports",
            ],
            "Isolate management traffic from user data",
            "A management VLAN separates control traffic from user traffic.",
            "Management VLAN isolates admin traffic.",
        ),
        (
            "What is VLAN pruning used for?",
            [
                "Reduce unnecessary VLANs on trunk links",
                "Encrypt VLAN tags",
                "Increase VLAN ID range",
                "Disable routing",
            ],
            "Reduce unnecessary VLANs on trunk links",
            "Pruning prevents unused VLANs from being sent over trunks.",
            "Pruning trims VLANs on trunks.",
        ),
        (
            "On a voice VLAN access port, how are voice frames typically handled?",
            [
                "Voice frames are tagged; data frames are untagged",
                "Voice frames are untagged; data frames are tagged",
                "Both are untagged",
                "Both are tagged with the same VLAN",
            ],
            "Voice frames are tagged; data frames are untagged",
            "Voice VLANs tag voice traffic while data remains untagged.",
            "Voice tagged, data untagged on access ports.",
        ),
        (
            "Which OSI layer do VLANs primarily operate at?",
            ["Layer 2", "Layer 3", "Layer 4", "Layer 7"],
            "Layer 2",
            "VLANs segment broadcast domains at Layer 2.",
            "VLANs are a Layer 2 concept.",
        ),
        (
            "Which field in an 802.1Q tag identifies the VLAN?",
            ["VLAN ID (VID)", "EtherType", "FCS", "Source MAC"],
            "VLAN ID (VID)",
            "The VLAN ID field carries the VLAN number.",
            "VID field identifies the VLAN.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "VLANs", level, question, choices, correct, explanation, memory_tip)
    return questions


def routing_questions_v3(level, id_offset):
    items = [
        (
            "Which algorithm does OSPF use to compute shortest paths?",
            ["Dijkstra SPF", "Bellman-Ford", "Kruskal", "Flooding only"],
            "Dijkstra SPF",
            "OSPF runs the Dijkstra shortest path first algorithm.",
            "OSPF uses SPF (Dijkstra).",
        ),
        (
            "Which OSPF neighbor state indicates full adjacency?",
            ["Full", "Init", "Down", "ExStart"],
            "Full",
            "OSPF neighbors in Full state have synchronized LSDBs.",
            "Full state = adjacency formed.",
        ),
        (
            "RIPv2 updates are sent using which multicast address?",
            ["224.0.0.9", "224.0.0.5", "224.0.0.6", "239.255.255.250"],
            "224.0.0.9",
            "RIPv2 uses multicast 224.0.0.9 for updates.",
            "RIPv2 multicast = 224.0.0.9.",
        ),
        (
            "RIP uses which metric to choose routes?",
            ["Hop count", "Bandwidth cost", "Delay", "Reliability"],
            "Hop count",
            "RIP selects routes based on hop count.",
            "RIP metric = hop count.",
        ),
        (
            "RIP sends routing updates every ___ seconds by default.",
            ["30", "10", "60", "120"],
            "30",
            "RIP default update timer is 30 seconds.",
            "RIP updates every 30 seconds.",
        ),
        (
            "Which OSPF multicast address is used for AllDRouters?",
            ["224.0.0.6", "224.0.0.5", "224.0.0.9", "224.0.1.1"],
            "224.0.0.6",
            "AllDRouters uses multicast 224.0.0.6.",
            "AllDRouters = 224.0.0.6.",
        ),
        (
            "iBGP peers are in the ___",
            ["same autonomous system", "different autonomous systems", "same VLAN", "same OSPF area only"],
            "same autonomous system",
            "iBGP is BGP within the same AS.",
            "iBGP = within the same AS.",
        ),
        (
            "eBGP peers are in ___",
            ["different autonomous systems", "the same autonomous system", "the same OSPF area", "the same VLAN"],
            "different autonomous systems",
            "eBGP forms between different autonomous systems.",
            "eBGP = between different ASes.",
        ),
        (
            "Which protocol is considered an interior gateway protocol (IGP)?",
            ["OSPF", "BGP", "RIPng over TCP", "MPLS"],
            "OSPF",
            "OSPF is a common IGP used inside an organization.",
            "OSPF is an IGP.",
        ),
        (
            "In BGP best path selection, which local preference is preferred?",
            ["200", "150", "100", "50"],
            "200",
            "Higher local preference values are preferred.",
            "Higher local preference wins.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(
            questions,
            id_offset,
            "Routing protocols such as OSPF, BGP, RIP",
            level,
            question,
            choices,
            correct,
            explanation,
            memory_tip,
        )
    return questions


def stp_questions_v3(level, id_offset):
    items = [
        (
            "What is the default STP bridge priority value?",
            ["32768", "0", "4096", "65535"],
            "32768",
            "Default bridge priority is 32768 on most switches.",
            "Default STP priority = 32768.",
        ),
        (
            "Which RSTP state replaces the STP blocking and listening states?",
            ["Discarding", "Learning", "Forwarding", "Disabled"],
            "Discarding",
            "RSTP combines blocking and listening into the discarding state.",
            "Discarding = blocking + listening.",
        ),
        (
            "What does BPDU stand for?",
            ["Bridge Protocol Data Unit", "Bridge Port Discovery Unit", "Broadcast Protocol Data Update", "Bridge Packet Delivery Unit"],
            "Bridge Protocol Data Unit",
            "BPDUs are STP control frames exchanged between switches.",
            "BPDU = Bridge Protocol Data Unit.",
        ),
        (
            "What is the role of the root bridge in STP?",
            [
                "Reference point for calculating loop-free paths",
                "It blocks all trunk ports",
                "It disables VLAN tagging",
                "It forwards only management traffic",
            ],
            "Reference point for calculating loop-free paths",
            "All STP path costs are calculated toward the root bridge.",
            "Root bridge is the STP reference point.",
        ),
        (
            "Which port role forwards for a segment with the lowest path cost?",
            ["Designated port", "Root port", "Alternate port", "Disabled port"],
            "Designated port",
            "Designated ports forward for their LAN segment.",
            "Designated port forwards on its segment.",
        ),
        (
            "What does the STP forward delay timer control?",
            [
                "Time spent in listening and learning before forwarding",
                "Time between hello BPDUs",
                "Time before a switch becomes root",
                "Time to age out the MAC table",
            ],
            "Time spent in listening and learning before forwarding",
            "Forward delay determines how long ports stay in transitional states.",
            "Forward delay = listening + learning time.",
        ),
        (
            "PortFast should be enabled on which ports?",
            [
                "Access ports connected to end devices",
                "Trunk ports between switches",
                "Root ports only",
                "Ports connected to routers only",
            ],
            "Access ports connected to end devices",
            "PortFast is for edge ports to speed up host connectivity.",
            "PortFast is for edge/access ports.",
        ),
        (
            "If a switch with a lower bridge ID appears on the network, what happens?",
            [
                "It becomes the new root bridge",
                "It is automatically blocked",
                "Nothing changes until a reboot",
                "All ports shut down",
            ],
            "It becomes the new root bridge",
            "STP always elects the lowest bridge ID as root.",
            "Lower bridge ID becomes the root.",
        ),
        (
            "Which IEEE standard defines Rapid Spanning Tree Protocol?",
            ["802.1w", "802.1D", "802.1Q", "802.1X"],
            "802.1w",
            "RSTP is defined by IEEE 802.1w.",
            "RSTP = 802.1w.",
        ),
        (
            "What event typically triggers an STP topology change?",
            [
                "A link or port state change",
                "Adding a new VLAN only",
                "Changing an IP address",
                "Enabling DHCP",
            ],
            "A link or port state change",
            "STP recalculates when the Layer 2 topology changes.",
            "Topology change triggers STP recalculation.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "Switching and STP", level, question, choices, correct, explanation, memory_tip)
    return questions


def nat_questions_v3(level, id_offset):
    items = [
        (
            "Which NAT type provides a fixed mapping for inbound server access?",
            ["Static NAT", "Dynamic NAT", "PAT", "NAT64"],
            "Static NAT",
            "Static NAT creates a permanent one-to-one mapping.",
            "Static NAT is fixed 1:1.",
        ),
        (
            "What does PAT change in addition to the source IP address?",
            ["Source port", "Destination port only", "Subnet mask", "VLAN tag"],
            "Source port",
            "PAT uses ports to allow many hosts to share one public IP.",
            "PAT uses ports to multiplex sessions.",
        ),
        (
            "SNAT is typically applied to which traffic direction?",
            ["Outbound traffic from inside to outside", "Inbound traffic from outside to inside", "Inter-VLAN traffic only", "Management traffic only"],
            "Outbound traffic from inside to outside",
            "Source NAT translates outbound traffic as it leaves the network.",
            "SNAT is applied outbound.",
        ),
        (
            "DNAT is typically applied to which traffic direction?",
            ["Inbound traffic from outside to inside", "Outbound traffic from inside to outside", "Inter-VLAN traffic only", "Management traffic only"],
            "Inbound traffic from outside to inside",
            "Destination NAT translates inbound traffic to internal hosts.",
            "DNAT is applied inbound.",
        ),
        (
            "What does a NAT device keep to track translations?",
            ["A translation table", "A routing protocol database", "An ARP cache only", "A DNS cache only"],
            "A translation table",
            "NAT devices maintain tables of active address/port mappings.",
            "NAT uses a translation table.",
        ),
        (
            "Which term describes the private address of an inside host before translation?",
            ["Inside local", "Inside global", "Outside local", "Outside global"],
            "Inside local",
            "Inside local is the original private address.",
            "Inside local = private inside address.",
        ),
        (
            "Which term describes the public address representing an inside host?",
            ["Inside global", "Inside local", "Outside local", "Outside global"],
            "Inside global",
            "Inside global is the public translated address of an inside host.",
            "Inside global = public inside address.",
        ),
        (
            "Which NAT type uses a pool of public addresses assigned as needed?",
            ["Dynamic NAT", "Static NAT", "PAT", "NAT66"],
            "Dynamic NAT",
            "Dynamic NAT assigns public IPs from a pool.",
            "Dynamic NAT uses a pool.",
        ),
        (
            "What is port forwarding used for?",
            [
                "Mapping a public port to an internal host and port",
                "Encrypting traffic across the Internet",
                "Disabling NAT on interfaces",
                "Blocking all inbound traffic",
            ],
            "Mapping a public port to an internal host and port",
            "Port forwarding exposes a specific internal service via a public port.",
            "Port forwarding maps public to private ports.",
        ),
        (
            "Why is NAT commonly used in IPv4 networks?",
            [
                "To conserve public IPv4 addresses",
                "To increase MTU size",
                "To replace routing protocols",
                "To eliminate VLANs",
            ],
            "To conserve public IPv4 addresses",
            "NAT allows many private hosts to share fewer public IPs.",
            "NAT conserves public IPv4 space.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "NAT", level, question, choices, correct, explanation, memory_tip)
    return questions


def acl_questions_v3(level, id_offset):
    items = [
        (
            "What must be done for an ACL to take effect?",
            [
                "Apply it to an interface with a direction",
                "Enable spanning tree",
                "Reboot the device",
                "Assign it a VLAN ID",
            ],
            "Apply it to an interface with a direction",
            "ACLs only work after being applied inbound or outbound on an interface.",
            "ACLs work only when applied to an interface.",
        ),
        (
            "An inbound ACL filters traffic:",
            [
                "Entering the interface before routing",
                "Leaving the interface after routing",
                "Only management traffic",
                "Only Layer 2 frames",
            ],
            "Entering the interface before routing",
            "Inbound ACLs filter packets as they arrive on the interface.",
            "Inbound ACLs filter traffic entering an interface.",
        ),
        (
            "What happens to packets that do not match any ACL entry?",
            [
                "They are implicitly denied",
                "They are implicitly permitted",
                "They are logged and forwarded",
                "They are redirected",
            ],
            "They are implicitly denied",
            "ACLs have an implicit deny at the end.",
            "Implicit deny drops unmatched traffic.",
        ),
        (
            "Which ACL type can match protocols and TCP/UDP ports?",
            ["Extended ACL", "Standard ACL", "MAC ACL only", "VLAN ACL only"],
            "Extended ACL",
            "Extended ACLs filter by protocol, address, and port.",
            "Extended ACLs can match ports.",
        ),
        (
            "What does a standard ACL match?",
            ["Source IP only", "Destination IP only", "Ports only", "MAC address"],
            "Source IP only",
            "Standard ACLs filter only on source IP.",
            "Standard ACL = source IP.",
        ),
        (
            "What does the ACL entry `permit ip any any` do?",
            ["Permits all IP traffic", "Permits only ICMP", "Blocks all traffic", "Permits only HTTPS"],
            "Permits all IP traffic",
            "This entry allows all IPv4 traffic to pass.",
            "permit ip any any = allow all IP traffic.",
        ),
        (
            "What does `host 192.168.1.10` represent in an ACL?",
            ["A single host match", "Any host in 192.168.1.0/24", "Any host in 192.168.0.0/16", "A broadcast address"],
            "A single host match",
            "The host keyword matches a single IP address.",
            "host = single IP match.",
        ),
        (
            "A wildcard mask of 0.0.0.63 corresponds to which subnet size?",
            ["/26", "/24", "/27", "/30"],
            "/26",
            "Wildcard masks are the inverse of subnet masks (0.0.0.63 -> 255.255.255.192).",
            "0.0.0.63 wildcard = /26 network.",
        ),
        (
            "How should ACL entries be ordered for accuracy?",
            [
                "Most specific entries first",
                "Most general entries first",
                "Random order",
                "Sorted by destination port only",
            ],
            "Most specific entries first",
            "ACLs are processed top-down; specific rules should come first.",
            "Specific rules should come first.",
        ),
        (
            "Why add an explicit `deny any log` at the end of an ACL?",
            [
                "To log dropped traffic that would otherwise be implicit",
                "To permit all traffic after it",
                "To speed up routing",
                "To enable NAT",
            ],
            "To log dropped traffic that would otherwise be implicit",
            "An explicit deny with logging records blocked matches.",
            "Explicit deny log helps visibility.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "ACLs", level, question, choices, correct, explanation, memory_tip)
    return questions


def dns_questions_v3(level, id_offset):
    items = [
        (
            "DNS queries typically use which transport protocol and port?",
            ["UDP 53", "TCP 80", "UDP 161", "TCP 179"],
            "UDP 53",
            "Most DNS queries use UDP port 53.",
            "DNS queries usually use UDP 53.",
        ),
        (
            "What is a fully qualified domain name (FQDN)?",
            [
                "The complete hostname including all domain levels",
                "Only the host name without the domain",
                "A domain with no subdomains",
                "An IP address",
            ],
            "The complete hostname including all domain levels",
            "An FQDN includes the host and full domain hierarchy.",
            "FQDN = full host + domain path.",
        ),
        (
            "Which DNS record indicates the primary name server and zone parameters?",
            ["SOA", "NS", "A", "TXT"],
            "SOA",
            "The SOA record contains the zone's primary server and settings.",
            "SOA = Start of Authority for a zone.",
        ),
        (
            "What does an NXDOMAIN response indicate?",
            ["The domain name does not exist", "The DNS server is down", "The record is cached", "The IP is private"],
            "The domain name does not exist",
            "NXDOMAIN means the queried domain is not in DNS.",
            "NXDOMAIN = name does not exist.",
        ),
        (
            "What is the primary purpose of DNSSEC?",
            [
                "Provide integrity and authenticity of DNS data",
                "Encrypt DNS queries",
                "Replace DNS caching",
                "Increase TTL values",
            ],
            "Provide integrity and authenticity of DNS data",
            "DNSSEC uses signatures to prevent tampering.",
            "DNSSEC adds integrity to DNS.",
        ),
        (
            "What is the role of DNS root servers?",
            [
                "Provide referrals to top-level domain servers",
                "Store all domain records",
                "Resolve all queries directly",
                "Assign IP addresses",
            ],
            "Provide referrals to top-level domain servers",
            "Root servers direct queries to the correct TLD servers.",
            "Root servers provide TLD referrals.",
        ),
        (
            "What does a caching resolver do?",
            [
                "Stores recent DNS answers to speed up future lookups",
                "Hosts authoritative zone files",
                "Registers new domains",
                "Encrypts DNS traffic",
            ],
            "Stores recent DNS answers to speed up future lookups",
            "Caching reduces lookup time and query load.",
            "Caching improves DNS performance.",
        ),
        (
            "What does round-robin DNS provide?",
            [
                "Simple load distribution using multiple A records",
                "Encrypted DNS responses",
                "A single fixed IP for all services",
                "Automatic DNSSEC signing",
            ],
            "Simple load distribution using multiple A records",
            "Round-robin rotates multiple A records for basic load sharing.",
            "Round-robin spreads traffic across hosts.",
        ),
        (
            "What is a DNS zone?",
            [
                "A portion of the DNS namespace managed by an authority",
                "A cache of DNS responses",
                "A subnet of IP addresses",
                "A type of DNS record",
            ],
            "A portion of the DNS namespace managed by an authority",
            "Zones define administrative boundaries in DNS.",
            "A DNS zone is an administrative portion of DNS.",
        ),
        (
            "Which DNS record is used for reverse lookups (IP to hostname)?",
            ["PTR", "A", "CNAME", "MX"],
            "PTR",
            "PTR records map IP addresses back to hostnames.",
            "PTR = reverse lookup record.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "DNS", level, question, choices, correct, explanation, memory_tip)
    return questions


def dhcp_questions_v3(level, id_offset):
    items = [
        (
            "What does a DHCPDECLINE message indicate?",
            [
                "The client detected an IP address conflict",
                "The server granted the lease",
                "The client is releasing the lease",
                "The client is requesting options only",
            ],
            "The client detected an IP address conflict",
            "Clients send DHCPDECLINE if the offered address is already in use.",
            "DECLINE = address conflict detected.",
        ),
        (
            "Which DHCP message does a client send to relinquish an IP address?",
            ["DHCPRELEASE", "DHCPACK", "DHCPNACK", "DHCPOFFER"],
            "DHCPRELEASE",
            "Clients send DHCPRELEASE to give up a lease.",
            "RELEASE = give up the lease.",
        ),
        (
            "Which DHCP message is used when a client has a static IP but wants options?",
            ["DHCPINFORM", "DHCPDISCOVER", "DHCPOFFER", "DHCPDECLINE"],
            "DHCPINFORM",
            "DHCPINFORM requests options without leasing an address.",
            "INFORM = options only.",
        ),
        (
            "Which UDP ports does DHCP use?",
            ["67 (server) and 68 (client)", "53 and 54", "80 and 443", "123 and 124"],
            "67 (server) and 68 (client)",
            "DHCP uses UDP 67 for servers and UDP 68 for clients.",
            "DHCP = UDP 67/68.",
        ),
        (
            "At what point in the lease does a client typically attempt to rebind (T2)?",
            ["87.5% of lease time", "50% of lease time", "10% of lease time", "At lease expiration"],
            "87.5% of lease time",
            "Clients rebind at T2, typically 87.5% of the lease time.",
            "T2 rebind = 87.5% of lease time.",
        ),
        (
            "What does a DHCP scope define?",
            [
                "The pool of addresses and options available for assignment",
                "The DNS zone data",
                "The default gateway only",
                "The VLAN tagging mode",
            ],
            "The pool of addresses and options available for assignment",
            "Scopes define the address range a DHCP server can lease.",
            "Scope = address pool + options.",
        ),
        (
            "What is a DHCP reservation?",
            [
                "A fixed IP tied to a specific MAC address",
                "A temporary IP from the pool",
                "A DNS alias",
                "A static route",
            ],
            "A fixed IP tied to a specific MAC address",
            "Reservations bind a device to a consistent IP address.",
            "Reservation = MAC-to-IP mapping.",
        ),
        (
            "What address range is used for APIPA when DHCP fails?",
            ["169.254.0.0/16", "192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12"],
            "169.254.0.0/16",
            "APIPA assigns 169.254.0.0/16 addresses on failure.",
            "APIPA = 169.254.0.0/16.",
        ),
        (
            "Why is a DHCP relay used?",
            [
                "To forward DHCP messages across subnets",
                "To encrypt DHCP traffic",
                "To assign static IPs",
                "To block DHCP broadcasts",
            ],
            "To forward DHCP messages across subnets",
            "DHCP relay allows servers to serve remote subnets.",
            "Relay forwards DHCP across routed boundaries.",
        ),
        (
            "What does a DHCPACK message indicate?",
            [
                "The lease has been granted",
                "The lease was denied",
                "The server is offline",
                "The address is in conflict",
            ],
            "The lease has been granted",
            "DHCPACK confirms the assigned address and options.",
            "ACK = lease granted.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "DHCP", level, question, choices, correct, explanation, memory_tip)
    return questions


def vpn_questions_v3(level, id_offset):
    items = [
        (
            "Which IPsec protocol provides confidentiality and integrity?",
            ["ESP", "AH", "GRE", "SSL"],
            "ESP",
            "ESP can encrypt traffic and provide integrity protection.",
            "ESP provides encryption and integrity.",
        ),
        (
            "Which IPsec protocol provides integrity but not encryption?",
            ["AH", "ESP", "L2TP", "SSH"],
            "AH",
            "AH provides integrity and authentication without encryption.",
            "AH = integrity without encryption.",
        ),
        (
            "What does IKE Phase 1 establish?",
            [
                "A secure control channel (ISAKMP SA)",
                "The user data tunnel only",
                "The routing table",
                "A DHCP lease",
            ],
            "A secure control channel (ISAKMP SA)",
            "IKE Phase 1 establishes a secure channel for negotiation.",
            "Phase 1 builds the secure control channel.",
        ),
        (
            "What does IKE Phase 2 establish?",
            [
                "IPsec SAs for user data traffic",
                "The device hostname",
                "OSPF adjacencies",
                "DNS records",
            ],
            "IPsec SAs for user data traffic",
            "IKE Phase 2 negotiates IPsec SAs for actual data traffic.",
            "Phase 2 = data SAs.",
        ),
        (
            "What does split tunneling mean in a VPN context?",
            [
                "Only corporate traffic goes through the VPN",
                "All traffic goes through the VPN",
                "The VPN uses two tunnels for redundancy",
                "The VPN is disabled on Wi-Fi",
            ],
            "Only corporate traffic goes through the VPN",
            "Split tunneling sends only selected traffic through the VPN.",
            "Split tunnel = only corporate traffic via VPN.",
        ),
        (
            "What does full tunneling mean in a VPN context?",
            [
                "All traffic goes through the VPN",
                "Only corporate traffic goes through the VPN",
                "VPN is used only for DNS",
                "VPN is disabled for cloud apps",
            ],
            "All traffic goes through the VPN",
            "Full tunneling routes all client traffic through the VPN.",
            "Full tunnel = all traffic via VPN.",
        ),
        (
            "Which VPN type is used to connect two networks over the Internet?",
            ["Site-to-site VPN", "Remote access VPN", "SSL proxy", "Port forwarding"],
            "Site-to-site VPN",
            "Site-to-site VPNs connect networks securely over public links.",
            "Site-to-site connects networks.",
        ),
        (
            "Which VPN type is designed for individual user access?",
            ["Remote access VPN", "Site-to-site VPN", "VLAN VPN", "Routing VPN"],
            "Remote access VPN",
            "Remote access VPNs are for individual users connecting to a network.",
            "Remote access = user-to-network VPN.",
        ),
        (
            "Which protocol provides encapsulation but no encryption by itself?",
            ["GRE", "IPsec", "SSL", "SSH"],
            "GRE",
            "GRE encapsulates traffic but does not encrypt it.",
            "GRE = encapsulation without encryption.",
        ),
        (
            "SSL VPNs typically use which TCP port?",
            ["443", "500", "1701", "1194"],
            "443",
            "SSL VPNs commonly use HTTPS over TCP 443.",
            "SSL VPNs often use TCP 443.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "VPN", level, question, choices, correct, explanation, memory_tip)
    return questions


def security_questions_v3(level, id_offset):
    items = [
        (
            "What does AAA stand for in security?",
            ["Authentication, Authorization, Accounting", "Access, Audit, Analysis", "Availability, Access, Approval", "Authentication, Auditing, Automation"],
            "Authentication, Authorization, Accounting",
            "AAA covers authentication, authorization, and accounting.",
            "AAA = AuthN, AuthZ, Accounting.",
        ),
        (
            "What is RBAC?",
            [
                "Role-Based Access Control",
                "Rule-Based Access Control",
                "Risk-Based Access Control",
                "Router-Based Access Control",
            ],
            "Role-Based Access Control",
            "RBAC grants permissions based on roles.",
            "RBAC uses roles for access.",
        ),
        (
            "What is the purpose of NAC (Network Access Control)?",
            [
                "Enforce device access based on posture and policy",
                "Encrypt all network traffic",
                "Replace DNS",
                "Disable authentication",
            ],
            "Enforce device access based on posture and policy",
            "NAC checks device compliance before allowing access.",
            "NAC enforces access based on device posture.",
        ),
        (
            "What does a vulnerability scan primarily do?",
            [
                "Identify known weaknesses in systems",
                "Encrypt data at rest",
                "Block all inbound traffic",
                "Create backup images",
            ],
            "Identify known weaknesses in systems",
            "Scanners compare systems against known vulnerabilities.",
            "Vulnerability scans identify known issues.",
        ),
        (
            "What is social engineering?",
            [
                "Manipulating people to gain access or information",
                "Encrypting traffic between sites",
                "Hardening router configurations",
                "Blocking malicious IPs",
            ],
            "Manipulating people to gain access or information",
            "Social engineering targets human behavior rather than systems.",
            "Social engineering targets people.",
        ),
        (
            "How does hashing differ from encryption?",
            [
                "Hashing is one-way; encryption is reversible",
                "Hashing is reversible; encryption is one-way",
                "Both are reversible",
                "Both are one-way",
            ],
            "Hashing is one-way; encryption is reversible",
            "Hashes are one-way, while encryption can be decrypted with a key.",
            "Hashing is one-way; encryption can be reversed with a key.",
        ),
        (
            "What is a security baseline?",
            [
                "A standard secure configuration template",
                "A list of DNS records",
                "A routing protocol default",
                "A type of VLAN",
            ],
            "A standard secure configuration template",
            "Baselines define minimum secure settings for systems.",
            "Baseline = standard secure config.",
        ),
        (
            "Which of the following is primarily a preventive control?",
            ["Firewall", "IDS", "Log review", "Incident response"],
            "Firewall",
            "Firewalls block unwanted traffic, preventing attacks.",
            "Firewalls are preventive controls.",
        ),
        (
            "What is the main goal of incident response?",
            [
                "Contain, eradicate, and recover from incidents",
                "Increase bandwidth",
                "Replace VLANs",
                "Disable encryption",
            ],
            "Contain, eradicate, and recover from incidents",
            "Incident response focuses on limiting impact and restoring operations.",
            "IR goal = contain, eradicate, recover.",
        ),
        (
            "Why are backups important for security?",
            [
                "They support recovery and availability after incidents",
                "They replace the need for encryption",
                "They disable malware",
                "They increase routing convergence",
            ],
            "They support recovery and availability after incidents",
            "Backups enable recovery from data loss or ransomware.",
            "Backups protect availability and recovery.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "Network security basics", level, question, choices, correct, explanation, memory_tip)
    return questions


def wireshark_questions_v3(level, id_offset):
    items = [
        (
            "Which filter type uses BPF syntax like `tcp port 80`?",
            ["Capture filter", "Display filter", "Protocol filter", "Coloring rule"],
            "Capture filter",
            "Capture filters use BPF syntax and run before packets are captured.",
            "Capture filters use BPF syntax.",
        ),
        (
            "Which display filter shows only ICMP traffic?",
            ["icmp", "tcp", "udp.port == 53", "ip.addr == 1.1.1.1"],
            "icmp",
            "The display filter `icmp` shows ICMP packets.",
            "Use `icmp` for ICMP traffic.",
        ),
        (
            "Which display filter shows traffic between 10.0.0.1 and 10.0.0.2?",
            [
                "ip.addr == 10.0.0.1 && ip.addr == 10.0.0.2",
                "ip.src == 10.0.0.1 && ip.dst == 10.0.0.1",
                "tcp.port == 10.0.0.1",
                "eth.addr == 10.0.0.2",
            ],
            "ip.addr == 10.0.0.1 && ip.addr == 10.0.0.2",
            "Using ip.addr twice matches packets between two hosts.",
            "ip.addr filters on either source or destination.",
        ),
        (
            "What does the 'Follow TCP Stream' feature do?",
            [
                "Reconstructs a TCP conversation between endpoints",
                "Filters only DNS traffic",
                "Captures packets only on port 443",
                "Decrypts TLS by default",
            ],
            "Reconstructs a TCP conversation between endpoints",
            "Follow TCP Stream assembles application data from a TCP session.",
            "Follow TCP Stream reconstructs the conversation.",
        ),
        (
            "Which view shows protocol breakdown by traffic volume?",
            ["Protocol Hierarchy", "Packet Bytes", "Expert Info", "IO Graphs only"],
            "Protocol Hierarchy",
            "Protocol Hierarchy summarizes traffic by protocol layers.",
            "Protocol Hierarchy shows protocol breakdowns.",
        ),
        (
            "What does Statistics > Conversations show?",
            [
                "Top talkers and flows between endpoints",
                "Only DNS requests",
                "Only error packets",
                "Only broadcast frames",
            ],
            "Top talkers and flows between endpoints",
            "Conversations summarize traffic between pairs of hosts.",
            "Conversations show top endpoints.",
        ),
        (
            "What are coloring rules used for in Wireshark?",
            [
                "Highlight specific traffic types visually",
                "Encrypt captured traffic",
                "Block packets from display",
                "Convert UDP to TCP",
            ],
            "Highlight specific traffic types visually",
            "Coloring rules make important packets easier to spot.",
            "Coloring rules highlight traffic patterns.",
        ),
        (
            "When are capture filters applied?",
            [
                "Before packets are saved to the capture file",
                "After packets are captured",
                "Only when exporting",
                "Only for display filters",
            ],
            "Before packets are saved to the capture file",
            "Capture filters limit what is captured in the first place.",
            "Capture filters run before capture.",
        ),
        (
            "When are display filters applied?",
            [
                "After packets are captured",
                "Before packets are captured",
                "Only during export",
                "Only on live captures",
            ],
            "After packets are captured",
            "Display filters do not remove packets from the capture file.",
            "Display filters are applied after capture.",
        ),
        (
            "Which display filter shows only TCP traffic?",
            ["tcp", "udp", "icmp", "arp"],
            "tcp",
            "The filter `tcp` displays TCP packets.",
            "Use `tcp` to show TCP traffic.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "Wireshark and packet analysis", level, question, choices, correct, explanation, memory_tip)
    return questions


def troubleshooting_questions_v3(level, id_offset):
    items = [
        (
            "Hosts in VLAN 30 cannot reach VLAN 40, but same-VLAN traffic works. What is most likely missing?",
            ["Inter-VLAN routing (SVI or router)", "A DNS server", "STP PortFast", "A trunk on the access port"],
            "Inter-VLAN routing (SVI or router)",
            "Traffic between VLANs requires Layer 3 routing.",
            "Inter-VLAN routing is required between VLANs.",
        ),
        (
            "After a trunk change, VLAN 20 users lose connectivity while VLAN 10 still works. Likely cause?",
            ["VLAN 20 is not allowed on the trunk", "DNS server failure", "Duplicate IPs", "Bad subnet mask"],
            "VLAN 20 is not allowed on the trunk",
            "If a VLAN is missing from the allowed list, its traffic is dropped.",
            "Check the trunk allowed VLAN list.",
        ),
        (
            "An access port goes err-disabled right after enabling PortFast and BPDU Guard. Likely cause?",
            ["A switch was connected to that port", "The port is set to trunk", "The VLAN ID is invalid", "The gateway is down"],
            "A switch was connected to that port",
            "BPDU Guard err-disables ports that receive BPDUs.",
            "BPDU Guard shuts down ports receiving BPDUs.",
        ),
        (
            "Only one host cannot reach the network, but others can. What is most likely wrong?",
            ["Incorrect IP/mask/gateway on that host", "Routing protocol failure", "DNS outage", "Switch loop"],
            "Incorrect IP/mask/gateway on that host",
            "Single-host issues usually indicate local configuration problems.",
            "Check the host's IP settings.",
        ),
        (
            "A switch port shows many CRC errors. What is the most likely cause?",
            ["Bad cable or physical issue", "Wrong VLAN", "DNS misconfiguration", "Routing loop"],
            "Bad cable or physical issue",
            "CRC errors commonly indicate physical layer problems.",
            "CRC errors often mean cabling issues.",
        ),
        (
            "A client self-assigns a 169.254.x.x address. What does this indicate?",
            ["DHCP failure", "Duplicate IP", "DNS failure", "Bad default gateway"],
            "DHCP failure",
            "APIPA addresses indicate the client could not reach a DHCP server.",
            "169.254.x.x usually means DHCP failed.",
        ),
        (
            "Users report intermittent connectivity and ARP table flapping. Likely cause?",
            ["Duplicate IP address", "DNS timeout", "Missing VLAN", "Routing protocol mismatch"],
            "Duplicate IP address",
            "Duplicate IPs cause inconsistent ARP entries and connectivity.",
            "Intermittent access often points to duplicate IPs.",
        ),
        (
            "Only one remote network is unreachable, but others work. Likely cause?",
            ["Missing route to that network", "Bad DNS", "Cable unplugged to LAN", "STP blocking all ports"],
            "Missing route to that network",
            "If only one destination is unreachable, check routing for it.",
            "Missing routes break specific destinations.",
        ),
        (
            "Users can reach internal networks but not the Internet. Likely missing?",
            ["A default route or NAT", "A VLAN", "A DHCP lease", "A trunk port"],
            "A default route or NAT",
            "Internet access typically requires a default route and NAT.",
            "Check default route and NAT for Internet access.",
        ),
        (
            "Users experience slow throughput and late collisions. Likely cause?",
            ["Duplex mismatch", "DNS failure", "Bad VLAN tagging", "Wrong subnet mask"],
            "Duplex mismatch",
            "Duplex mismatches cause collisions and poor performance.",
            "Late collisions often indicate duplex mismatch.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "Troubleshooting", level, question, choices, correct, explanation, memory_tip)
    return questions


def subnetting_questions_v4(level, id_offset):
    profiles = {
        "Beginner": [("192.168.99.18", 26), ("10.2.5.60", 25)],
        "Intermediate": [("172.16.120.34", 27), ("192.168.12.140", 26)],
        "Advanced": [("10.50.3.9", 21), ("172.20.10.200", 22)],
        "Expert": [("198.51.100.9", 29), ("203.0.113.130", 30)],
    }

    questions = []
    for ip, prefix in profiles[level]:
        interface = ipaddress.ip_interface(f"{ip}/{prefix}")
        network = interface.network
        network_address = str(network.network_address)
        broadcast_address = str(network.broadcast_address)
        first_host = first_usable(network)
        last_host = last_usable(network)
        total = network.num_addresses
        usable = max(total - 2, 0)
        mask = subnet_mask(prefix)

        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"What is the subnet mask for {ip}/{prefix}?",
            [mask, subnet_mask(max(prefix - 1, 1)), subnet_mask(min(prefix + 1, 30)), subnet_mask(24 if prefix != 24 else 26)],
            mask,
            "Convert the prefix length into dotted-decimal subnet mask.",
            "Prefix length maps directly to subnet mask.",
        )
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"For {ip}/{prefix}, which is the network address?",
            [network_address, broadcast_address, first_host, last_host],
            network_address,
            "The network address is the first address in the subnet.",
            "Network address = first address in subnet.",
        )
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"For {ip}/{prefix}, which is the broadcast address?",
            [broadcast_address, network_address, first_host, last_host],
            broadcast_address,
            "The broadcast address is the last address in the subnet.",
            "Broadcast address = last address in subnet.",
        )
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"How many usable hosts are available in a /{prefix} subnet?",
            [str(usable), str(total), str(max(usable - 2, 0)), str(usable + 2)],
            str(usable),
            "Usable hosts are total addresses minus network and broadcast.",
            "Usable = 2^(32-prefix) - 2.",
        )
        in_subnet = str(first_host)
        out_subnet = str(network.broadcast_address + 1) if network.broadcast_address < ipaddress.IPv4Address("255.255.255.255") else str(network.network_address - 1)
        add_mcq(
            questions,
            id_offset,
            "Subnetting",
            level,
            f"Which IP is in the same subnet as {ip}/{prefix}?",
            [in_subnet, out_subnet, broadcast_address, network_address],
            in_subnet,
            "An IP in the same subnet falls within the network range.",
            "Same subnet = inside the network range.",
        )
    return questions


def vlan_questions_v4(level, id_offset):
    items = [
        (
            "What is a benefit of VLANs?",
            [
                "Reduce broadcast domains",
                "Increase collision domains",
                "Disable trunking",
                "Eliminate the need for routing",
            ],
            "Reduce broadcast domains",
            "VLANs segment networks into smaller broadcast domains.",
            "VLANs reduce broadcast scope.",
        ),
        (
            "Which device typically performs inter-VLAN routing?",
            [
                "Layer 3 switch or router",
                "Layer 2 switch only",
                "Hub",
                "Access point",
            ],
            "Layer 3 switch or router",
            "Inter-VLAN routing requires Layer 3 capability.",
            "Inter-VLAN routing uses a router or L3 switch.",
        ),
        (
            "What does DTP (Dynamic Trunking Protocol) do?",
            [
                "Negotiates trunk links between switches",
                "Assigns IP addresses to clients",
                "Encrypts VLAN tags",
                "Blocks broadcast traffic",
            ],
            "Negotiates trunk links between switches",
            "DTP helps form trunk links automatically on Cisco devices.",
            "DTP negotiates trunking.",
        ),
        (
            "Which VLAN is commonly used as the default native VLAN on Cisco switches?",
            ["VLAN 1", "VLAN 99", "VLAN 100", "VLAN 10"],
            "VLAN 1",
            "VLAN 1 is the default native VLAN on many Cisco switches.",
            "Default native VLAN is often VLAN 1.",
        ),
        (
            "What does an SVI provide on a multilayer switch?",
            [
                "Layer 3 interface for VLAN routing",
                "A trunk link between switches",
                "A DHCP relay",
                "A MAC address table",
            ],
            "Layer 3 interface for VLAN routing",
            "SVIs act as gateways for VLANs on a Layer 3 switch.",
            "SVI provides Layer 3 gateway for a VLAN.",
        ),
        (
            "Which VLAN feature prevents VLAN hopping attacks?",
            [
                "Disable unused trunk ports and set native VLAN to an unused VLAN",
                "Enable DTP on all ports",
                "Use VLAN 1 for management",
                "Disable STP",
            ],
            "Disable unused trunk ports and set native VLAN to an unused VLAN",
            "Hardening trunks and using unused native VLANs reduce VLAN hopping risk.",
            "Secure trunks to reduce VLAN hopping.",
        ),
        (
            "What is the purpose of a voice VLAN?",
            [
                "Isolate voice traffic and enable QoS",
                "Disable tagging",
                "Replace routing",
                "Provide DHCP options only",
            ],
            "Isolate voice traffic and enable QoS",
            "Voice VLANs separate voice traffic and apply priority policies.",
            "Voice VLAN isolates and prioritizes voice.",
        ),
        (
            "What is a trunk allowed VLAN list used for?",
            [
                "Control which VLANs traverse the trunk",
                "Assign VLANs to access ports",
                "Block all broadcast traffic",
                "Create VLANs automatically",
            ],
            "Control which VLANs traverse the trunk",
            "Allowed lists restrict which VLANs are carried on the trunk.",
            "Allowed list limits VLANs on trunk.",
        ),
        (
            "Which tag field in 802.1Q carries the VLAN ID?",
            ["VID", "PCP", "DEI", "FCS"],
            "VID",
            "The VLAN ID is stored in the VID field of the tag.",
            "VID field carries VLAN ID.",
        ),
        (
            "What happens if a VLAN is not allowed on a trunk?",
            [
                "Traffic for that VLAN is dropped on the trunk",
                "The VLAN becomes the native VLAN",
                "The trunk turns into an access port",
                "Spanning tree is disabled",
            ],
            "Traffic for that VLAN is dropped on the trunk",
            "Only VLANs in the allowed list can traverse the trunk.",
            "Disallowed VLANs are not carried on the trunk.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "VLANs", level, question, choices, correct, explanation, memory_tip)
    return questions


def routing_questions_v4(level, id_offset):
    items = [
        (
            "Which OSPF network type elects a DR/BDR?",
            ["Broadcast", "Point-to-point", "Point-to-multipoint", "Loopback only"],
            "Broadcast",
            "OSPF elects a DR/BDR on broadcast multi-access networks.",
            "DR/BDR elections occur on broadcast networks.",
        ),
        (
            "Which RIP version supports VLSM and classless routing?",
            ["RIPv2", "RIPv1", "RIPng only", "None of them"],
            "RIPv2",
            "RIPv2 supports VLSM and classless updates.",
            "RIPv2 is classless.",
        ),
        (
            "Which OSPF LSA type describes the router and its links?",
            ["Type 1 (Router LSA)", "Type 2 (Network LSA)", "Type 3 (Summary LSA)", "Type 5 (External LSA)"],
            "Type 1 (Router LSA)",
            "Type 1 LSAs describe a router and its connected links.",
            "Type 1 = Router LSA.",
        ),
        (
            "What is a common administrative distance for OSPF?",
            ["110", "90", "120", "200"],
            "110",
            "OSPF typically has an administrative distance of 110.",
            "OSPF AD = 110.",
        ),
        (
            "What is a common administrative distance for BGP (eBGP)?",
            ["20", "110", "90", "200"],
            "20",
            "eBGP typically has an administrative distance of 20.",
            "eBGP AD = 20.",
        ),
        (
            "What is a common administrative distance for RIP?",
            ["120", "110", "90", "200"],
            "120",
            "RIP typically has an administrative distance of 120.",
            "RIP AD = 120.",
        ),
        (
            "Which OSPF area type blocks external LSAs (Type 5)?",
            ["Stub area", "Backbone area", "Transit area", "Standard area"],
            "Stub area",
            "Stub areas do not allow Type 5 LSAs.",
            "Stub areas block Type 5 LSAs.",
        ),
        (
            "What is a route reflector used for in BGP?",
            ["Reduce full-mesh iBGP requirements", "Encrypt BGP sessions", "Replace eBGP", "Increase OSPF cost"],
            "Reduce full-mesh iBGP requirements",
            "Route reflectors allow iBGP scaling without full mesh.",
            "Route reflectors scale iBGP.",
        ),
        (
            "Which protocol is commonly used between ISPs for Internet routing?",
            ["BGP", "OSPF", "RIP", "EIGRP"],
            "BGP",
            "BGP is the standard inter-domain routing protocol.",
            "BGP is used between ISPs.",
        ),
        (
            "Which BGP attribute is preferred when selecting the best path?",
            ["Highest Local Preference", "Highest MED", "Longest AS_PATH", "Highest Origin code"],
            "Highest Local Preference",
            "Local Preference is evaluated early and higher is preferred.",
            "Higher Local Preference wins.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(
            questions,
            id_offset,
            "Routing protocols such as OSPF, BGP, RIP",
            level,
            question,
            choices,
            correct,
            explanation,
            memory_tip,
        )
    return questions


def stp_questions_v4(level, id_offset):
    items = [
        (
            "What is the default STP max age timer?",
            ["20 seconds", "2 seconds", "15 seconds", "30 seconds"],
            "20 seconds",
            "Max age is the time a switch waits before discarding old BPDU info.",
            "Default max age = 20 seconds.",
        ),
        (
            "Which RSTP role replaces the blocking port in classic STP?",
            ["Alternate port", "Root port", "Designated port", "Disabled port"],
            "Alternate port",
            "RSTP uses alternate ports as backups to the root port.",
            "Alternate port = backup path.",
        ),
        (
            "What does BPDU Guard protect against?",
            [
                "Switches being connected to edge ports",
                "VLAN hopping",
                "Routing loops",
                "IP spoofing",
            ],
            "Switches being connected to edge ports",
            "BPDU Guard shuts down edge ports that receive BPDUs.",
            "BPDU Guard blocks BPDUs on edge ports.",
        ),
        (
            "What is the purpose of Root Guard?",
            [
                "Prevent a port from becoming a root port",
                "Disable STP on a port",
                "Encrypt BPDUs",
                "Enable PortFast on trunks",
            ],
            "Prevent a port from becoming a root port",
            "Root Guard keeps the current root by blocking superior BPDUs.",
            "Root Guard prevents unexpected root elections.",
        ),
        (
            "Which STP port state learns MAC addresses but does not forward frames?",
            ["Learning", "Listening", "Blocking", "Forwarding"],
            "Learning",
            "Learning state builds the MAC table without forwarding data.",
            "Learning builds MAC table without forwarding.",
        ),
        (
            "Which port is selected as the root port?",
            [
                "The port with the lowest path cost to the root bridge",
                "The highest numbered port",
                "The port with the highest priority",
                "The port with the lowest MAC address only",
            ],
            "The port with the lowest path cost to the root bridge",
            "Root ports provide the best path to the root bridge.",
            "Root port = lowest cost path.",
        ),
        (
            "What does Loop Guard prevent?",
            [
                "Alternate ports from transitioning to forwarding when BPDUs stop",
                "Root bridge elections",
                "VLAN misconfigurations",
                "Link aggregation failures",
            ],
            "Alternate ports from transitioning to forwarding when BPDUs stop",
            "Loop Guard prevents loops caused by unidirectional link failures.",
            "Loop Guard blocks ports if BPDUs stop.",
        ),
        (
            "What does the STP hello timer control?",
            [
                "How often BPDUs are sent by the root",
                "How long MAC addresses stay in the table",
                "How long ports stay in learning",
                "How long the switch waits before becoming root",
            ],
            "How often BPDUs are sent by the root",
            "The hello timer defines the BPDU send interval.",
            "Hello timer = BPDU interval.",
        ),
        (
            "Which STP variant supports faster convergence than 802.1D?",
            ["RSTP (802.1w)", "PVST only", "802.1D", "STP has no variants"],
            "RSTP (802.1w)",
            "RSTP improves convergence over classic STP.",
            "RSTP converges faster than 802.1D.",
        ),
        (
            "What is the effect of disabling STP on redundant Layer 2 links?",
            [
                "It can cause switching loops and broadcast storms",
                "It improves convergence",
                "It increases security",
                "It enables routing between VLANs",
            ],
            "It can cause switching loops and broadcast storms",
            "STP prevents loops; disabling it risks broadcast storms.",
            "Disabling STP can create loops.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "Switching and STP", level, question, choices, correct, explanation, memory_tip)
    return questions


def nat_questions_v4(level, id_offset):
    items = [
        (
            "Which NAT term is the public IP of the external host?",
            ["Outside global", "Outside local", "Inside global", "Inside local"],
            "Outside global",
            "Outside global is the real public address of the external host.",
            "Outside global = public address of outside host.",
        ),
        (
            "Which NAT term is the external host address as seen from inside?",
            ["Outside local", "Outside global", "Inside local", "Inside global"],
            "Outside local",
            "Outside local is how the inside network sees the outside host.",
            "Outside local = external host as seen internally.",
        ),
        (
            "PAT allows many internal hosts to share one public IP by using:",
            ["Different source ports", "Different MAC addresses", "Different VLANs", "Different subnet masks"],
            "Different source ports",
            "PAT uses port numbers to distinguish sessions.",
            "PAT uses port numbers to share one IP.",
        ),
        (
            "Which NAT type is best when you have a small pool of public IPs?",
            ["Dynamic NAT", "Static NAT", "No NAT", "NAT66"],
            "Dynamic NAT",
            "Dynamic NAT uses a pool and maps addresses as needed.",
            "Dynamic NAT uses a public IP pool.",
        ),
        (
            "Which translation occurs for traffic leaving the inside network with SNAT?",
            ["Source IP is translated to a public IP", "Destination IP is translated", "TTL is changed only", "MAC address is translated only"],
            "Source IP is translated to a public IP",
            "SNAT changes the source IP on outbound traffic.",
            "SNAT translates the source IP.",
        ),
        (
            "Which translation occurs for inbound traffic to an internal server using port forwarding?",
            ["Destination IP and/or port is translated", "Source IP is translated only", "No translation occurs", "TTL is translated"],
            "Destination IP and/or port is translated",
            "Port forwarding is a DNAT function to reach internal services.",
            "Port forwarding translates destination IP/port.",
        ),
        (
            "What is one drawback of NAT for end-to-end connectivity?",
            ["It breaks end-to-end addressing", "It increases MTU", "It eliminates routing", "It speeds up DNS"],
            "It breaks end-to-end addressing",
            "NAT can complicate protocols that rely on end-to-end visibility.",
            "NAT breaks end-to-end addressing.",
        ),
        (
            "Which protocol can be impacted by NAT due to embedded IPs in payloads?",
            ["SIP", "ARP", "ICMP only", "DNS only"],
            "SIP",
            "Some protocols embed IPs in payloads and require NAT helpers.",
            "SIP often needs NAT helpers.",
        ),
        (
            "What does NAT64 enable?",
            ["IPv6 clients to reach IPv4 services", "IPv4 clients to reach IPv6-only services", "IPv4-only routing", "Layer 2 tunneling"],
            "IPv6 clients to reach IPv4 services",
            "NAT64 translates IPv6 to IPv4 for connectivity.",
            "NAT64 = IPv6 to IPv4 access.",
        ),
        (
            "What does a NAT translation timeout control?",
            ["How long idle mappings are kept", "How long BGP routes stay", "How long DNS caches answers", "How long VLANs remain active"],
            "How long idle mappings are kept",
            "NAT timeouts remove idle entries to free resources.",
            "Timeouts expire idle NAT mappings.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "NAT", level, question, choices, correct, explanation, memory_tip)
    return questions


def acl_questions_v4(level, id_offset):
    items = [
        (
            "What does `permit icmp any any` allow?",
            ["All ICMP traffic", "Only echo requests", "Only echo replies", "Only TCP traffic"],
            "All ICMP traffic",
            "The rule permits all ICMP types and codes by default.",
            "permit icmp any any allows all ICMP.",
        ),
        (
            "Which ACL statement blocks HTTP traffic to server 10.1.1.20?",
            [
                "deny tcp any host 10.1.1.20 eq 80",
                "deny ip any any eq 80",
                "deny tcp host 10.1.1.20 any eq 80",
                "deny udp any host 10.1.1.20 eq 80",
            ],
            "deny tcp any host 10.1.1.20 eq 80",
            "HTTP uses TCP port 80 to the destination server.",
            "Block TCP 80 to the server.",
        ),
        (
            "Which ACL statement permits SSH to 10.1.1.10 from 10.1.2.0/24?",
            [
                "permit tcp 10.1.2.0 0.0.0.255 host 10.1.1.10 eq 22",
                "permit tcp 10.1.1.10 0.0.0.255 host 10.1.2.0 eq 22",
                "permit udp 10.1.2.0 0.0.0.255 host 10.1.1.10 eq 22",
                "permit ip 10.1.2.0 0.0.0.255 host 10.1.1.10",
            ],
            "permit tcp 10.1.2.0 0.0.0.255 host 10.1.1.10 eq 22",
            "SSH uses TCP 22 and the destination is the server.",
            "Allow TCP 22 from 10.1.2.0/24 to the server.",
        ),
        (
            "What is the wildcard mask for 192.168.10.0/24?",
            ["0.0.0.255", "0.0.255.255", "0.0.0.15", "0.0.0.63"],
            "0.0.0.255",
            "Wildcard masks are the inverse of subnet masks.",
            "/24 mask 255.255.255.0 -> wildcard 0.0.0.255.",
        ),
        (
            "Where should a standard ACL generally be placed?",
            ["Close to the destination", "Close to the source", "On the core only", "On access ports only"],
            "Close to the destination",
            "Standard ACLs match only source, so place them near the destination.",
            "Standard ACLs go near the destination.",
        ),
        (
            "Where should an extended ACL generally be placed?",
            ["Close to the source", "Close to the destination", "On the core only", "On access ports only"],
            "Close to the source",
            "Extended ACLs can be placed near the source to stop unwanted traffic early.",
            "Extended ACLs go near the source.",
        ),
        (
            "What does `deny ip any any log` do?",
            [
                "Drops all IP traffic and logs matches",
                "Allows all IP traffic and logs matches",
                "Only logs and permits",
                "Disables the ACL",
            ],
            "Drops all IP traffic and logs matches",
            "This denies all IP traffic and logs the match.",
            "deny ip any any log = drop and log all IP traffic.",
        ),
        (
            "What does an implicit deny mean?",
            [
                "Any unmatched traffic is dropped",
                "Any unmatched traffic is permitted",
                "Only ICMP is dropped",
                "ACLs are ignored",
            ],
            "Any unmatched traffic is dropped",
            "ACLs end with an implicit deny unless a permit matches.",
            "Implicit deny drops unmatched traffic.",
        ),
        (
            "Which ACL feature improves documentation without affecting behavior?",
            ["remark", "log", "sequence", "time-range"],
            "remark",
            "Remarks add comments to ACLs for clarity.",
            "remark adds a comment only.",
        ),
        (
            "Which ACL entry matches any IP address?",
            ["any", "host 0.0.0.0", "0.0.0.0 255.255.255.255", "255.255.255.255 0.0.0.0"],
            "any",
            "The keyword 'any' matches all IP addresses.",
            "any = match all IPs.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "ACLs", level, question, choices, correct, explanation, memory_tip)
    return questions


def dns_questions_v4(level, id_offset):
    items = [
        (
            "Which DNS record provides the authoritative servers for a domain?",
            ["NS", "A", "MX", "TXT"],
            "NS",
            "NS records list the authoritative name servers for a zone.",
            "NS records list authoritative servers.",
        ),
        (
            "What does the SOA record contain?",
            [
                "Primary name server and zone parameters",
                "Mail server priority",
                "IPv6 address",
                "A service port",
            ],
            "Primary name server and zone parameters",
            "SOA holds the primary server and zone settings like serial and timers.",
            "SOA = zone authority info.",
        ),
        (
            "What is DNS recursion?",
            [
                "Resolver queries multiple servers to find the final answer",
                "A server only gives referrals",
                "A client always uses cache",
                "A server never uses cache",
            ],
            "Resolver queries multiple servers to find the final answer",
            "Recursive resolvers follow referrals until the answer is found.",
            "Recursion = resolver gets the final answer.",
        ),
        (
            "Which record type can be used to alias one hostname to another?",
            ["CNAME", "A", "PTR", "MX"],
            "CNAME",
            "CNAME records point one hostname to another.",
            "CNAME = alias record.",
        ),
        (
            "What does TTL control in DNS?",
            [
                "How long a record is cached",
                "How long a query can run",
                "How long a server stays online",
                "How long the zone exists",
            ],
            "How long a record is cached",
            "TTL specifies how long resolvers can cache a response.",
            "TTL = cache lifetime.",
        ),
        (
            "Which transport is typically used for DNS zone transfers?",
            ["TCP", "UDP", "ICMP", "HTTP"],
            "TCP",
            "Zone transfers use TCP for reliability.",
            "Zone transfers use TCP.",
        ),
        (
            "What is a DNS forwarder?",
            [
                "A server that forwards queries to another DNS server",
                "A server that hosts authoritative zones",
                "A tool that encrypts DNS",
                "A server that blocks all queries",
            ],
            "A server that forwards queries to another DNS server",
            "Forwarders send queries upstream instead of resolving directly.",
            "Forwarders pass queries upstream.",
        ),
        (
            "What is the purpose of reverse DNS?",
            [
                "Map IP addresses back to hostnames",
                "Map hostnames to IPs",
                "Encrypt DNS responses",
                "Increase TTL values",
            ],
            "Map IP addresses back to hostnames",
            "Reverse lookups use PTR records to map IPs to names.",
            "Reverse DNS maps IP -> name.",
        ),
        (
            "Which record type is used to store arbitrary text data?",
            ["TXT", "A", "MX", "SRV"],
            "TXT",
            "TXT records store arbitrary text strings, often for verification.",
            "TXT stores text data.",
        ),
        (
            "What does a DNS cache poisoning attack attempt to do?",
            [
                "Insert false DNS data into a resolver cache",
                "Disable DNS recursion",
                "Encrypt DNS responses",
                "Block all DNS queries",
            ],
            "Insert false DNS data into a resolver cache",
            "Poisoning attempts to trick clients into using malicious records.",
            "Cache poisoning inserts false DNS data.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "DNS", level, question, choices, correct, explanation, memory_tip)
    return questions


def dhcp_questions_v4(level, id_offset):
    items = [
        (
            "Which DHCP option provides the default gateway?",
            ["Option 3", "Option 6", "Option 15", "Option 66"],
            "Option 3",
            "Option 3 provides the default gateway address.",
            "Option 3 = default gateway.",
        ),
        (
            "Which DHCP option provides DNS server addresses?",
            ["Option 6", "Option 3", "Option 15", "Option 43"],
            "Option 6",
            "Option 6 supplies DNS server IPs.",
            "Option 6 = DNS servers.",
        ),
        (
            "Which DHCP option provides the DNS domain name?",
            ["Option 15", "Option 6", "Option 3", "Option 66"],
            "Option 15",
            "Option 15 provides the domain name.",
            "Option 15 = domain name.",
        ),
        (
            "What does a DHCP server do after receiving a DHCPDISCOVER?",
            ["Sends a DHCPOFFER", "Sends a DHCPACK", "Sends a DHCPRELEASE", "Sends a DHCPDECLINE"],
            "Sends a DHCPOFFER",
            "Servers respond to DISCOVER with an OFFER.",
            "DISCOVER -> OFFER.",
        ),
        (
            "What does a DHCP client send to accept an offered address?",
            ["DHCPREQUEST", "DHCPOFFER", "DHCPACK", "DHCPNACK"],
            "DHCPREQUEST",
            "Clients request the offered IP with DHCPREQUEST.",
            "REQUEST accepts the offered IP.",
        ),
        (
            "Which device feature forwards DHCP broadcasts across subnets?",
            ["DHCP relay (IP helper)", "DNS forwarder", "NAT", "STP"],
            "DHCP relay (IP helper)",
            "Relays forward DHCP messages across routed networks.",
            "DHCP relay forwards broadcasts across subnets.",
        ),
        (
            "What is the purpose of DHCP lease time?",
            [
                "Defines how long an IP address is valid",
                "Defines how long DNS records live",
                "Defines how long routing tables update",
                "Defines how long VLANs remain active",
            ],
            "Defines how long an IP address is valid",
            "Lease time controls IP address validity before renewal.",
            "Lease time = address validity window.",
        ),
        (
            "Which DHCP message tells the client to restart the process?",
            ["DHCPNACK", "DHCPACK", "DHCPINFORM", "DHCPOFFER"],
            "DHCPNACK",
            "NACK indicates the request is invalid and the client must restart.",
            "NACK = restart DHCP process.",
        ),
        (
            "What is a DHCP reservation used for?",
            [
                "Ensure a device always receives the same IP",
                "Assign random IPs per reboot",
                "Disable DHCP for a client",
                "Encrypt DHCP traffic",
            ],
            "Ensure a device always receives the same IP",
            "Reservations map a MAC address to a fixed IP.",
            "Reservation = fixed IP for a device.",
        ),
        (
            "What address range indicates APIPA?",
            ["169.254.0.0/16", "192.168.0.0/16", "10.0.0.0/8", "172.16.0.0/12"],
            "169.254.0.0/16",
            "APIPA is used when DHCP fails and assigns 169.254.0.0/16.",
            "APIPA = 169.254.0.0/16.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "DHCP", level, question, choices, correct, explanation, memory_tip)
    return questions


def vpn_questions_v4(level, id_offset):
    items = [
        (
            "Which protocol is commonly used to establish IPsec VPN tunnels?",
            ["IKE", "BGP", "RIP", "HTTP"],
            "IKE",
            "IKE handles key exchange and IPsec SA negotiation.",
            "IKE negotiates IPsec tunnels.",
        ),
        (
            "What does ESP provide in IPsec?",
            ["Confidentiality and integrity", "Only integrity", "Only encryption of headers", "No security"],
            "Confidentiality and integrity",
            "ESP provides encryption and integrity protection.",
            "ESP provides encryption and integrity.",
        ),
        (
            "What does AH provide in IPsec?",
            ["Integrity and authentication only", "Confidentiality only", "Full encryption", "No security"],
            "Integrity and authentication only",
            "AH provides integrity but does not encrypt payloads.",
            "AH = integrity without encryption.",
        ),
        (
            "Which VPN type is best for connecting two offices?",
            ["Site-to-site VPN", "Remote access VPN", "SSL proxy", "Port forwarding"],
            "Site-to-site VPN",
            "Site-to-site VPNs connect networks securely over the Internet.",
            "Site-to-site connects networks.",
        ),
        (
            "Which VPN type is best for individual users connecting remotely?",
            ["Remote access VPN", "Site-to-site VPN", "VLAN VPN", "Routing VPN"],
            "Remote access VPN",
            "Remote access VPNs are built for individual user access.",
            "Remote access = user-to-network VPN.",
        ),
        (
            "Which port is commonly used by SSL VPNs?",
            ["443", "500", "1701", "1194"],
            "443",
            "SSL VPNs run over HTTPS, which uses TCP 443.",
            "SSL VPNs use TCP 443.",
        ),
        (
            "Which protocol encapsulates traffic but does not encrypt it by default?",
            ["GRE", "IPsec", "SSL", "SSH"],
            "GRE",
            "GRE provides encapsulation only; it has no built-in encryption.",
            "GRE = encapsulation only.",
        ),
        (
            "What is a common reason to disable split tunneling?",
            [
                "Force all client traffic through the corporate security stack",
                "Increase local Internet speed",
                "Reduce VPN bandwidth usage",
                "Enable VLAN tagging",
            ],
            "Force all client traffic through the corporate security stack",
            "Full tunneling ensures all traffic is inspected and controlled.",
            "Disable split tunneling to force full inspection.",
        ),
        (
            "Which UDP port is used by IKE for initial IPsec negotiation?",
            ["500", "4500", "1701", "1194"],
            "500",
            "IKE uses UDP 500; NAT-T uses UDP 4500.",
            "IKE uses UDP 500.",
        ),
        (
            "What does NAT-T (NAT Traversal) do for IPsec?",
            [
                "Encapsulates IPsec in UDP to pass through NAT devices",
                "Encrypts DNS queries",
                "Replaces IKE with SSL",
                "Disables authentication",
            ],
            "Encapsulates IPsec in UDP to pass through NAT devices",
            "NAT-T allows IPsec traffic to traverse NAT by using UDP.",
            "NAT-T encapsulates IPsec in UDP.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "VPN", level, question, choices, correct, explanation, memory_tip)
    return questions


def security_questions_v4(level, id_offset):
    items = [
        (
            "What is a firewall?",
            [
                "A device or software that filters traffic based on rules",
                "A routing protocol",
                "A DNS server",
                "A VLAN feature",
            ],
            "A device or software that filters traffic based on rules",
            "Firewalls enforce security policies by allowing or blocking traffic.",
            "Firewalls filter traffic based on rules.",
        ),
        (
            "What is IDS primarily used for?",
            [
                "Detecting suspicious activity",
                "Blocking all inbound traffic",
                "Replacing encryption",
                "Assigning IP addresses",
            ],
            "Detecting suspicious activity",
            "IDS systems alert on potential threats.",
            "IDS detects suspicious activity.",
        ),
        (
            "What is IPS primarily used for?",
            [
                "Detecting and blocking malicious traffic",
                "Routing between VLANs",
                "Assigning IP addresses",
                "Encrypting DNS",
            ],
            "Detecting and blocking malicious traffic",
            "IPS can actively stop traffic identified as malicious.",
            "IPS detects and blocks attacks.",
        ),
        (
            "What is MFA?",
            [
                "Using two or more factors for authentication",
                "A routing protocol",
                "A VLAN feature",
                "A firewall rule",
            ],
            "Using two or more factors for authentication",
            "MFA strengthens authentication with multiple factors.",
            "MFA = multiple authentication factors.",
        ),
        (
            "Which of these is an example of something you have (authentication factor)?",
            ["Hardware token", "Password", "Fingerprint", "PIN"],
            "Hardware token",
            "Tokens are a possession factor, unlike passwords or biometrics.",
            "Token = something you have.",
        ),
        (
            "What is phishing?",
            [
                "Tricking users into revealing sensitive information",
                "Encrypting data with a public key",
                "Scanning a network for open ports",
                "Segmenting VLANs",
            ],
            "Tricking users into revealing sensitive information",
            "Phishing uses deception to steal credentials or data.",
            "Phishing targets users with deception.",
        ),
        (
            "What is the principle of least privilege?",
            [
                "Grant only the minimum access required",
                "Grant admin access by default",
                "Allow all outbound traffic",
                "Disable authentication",
            ],
            "Grant only the minimum access required",
            "Least privilege limits access to reduce risk.",
            "Least privilege = minimal required access.",
        ),
        (
            "What is a common goal of network segmentation?",
            [
                "Limit lateral movement and contain breaches",
                "Increase broadcast storms",
                "Disable routing",
                "Eliminate the need for ACLs",
            ],
            "Limit lateral movement and contain breaches",
            "Segmentation reduces the impact of a compromise.",
            "Segmentation limits lateral movement.",
        ),
        (
            "What is the purpose of security patching?",
            [
                "Fix known vulnerabilities",
                "Increase routing speed",
                "Disable encryption",
                "Reduce VLAN count",
            ],
            "Fix known vulnerabilities",
            "Patching closes known security holes.",
            "Patching fixes known vulnerabilities.",
        ),
        (
            "What does confidentiality mean in the CIA triad?",
            [
                "Information is accessible only to authorized users",
                "Information is always available",
                "Information cannot be modified",
                "Information is always public",
            ],
            "Information is accessible only to authorized users",
            "Confidentiality prevents unauthorized disclosure.",
            "Confidentiality = authorized access only.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "Network security basics", level, question, choices, correct, explanation, memory_tip)
    return questions


def wireshark_questions_v4(level, id_offset):
    items = [
        (
            "Which display filter shows HTTP traffic?",
            ["http", "tcp.port == 443", "udp.port == 53", "icmp"],
            "http",
            "The display filter `http` shows HTTP traffic.",
            "Use `http` to filter HTTP traffic.",
        ),
        (
            "Which display filter shows traffic to or from port 22?",
            ["tcp.port == 22", "udp.port == 22", "ip.addr == 22", "eth.port == 22"],
            "tcp.port == 22",
            "SSH uses TCP port 22.",
            "TCP 22 = SSH.",
        ),
        (
            "Which field shows the TCP sequence number?",
            ["Sequence Number", "Acknowledgment Number", "Window Size", "TTL"],
            "Sequence Number",
            "The TCP header includes a sequence number field.",
            "TCP header contains the sequence number.",
        ),
        (
            "Which protocol uses UDP port 123?",
            ["NTP", "DNS", "SNMP", "DHCP"],
            "NTP",
            "NTP uses UDP 123.",
            "NTP = UDP 123.",
        ),
        (
            "Which display filter shows only SYN packets?",
            ["tcp.flags.syn == 1 and tcp.flags.ack == 0", "tcp.flags.ack == 1", "udp", "arp"],
            "tcp.flags.syn == 1 and tcp.flags.ack == 0",
            "SYN packets have SYN set and ACK not set.",
            "SYN packets: syn=1, ack=0.",
        ),
        (
            "Which tool shows packet timing and throughput over time?",
            ["I/O Graphs", "Protocol Hierarchy", "Conversations", "Expert Info"],
            "I/O Graphs",
            "I/O Graphs visualize traffic over time.",
            "I/O Graphs show traffic over time.",
        ),
        (
            "Which filter would show only DHCP traffic?",
            ["udp.port == 67 || udp.port == 68", "tcp.port == 67", "udp.port == 53", "ip.addr == 67"],
            "udp.port == 67 || udp.port == 68",
            "DHCP uses UDP ports 67 and 68.",
            "DHCP = UDP 67/68.",
        ),
        (
            "What does an HTTP 404 status code indicate?",
            ["Resource not found", "OK", "Server error", "Unauthorized"],
            "Resource not found",
            "HTTP 404 means the requested resource does not exist.",
            "HTTP 404 = not found.",
        ),
        (
            "Which layer does Wireshark primarily analyze?",
            ["All layers with protocol decoding", "Only Layer 1", "Only Layer 3", "Only Layer 7"],
            "All layers with protocol decoding",
            "Wireshark can decode protocols across multiple layers.",
            "Wireshark analyzes multiple layers.",
        ),
        (
            "What does a TCP RST flag typically indicate?",
            [
                "The connection was reset or refused",
                "Normal connection close",
                "A retransmission",
                "A VLAN change",
            ],
            "The connection was reset or refused",
            "RST indicates an abrupt termination or refusal.",
            "RST = connection reset or refused.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "Wireshark and packet analysis", level, question, choices, correct, explanation, memory_tip)
    return questions


def troubleshooting_questions_v4(level, id_offset):
    items = [
        (
            "Users cannot access a website by name but can by IP. Likely cause?",
            ["DNS issue", "Routing loop", "Bad cable", "Wrong VLAN"],
            "DNS issue",
            "If IP works but name fails, DNS is likely the problem.",
            "Name resolution failures point to DNS.",
        ),
        (
            "A host cannot reach any remote networks. What should you check first?",
            ["Default gateway", "DNS server", "Switch port speed", "DHCP scope"],
            "Default gateway",
            "Without a default gateway, a host cannot reach remote networks.",
            "Default gateway is required for remote access.",
        ),
        (
            "A trunk link comes up but only the native VLAN works. Likely issue?",
            ["Allowed VLAN list missing other VLANs", "STP PortFast disabled", "DNS failure", "DHCP scope exhausted"],
            "Allowed VLAN list missing other VLANs",
            "If only native VLAN works, other VLANs may not be allowed on the trunk.",
            "Check the trunk allowed VLAN list.",
        ),
        (
            "A user gets an IP but no Internet access. Local traffic works. Likely cause?",
            ["Missing default route or NAT", "DNS server failure", "Duplex mismatch", "Bad cable"],
            "Missing default route or NAT",
            "Internet access often requires a default route and NAT.",
            "Check default route/NAT for Internet access.",
        ),
        (
            "A switch shows a port flapping up/down repeatedly. Likely cause?",
            ["Bad cable or hardware", "Wrong VLAN", "DNS issue", "Routing loop"],
            "Bad cable or hardware",
            "Physical issues often cause link flaps.",
            "Link flaps usually indicate cabling or hardware issues.",
        ),
        (
            "A router's CPU spikes when enabling a new routing protocol. Likely cause?",
            ["Routing loop or excessive updates", "Bad DNS server", "Wrong VLAN", "Duplex mismatch"],
            "Routing loop or excessive updates",
            "Routing loops or massive updates can spike CPU.",
            "Routing loops/updates can spike CPU.",
        ),
        (
            "A user can reach the gateway but not other subnets. Likely issue?",
            ["Missing routes on the router", "Bad DNS", "Switch port down", "IP conflict"],
            "Missing routes on the router",
            "If only the gateway is reachable, routing beyond may be missing.",
            "Missing routes can block other subnets.",
        ),
        (
            "A server is reachable internally but not from the Internet. Likely cause?",
            ["Missing or incorrect port forwarding/NAT", "Wrong VLAN", "DNS cache", "Bad subnet mask"],
            "Missing or incorrect port forwarding/NAT",
            "Inbound Internet access requires proper NAT/port forwarding.",
            "Check NAT/port forwarding for Internet access.",
        ),
        (
            "Users report slow network performance during peak hours. Likely cause?",
            ["Congestion or oversubscription", "DNS failure", "STP loop", "Bad IP address"],
            "Congestion or oversubscription",
            "Heavy usage can cause congestion and slow throughput.",
            "Congestion can cause slow performance.",
        ),
        (
            "A host shows duplicate IP warnings. Likely cause?",
            ["Two devices configured with the same IP", "DHCP scope too large", "Wrong DNS server", "Bad cable"],
            "Two devices configured with the same IP",
            "Duplicate IPs occur when two devices share the same address.",
            "Duplicate IP = two devices using same address.",
        ),
    ]
    questions = []
    for question, choices, correct, explanation, memory_tip in items:
        add_mcq(questions, id_offset, "Troubleshooting", level, question, choices, correct, explanation, memory_tip)
    return questions


def questions_for_topic(topic, level, batch, id_offset):
    if topic == "Subnetting":
        if batch == 1:
            return subnetting_questions_v1(level, id_offset)
        if batch == 2:
            return subnetting_questions_v2(level, id_offset)
        if batch == 3:
            return subnetting_questions_v3(level, id_offset)
        return subnetting_questions_v4(level, id_offset)
    if topic == "VLANs":
        if batch == 1:
            return vlan_questions_v1(level, id_offset)
        if batch == 2:
            return vlan_questions_v2(level, id_offset)
        if batch == 3:
            return vlan_questions_v3(level, id_offset)
        return vlan_questions_v4(level, id_offset)
    if topic == "Routing protocols such as OSPF, BGP, RIP":
        if batch == 1:
            return routing_questions_v1(level, id_offset)
        if batch == 2:
            return routing_questions_v2(level, id_offset)
        if batch == 3:
            return routing_questions_v3(level, id_offset)
        return routing_questions_v4(level, id_offset)
    if topic == "Switching and STP":
        if batch == 1:
            return stp_questions_v1(level, id_offset)
        if batch == 2:
            return stp_questions_v2(level, id_offset)
        if batch == 3:
            return stp_questions_v3(level, id_offset)
        return stp_questions_v4(level, id_offset)
    if topic == "NAT":
        if batch == 1:
            return nat_questions_v1(level, id_offset)
        if batch == 2:
            return nat_questions_v2(level, id_offset)
        if batch == 3:
            return nat_questions_v3(level, id_offset)
        return nat_questions_v4(level, id_offset)
    if topic == "ACLs":
        if batch == 1:
            return acl_questions_v1(level, id_offset)
        if batch == 2:
            return acl_questions_v2(level, id_offset)
        if batch == 3:
            return acl_questions_v3(level, id_offset)
        return acl_questions_v4(level, id_offset)
    if topic == "DNS":
        if batch == 1:
            return dns_questions_v1(level, id_offset)
        if batch == 2:
            return dns_questions_v2(level, id_offset)
        if batch == 3:
            return dns_questions_v3(level, id_offset)
        return dns_questions_v4(level, id_offset)
    if topic == "DHCP":
        if batch == 1:
            return dhcp_questions_v1(level, id_offset)
        if batch == 2:
            return dhcp_questions_v2(level, id_offset)
        if batch == 3:
            return dhcp_questions_v3(level, id_offset)
        return dhcp_questions_v4(level, id_offset)
    if topic == "VPN":
        if batch == 1:
            return vpn_questions_v1(level, id_offset)
        if batch == 2:
            return vpn_questions_v2(level, id_offset)
        if batch == 3:
            return vpn_questions_v3(level, id_offset)
        return vpn_questions_v4(level, id_offset)
    if topic == "Network security basics":
        if batch == 1:
            return security_questions_v1(level, id_offset)
        if batch == 2:
            return security_questions_v2(level, id_offset)
        if batch == 3:
            return security_questions_v3(level, id_offset)
        return security_questions_v4(level, id_offset)
    if topic == "Wireshark and packet analysis":
        if batch == 1:
            return wireshark_questions_v1(level, id_offset)
        if batch == 2:
            return wireshark_questions_v2(level, id_offset)
        if batch == 3:
            return wireshark_questions_v3(level, id_offset)
        return wireshark_questions_v4(level, id_offset)
    if topic == "Troubleshooting":
        if batch == 1:
            return troubleshooting_questions_v1(level, id_offset)
        if batch == 2:
            return troubleshooting_questions_v2(level, id_offset)
        if batch == 3:
            return troubleshooting_questions_v3(level, id_offset)
        return troubleshooting_questions_v4(level, id_offset)
    raise ValueError(f"Unknown topic: {topic}")


def generate_batch(batch):
    if batch not in (1, 2, 3, 4):
        raise ValueError("Only batch 1, 2, 3, or 4 is supported right now.")
    questions = []
    id_offset = (batch - 1) * 10
    for topic in TOPICS:
        for level in LEVELS:
            topic_questions = questions_for_topic(topic, level, batch, id_offset)
            if len(topic_questions) != 10:
                raise ValueError(
                    f"Expected 10 questions for {topic} {level} batch {batch}, got {len(topic_questions)}"
                )
            questions.extend(topic_questions)

    return {
        "meta": {
            "generatedAt": now_iso(),
            "batch": batch,
            "batchSize": len(questions),
            "topics": len(TOPICS),
            "levels": len(LEVELS),
        },
        "questions": questions,
    }


def merge_batches(existing, new_data, batch):
    existing_questions = existing.get("questions", [])
    new_questions = new_data.get("questions", [])

    existing_ids = {q["id"] for q in existing_questions}
    for q in new_questions:
        if q["id"] in existing_ids:
            raise ValueError(f"Duplicate question id detected: {q['id']}")

    merged_questions = existing_questions + new_questions

    meta = existing.get("meta", {})
    batches = set()
    if isinstance(meta.get("batches"), list):
        batches.update(meta["batches"])
    if isinstance(meta.get("batch"), int):
        batches.add(meta["batch"])
    batches.add(batch)

    merged_meta = {
        "generatedAt": now_iso(),
        "batch": batch,
        "batchSize": len(new_questions),
        "totalQuestions": len(merged_questions),
        "batches": sorted(batches),
        "topics": len(TOPICS),
        "levels": len(LEVELS),
    }

    return {"meta": merged_meta, "questions": merged_questions}


def main():
    parser = argparse.ArgumentParser(description="Generate NetTrainer question bank batches.")
    parser.add_argument("--batch", type=int, default=1, help="Batch number (1 or 2)")
    parser.add_argument("--append", action="store_true", help="Append to existing questionBank.json")
    parser.add_argument(
        "--output",
        default="/Users/logicalzee/Documents/NetTrainer/server/questionBank.json",
        help="Output path for questionBank.json",
    )
    args = parser.parse_args()

    new_data = generate_batch(args.batch)

    if args.append and os.path.exists(args.output):
        with open(args.output, "r") as f:
            existing = json.load(f)
        merged = merge_batches(existing, new_data, args.batch)
        with open(args.output, "w") as f:
            json.dump(merged, f, indent=2)
        print(f"Appended batch {args.batch}. Total questions: {len(merged['questions'])}.")
    else:
        with open(args.output, "w") as f:
            json.dump(new_data, f, indent=2)
        print(f"Wrote {len(new_data['questions'])} questions to {args.output}.")


if __name__ == "__main__":
    main()
