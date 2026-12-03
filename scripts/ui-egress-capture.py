"""Observe outbound IP packets and DNS questions in one Linux network namespace."""
import ipaddress
import json
import signal
import socket
import struct


def dns_questions(payload):
    if len(payload) < 12 or payload[2] & 0x80:
        return
    offset = 12
    for _ in range(int.from_bytes(payload[4:6], "big")):
        labels = []
        while offset < len(payload) and 0 < payload[offset] < 64:
            size = payload[offset]
            label = payload[offset + 1:offset + 1 + size]
            labels.append(label.decode("ascii", errors="replace"))
            offset += 1 + size
        if offset + 5 > len(payload) or payload[offset] != 0:
            raise ValueError("unsupported DNS question")
        yield ".".join(labels).lower() or "."
        offset += 5


def observe(frame):
    kind = frame[12:14]
    if kind == b"\x08\x00":
        dest = ipaddress.ip_address(frame[30:34])
        header_end = 14 + (frame[14] & 15) * 4
        protocol = frame[23]
        fragmented = int.from_bytes(frame[20:22], "big") & 0x1fff
    elif kind == b"\x86\xdd":
        dest = ipaddress.ip_address(frame[38:54])
        header_end, protocol, fragmented = 54, frame[20], False
    else:
        return
    # Neighbor discovery stays on the local IPv6 link.
    if protocol == 58 and dest.is_multicast and frame[header_end] in (133, 135, 136):
        return
    # Attribute TCP connections to the initiator. Replies to a published port
    # may leave via Docker Desktop's host proxy and are not outbound connections.
    if protocol != 6 or (not fragmented and frame[header_end + 13] & 0x12 == 0x02):
        yield "ip", str(dest)
    if fragmented or protocol not in (6, 17):
        return
    port = int.from_bytes(frame[header_end + 2:header_end + 4], "big")
    # Docker's NAT can rewrite port 53 before the packet reaches loopback.
    if port != 53 and str(dest) != "127.0.0.11":
        return
    if protocol == 17:
        payload = frame[header_end + 8:]
    else:
        payload = frame[header_end + (frame[header_end + 12] >> 4) * 4:]
        if not payload:
            return
        size = int.from_bytes(payload[:2], "big")
        if len(payload) < size + 2:
            raise ValueError("split TCP DNS question")
        payload = payload[2:size + 2]
    for host in dns_questions(payload):
        yield "dns", host


def capture():
    running = True

    def stop(*_):
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, stop)
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.htons(3)) as sock:
        sock.settimeout(0.25)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 4 * 1024 * 1024)
        print("ready", flush=True)
        seen = set()
        while running:
            try:
                frame, address = sock.recvfrom(65535)
            except TimeoutError:
                continue
            if address[2] == socket.PACKET_OUTGOING:
                seen.update(observe(frame))
        # Linux SOL_PACKET / PACKET_STATISTICS. Fail if the kernel lost packets.
        packets, dropped = struct.unpack("II", sock.getsockopt(263, 6, 8))
        print(json.dumps({"seen": sorted(seen), "packets": packets, "dropped": dropped}),
              flush=True)


if __name__ == "__main__":
    capture()
