import socket
import struct
import unittest

from hldb.icmp import build_echo, checksum, parse_echo_reply, ping_host, resolve_ipv4


class IcmpTests(unittest.TestCase):
    def test_checksum_of_built_packet_is_zero(self) -> None:
        packet = build_echo(0x1234, 7, b"hldb-test")
        self.assertEqual(checksum(packet), 0)

    def test_parse_synthetic_echo_reply(self) -> None:
        reply = struct.pack("!BBHHH", 0, 0, 0, 0x1234, 7) + b"hldb-test"
        reply = reply[:2] + struct.pack("!H", checksum(reply)) + reply[4:]

        ip_header = struct.pack(
            "!BBHHHBBH4s4s",
            0x45,
            0,
            20 + len(reply),
            1,
            0,
            64,
            socket.IPPROTO_ICMP,
            0,
            socket.inet_aton("192.0.2.1"),
            socket.inet_aton("192.0.2.2"),
        )
        self.assertEqual(parse_echo_reply(ip_header + reply, 0x1234, 7), 0)
        self.assertIsNone(parse_echo_reply(ip_header + reply, 0x1234, 8))

    def test_resolve_ipv4(self) -> None:
        self.assertEqual(resolve_ipv4("127.0.0.1"), "127.0.0.1")
        self.assertIsNone(resolve_ipv4("wrong..host"))

    def test_ping_invalid_host_does_not_open_socket(self) -> None:
        result = ping_host("wrong..host", 0.1)
        self.assertFalse(result["ok"])
        self.assertEqual(result["error"], "invalid host")
        self.assertIsNone(result["rtt_ms"])


if __name__ == "__main__":
    unittest.main()
