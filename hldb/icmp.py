"""ICMP echo без внешних программ: только стандартная библиотека Python.

Для RAW-сокета нужны права root или CAP_NET_RAW. Сервер HLDB запускается
от имени root, поэтому отдельный /usr/bin/ping не требуется.
"""

from __future__ import annotations

import ipaddress
import os
import re
import socket
import struct
import time
from typing import Optional

HOSTNAME_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.-]{0,253}[A-Za-z0-9])?$")
ICMP_ECHO_REQUEST = 8
ICMP_ECHO_REPLY = 0
IPPROTO_ICMP = socket.IPPROTO_ICMP


def checksum(data: bytes) -> int:
    """Интернет-контрольная сумма RFC 1071."""
    if len(data) % 2:
        data += b"\x00"

    total = 0
    for index in range(0, len(data), 2):
        total += (data[index] << 8) + data[index + 1]

    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)

    return (~total) & 0xFFFF


def build_echo(identifier: int, sequence: int, payload: bytes = b"hldb") -> bytes:
    """Собирает ICMP Echo Request с нулевым полем checksum."""
    header = struct.pack(
        "!BBHHH", ICMP_ECHO_REQUEST, 0, 0, identifier & 0xFFFF, sequence & 0xFFFF
    )
    packet = header + payload
    calculated = checksum(packet)
    return struct.pack(
        "!BBHHH",
        ICMP_ECHO_REQUEST,
        0,
        calculated,
        identifier & 0xFFFF,
        sequence & 0xFFFF,
    ) + payload


def parse_echo_reply(
    packet: bytes, identifier: int, sequence: int
) -> Optional[int]:
    """Возвращает тип ICMP-ответа, если он относится к нашему запросу."""
    if len(packet) < 28:
        return None

    version_ihl = packet[0]
    if version_ihl >> 4 != 4:
        return None

    header_length = (version_ihl & 0x0F) * 4
    if header_length < 20 or len(packet) < header_length + 8:
        return None
    if packet[9] != IPPROTO_ICMP:
        return None

    icmp = packet[header_length:]
    if len(icmp) < 8:
        return None

    packet_checksum = struct.unpack("!H", icmp[2:4])[0]
    expected_checksum = checksum(icmp[:2] + b"\x00\x00" + icmp[4:])
    if packet_checksum != 0 and expected_checksum != packet_checksum:
        return None

    kind, _code, _sum, reply_id, reply_seq = struct.unpack("!BBHHH", icmp[:8])
    if reply_id != (identifier & 0xFFFF) or reply_seq != (sequence & 0xFFFF):
        return None
    if kind not in (ICMP_ECHO_REPLY, 3, 11):
        return None
    return kind


def resolve_ipv4(host: str) -> Optional[str]:
    """Разрешает IP или имя хоста в IPv4-адрес."""
    host = str(host or "").strip()
    if not host:
        return None
    try:
        return str(ipaddress.IPv4Address(host))
    except ipaddress.AddressValueError:
        pass

    try:
        ipaddress.ip_address(host)
        return None  # корректный IPv6 — этот ICMP-клиент работает только с IPv4
    except ValueError:
        pass

    if not HOSTNAME_RE.fullmatch(host) or ".." in host:
        return None

    try:
        info = socket.getaddrinfo(host, None, socket.AF_INET, socket.SOCK_DGRAM)
    except (socket.gaierror, UnicodeError):
        return None
    for item in info:
        address = item[4][0]
        if address:
            return address
    return None


def ping_host(host: str, timeout: float = 2.5) -> dict:
    """Отправляет один ICMP Echo Request и возвращает результат в формате API."""
    host = str(host or "")[:253]
    result = {"host": host, "ok": False, "rtt_ms": None, "error": None}

    address = resolve_ipv4(host)
    if address is None:
        result["error"] = "invalid host"
        return result

    identifier = (os.getpid() + threading_id()) & 0xFFFF or 1
    sequence = 1
    packet = build_echo(identifier, sequence)

    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, IPPROTO_ICMP)
    except (PermissionError, OSError):
        result["error"] = "no raw socket permission"
        return result

    sent = time.monotonic()
    deadline = sent + max(float(timeout), 0.05)
    try:
        sock.sendto(packet, (address, 0))

        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                result["error"] = "timeout"
                break
            sock.settimeout(remaining)
            try:
                data, _ = sock.recvfrom(2048)
            except socket.timeout:
                result["error"] = "timeout"
                break

            kind = parse_echo_reply(data, identifier, sequence)
            if kind is None:
                continue
            if kind == ICMP_ECHO_REPLY:
                result["ok"] = True
                result["rtt_ms"] = round((time.monotonic() - sent) * 1000, 3)
                result["error"] = None
                break
            result["error"] = "unreachable"
            break
    except OSError:
        result["error"] = "socket error"
    finally:
        sock.close()

    return result


def threading_id() -> int:
    """Дополнительный идентификатор для параллельных запросов."""
    import threading

    thread = threading.current_thread()
    ident = getattr(thread, "ident", 0) or 0
    return ident & 0xFFFF
