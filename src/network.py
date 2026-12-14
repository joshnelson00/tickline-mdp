from dataclasses import dataclass
from re import L
import struct

ETHERTYPE_IPV4 = 0x0800
IP_PROTOCOL_UDP = 17

def format_mac(mac: bytes) -> str:
    return mac.hex(":")

@dataclass(frozen=True)
class EthernetFrame:
    dst_mac: bytes
    src_mac: bytes
    ethertype: int

    FORMAT = struct.Struct(">6s6sH")

    @classmethod
    def from_bytes(cls, data: bytes, offset: int = 0) -> "EthernetFrame":
        if offset + cls.FORMAT.size > len(data):
            raise ValueError(f"Need {cls.FORMAT.size} bytes at offset {offset}, only {len(data) - offset} available")
        dest, src, ether = cls.FORMAT.unpack_from(data, offset=offset)
        return cls(dest, src, ether)


@dataclass(frozen=True)
class IPv4Header:
    version: int
    header_length: int
    tos: int
    total_length: int
    identification: int
    flags_fragment: int
    ttl: int
    protocol: int
    checksum: int
    src_ip: bytes
    dst_ip: bytes

    FORMAT = struct.Struct(">BBHHHBBH4s4s")

    @classmethod
    def from_bytes(cls, data: bytes, offset: int) -> "IPv4Header":
        if offset + cls.FORMAT.size > len(data):
            raise ValueError(f"Need {cls.FORMAT.size} bytes at offset {offset}, only {len(data) - offset} available")
        (
            version_ihl,
            tos,
            total_length,
            identification,
            flags_fragment,
            ttl,
            protocol,
            checksum,
            src_ip,
            dst_ip,
        ) = cls.FORMAT.unpack_from(data, offset)

        version = version_ihl >> 4
        header_length = (version_ihl & 0x0F) * 4

        if version != 4:
            raise ValueError(f"not IPv4: version {version}")
        if header_length < 20:
            raise ValueError(f"bad IPv4 header length {header_length}")

        return cls(
            version=version,
            header_length=header_length,
            tos=tos,
            total_length=total_length,
            identification=identification,
            flags_fragment=flags_fragment,
            ttl=ttl,
            protocol=protocol,
            checksum=checksum,
            src_ip=src_ip,
            dst_ip=dst_ip,
        )

@dataclass(frozen=True)
class UdpHeader:
    src_port: int
    dst_port: int
    length: int
    checksum: int

    FORMAT = struct.Struct(">HHHH")

    @classmethod
    def from_bytes(cls, data: bytes, offset: int) -> "UdpHeader":
        if offset + cls.FORMAT.size > len(data):
            raise ValueError(f"Need {cls.FORMAT.size} bytes at offset {offset}, only {len(data) - offset} available")
        src_port, dst_port, length, checksum = cls.FORMAT.unpack_from(data, offset)

        return cls(src_port, dst_port, length, checksum)


def udp_payload(packet_data: bytes) -> bytes | None:
    offset = 0
    frame = EthernetFrame.from_bytes(packet_data, offset=offset)
    if frame.ethertype != ETHERTYPE_IPV4:
        return None
    offset += EthernetFrame.FORMAT.size

    ipv4_header = IPv4Header.from_bytes(packet_data, offset=offset)
    if ipv4_header.protocol != IP_PROTOCOL_UDP:
        return None
    offset += ipv4_header.header_length

    udp_header = UdpHeader.from_bytes(packet_data, offset=offset)
    payload_start = offset + UdpHeader.FORMAT.size
    payload_length = udp_header.length - UdpHeader.FORMAT.size
    if payload_length < 0:
        return None
    payload_end = payload_start + payload_length
    if payload_end > len(packet_data):
        return None

    return packet_data[payload_start: payload_end]
        





