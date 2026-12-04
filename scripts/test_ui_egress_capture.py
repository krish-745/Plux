"""Run with python scripts/test_ui_egress_capture.py. Uses synthetic packets only."""
import ipaddress
from pathlib import Path
import runpy
import struct
import unittest


OBSERVE = runpy.run_path(str(Path(__file__).with_name("ui-egress-capture.py")))["observe"]


def ipv4(dest, protocol, payload):
    header = bytearray(20)
    header[0] = 0x45
    header[9] = protocol
    header[16:20] = ipaddress.ip_address(dest).packed
    return b"\0" * 12 + b"\x08\x00" + header + payload


class CaptureTest(unittest.TestCase):
    def test_reports_dns_even_after_docker_rewrites_the_port(self):
        dns = bytes.fromhex("123401000001000000000000") + b"\x06egress\x07invalid\0\0\x01\0\x01"
        udp = struct.pack("!HHHH", 12345, 38577, 8 + len(dns), 0)
        self.assertEqual(list(OBSERVE(ipv4("127.0.0.11", 17, udp + dns))),
                         [("ip", "127.0.0.11"), ("dns", "egress.invalid")])

    def test_reports_a_direct_connection_attempt_but_skips_tcp_replies(self):
        tcp = bytearray(20)
        tcp[12] = 0x50
        tcp[13] = 0x02
        self.assertEqual(list(OBSERVE(ipv4("192.0.2.15", 6, tcp))), [("ip", "192.0.2.15")])
        tcp[13] = 0x12
        self.assertEqual(list(OBSERVE(ipv4("192.0.2.15", 6, tcp))), [])

    def test_reports_an_ipv6_destination(self):
        header = bytearray(40)
        header[0] = 0x60
        header[6] = 17
        header[24:40] = ipaddress.ip_address("2001:db8::1").packed
        udp = struct.pack("!HHHH", 12345, 443, 8, 0)
        packet = b"\0" * 12 + b"\x86\xdd" + header + udp
        self.assertEqual(list(OBSERVE(packet)), [("ip", "2001:db8::1")])


if __name__ == "__main__":
    unittest.main()
