---
id: note_course_networks_ipv4_forwarding
title: IPv4 prefixes and packet forwarding
graph: cs
course_code: CSX20
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: ipv4_subnetting_cidr, w: 0.40}
  - {skill: ip_forwarding_datagram, w: 0.45}
  - {skill: lan_ethernet_switching, w: 0.15}
sources:
  - title: Classless Inter-Domain Routing
    url: https://en.wikipedia.org/wiki/Classless_Inter-Domain_Routing
    licence: CC BY-SA 4.0
  - title: Longest prefix match
    url: https://en.wikipedia.org/wiki/Longest_prefix_match
    licence: CC BY-SA 4.0
  - title: Address Resolution Protocol
    url: https://en.wikipedia.org/wiki/Address_Resolution_Protocol
    licence: CC BY-SA 4.0
---

An IPv4 address has 32 bits. In a Classless Inter-Domain Routing (CIDR) prefix, the number after the slash tells you how many leading bits are fixed. For example, /26 fixes 26 bits and leaves six variable bits, covering 64 addresses. To find the network address, clear the variable bits. For a conventional broadcast subnet, all-zero host bits identify the network and all-one host bits identify the directed broadcast address. /31 point-to-point links and /32 host routes have different uses.

## Choose the route, then deliver the frame

A router checks which destinations match each routing prefix. It picks the matching entry with the longest prefix, because that entry describes the smallest matching address block. A default route has prefix length zero and matches any destination. A route can point to an outgoing interface and a next-hop router. When it describes a directly attached network, the destination itself can be the next hop.

Ethernet frame delivery and IP forwarding answer different questions. The IP destination identifies the intended endpoint, while the frame addresses identify devices on the current link. On an IPv4 Ethernet link, ARP resolves the selected next-hop IP address to a link-layer address. A router then sends a frame for that next hop. Ordinary forwarding replaces the Ethernet header, decrements the IP time-to-live, and updates affected header fields. Network address translation is a different operation and can change IP addresses.

When calculating address boundaries, first locate the octet the prefix splits. For a /26, the block boundaries in the last octet are 0, 64, 128 and 192. Each block ends immediately before the next boundary. This method also lets you check whether a candidate route matches without converting every octet to binary.

## Worked example

Consider routes for 192.0.2.0/24 through router A, 192.0.2.64/26 through B, 192.0.2.96/28 through C, and a default route through D. Destination 192.0.2.109 falls in all three listed network routes. The /26 spans last octets 64 through 127 and the /28 spans 96 through 111. The chosen route is therefore C. If C is an Ethernet next-hop router, address resolution looks up C's link IP, while the IP packet keeps 192.0.2.109 as its destination.

The network address for that /28 is 192.0.2.96 and the directed broadcast address is 192.0.2.111. Its ordinary host range is 192.0.2.97 through 192.0.2.110.

## Check yourself

Change the destination to 192.0.2.118. It falls outside 96 through 111 and inside 64 through 127, so route B wins. For 198.51.100.10, the listed prefixes do not match and the default route supplies D.
