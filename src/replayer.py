import socket
import zlib
from typing import Iterable
import time
import argparse
from pcapng import walk_blocks, walk_packets
from network import udp_payload
import random
from iex import IEXHeader
from feed_handler import walk_messages

import config

def choose_units(payload: bytes) -> list[int]:
    units = sorted(config.UNITS)
    header = IEXHeader.from_bytes(payload)

    if header.message_count != 1:
        return units

    _, message = next(walk_messages(payload, header))
    if len(message) < 18:
        return units

    symbol = message[10:18]
    return [units[zlib.crc32(symbol) % len(units)]]

def pub_packets(payloads: Iterable[bytes], sock: socket.socket, interval: float) -> None:
    for payload in payloads:
        for unit in choose_units(payload):
            addresses = list(config.UNITS[unit].values())
            for address in random.sample(addresses, k=len(addresses)):
                sock.sendto(payload, address)
        time.sleep(interval)

def main():
    argument_parser = argparse.ArgumentParser()
    argument_parser.add_argument("--file", required=True, help="file containing pcap data")
    argument_parser.add_argument("--bytes",type=int, required=True, help="# of bytes to process")
    argument_parser.add_argument("--interval", type=float, default=0.001, help="seconds to wait between packets")
    args = argument_parser.parse_args()

    with open(args.file, "rb") as f:
        data = f.read(args.bytes)
    
    packets = walk_packets(walk_blocks(data))
    payloads = (udp_payload(packet.data) for packet in packets)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, config.MCAST_TTL)

    pub_packets((payload for payload in payloads if payload is not None), sock, args.interval)

if __name__ == "__main__":
    main()
