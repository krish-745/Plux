---
id: note_course_networks_reliable_transport
title: Reliable transfer and TCP windows
graph: cs
course_code: CSX20
authorship: project
as_of: "2026-12-01"
covers:
  - {skill: reliable_data_transfer, w: 0.35}
  - {skill: delay_throughput, w: 0.15}
  - {skill: tcp_connection_management, w: 0.15}
  - {skill: tcp_flow_control, w: 0.20}
  - {skill: tcp_congestion_control, w: 0.15}
sources:
  - title: Transmission Control Protocol
    url: https://en.wikipedia.org/wiki/Transmission_Control_Protocol
    licence: CC BY-SA 4.0
  - title: Selective Repeat ARQ
    url: https://en.wikipedia.org/wiki/Selective_Repeat_ARQ
    licence: CC BY-SA 4.0
---

A reliable sender needs a way to name data, recognize what arrived, and decide when to retransmit. Sequence numbers label data. Acknowledgments inform the sender about the receiver's progress. A timer handles a transmission that does not produce the expected acknowledgment. In stop-and-wait, the sender permits one outstanding packet. If the acknowledgment is lost and the sender retransmits, the receiver can use the sequence number to avoid delivering the payload twice.

## Keep enough data in flight

A sliding window lets the sender continue while earlier data is still in flight. In the textbook Go-Back-N protocol, acknowledgments are cumulative and the receiver usually discards out-of-order packets. When a missing packet times out, the sender can retransmit it and subsequent unacknowledged packets. Selective Repeat can buffer packets that arrive out of order and asks the sender to repeat only the missing ones. It needs additional receiver state. In both cases the sender and receiver must agree how sequence numbers wrap and which values belong to the current window.

TCP tracks byte positions in a stream. An acknowledgment value of N is cumulative evidence that all bytes before N have arrived in order. It can remain at N even after later bytes arrive. A selective acknowledgment option can separately identify later received ranges. TCP's opening handshake synchronizes both peers' initial sequence numbers. The SYN consumes one sequence number in each direction, even without a payload.

Flow control protects the receiving host's buffer. Congestion control limits load on the network path. In a simplified calculation, the number of outstanding bytes must fit both the receiver-advertised window and the congestion window. To estimate immediate additional capacity, subtract bytes already in flight from the smaller window. Real implementations also account for details such as window scaling and limited probes.

## Worked example

Ignore ACK serialization, processing delay, and packet loss. A 10 Mb/s path has a 40 ms round-trip propagation time. Transmitting a 1,000-byte packet takes 0.8 ms. With stop-and-wait, each packet begins about 40.8 ms after the previous one, so the average payload throughput is about 8,000 / 0.0408 = 196 kb/s. The path can carry 10,000,000 × 0.040 = 400,000 bits over the propagation round trip, or 50,000 bytes. A window of roughly 51 packets covers the 40 ms and the first packet's serialization in this simplified example.

## Check yourself

A TCP sender has a 12,000-byte receiver window, an 8,000-byte congestion window, and 5,000 bytes outstanding. Under the simplified limit it can send 3,000 additional bytes. If only the receiver window grows to 16,000 bytes, the congestion limit still leaves the same 3,000 bytes available.
