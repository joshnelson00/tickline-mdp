import socket
from typing import Iterable
import time
import argparse
from pcapng import walk_blocks, walk_packets
from network import udp_payload
import random

import config

def pub_packets(payloads: Iterable[bytes], sock: socket.socket) -> None:

    for payload in payloads:
        feed_list = random.sample(list(config.FEEDS.values()), k=len(config.FEEDS))
        for feed in feed_list:
            sock.sendto(payload, feed)
            sleep_int_ms = 1000 / 1000
            time.sleep(sleep_int_ms)

def main():
    argument_parser = argparse.ArgumentParser()
    argument_parser.add_argument("--file", required=True, help="file containing pcap data")
    argument_parser.add_argument("--bytes",type=int, required=True, help="# of bytes to process")
    args = argument_parser.parse_args()

    with open(args.file, "rb") as f:
        data = f.read(args.bytes)
    
    packets = walk_packets(walk_blocks(data))
    payloads = (udp_payload(packet.data) for packet in packets)

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, config.MCAST_TTL)

    pub_packets((payload for payload in payloads if payload is not None), sock)

if __name__ == "__main__":
    main()
