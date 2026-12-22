import select
import config
import socket
import struct
from typing import Iterator
from iex import IEXHeader, PriceLevelUpdateMessage, TradeReportMessage, OfficialPriceMessage


def open_feed_socket(group: str, port: int) -> socket.socket:
    sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM, proto=socket.IPPROTO_UDP)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((group, port))
    membership = struct.pack("=4sI", socket.inet_aton(group), socket.INADDR_ANY)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, membership)

    sock.setblocking(False)
    return sock

def recieve_feeds(feeds: dict[tuple[int, str], tuple[str, int]]) -> Iterator[tuple[tuple[str, int], bytes]]:
    sock_to_feed = {}
    for feed_name, feed in feeds.items():
        group, port = feed
        sock = open_feed_socket(group=group, port=port)
        print(f"Opened feed {feed_name} at {group}:{port}")
        sock_to_feed[sock] = feed_name

    max_bytes = 65535

    while True:
        readable, _, _= select.select(
            sock_to_feed.keys(), 
            [],
            [],
            1
        )
        for sock in readable:
            data, addr = sock.recvfrom(max_bytes)
            print(f"Feed {sock_to_feed[sock]} recieved {len(data)}")
            yield (sock_to_feed[sock], data)

MESSAGE_LENGTH = struct.Struct("<H")

def walk_messages(payload: bytes, header: IEXHeader) -> Iterator[tuple[int, bytes]]:
    offset = header.FORMAT.size

    for i in range(header.message_count):
        (length,) = MESSAGE_LENGTH.unpack_from(payload, offset=offset)
        start = offset + MESSAGE_LENGTH.size
        end = start + length

        if end > len(payload):
            raise ValueError(f"End of message longer than total payload of size {len(payload)}")

        yield header.first_message_seq_num + i, payload[start:end]

        offset = end

    expected_end = IEXHeader.FORMAT.size + header.payload_length
    if offset != expected_end:
        raise ValueError(f"messages ended at offset {offset}, header says {expected_end}")




def main():
    try:
        for (unit, feed_name), data in recieve_feeds(config.FEEDS):
            iex_header = IEXHeader.from_bytes(data)
            print(unit, feed_name, iex_header.first_message_seq_num, iex_header.message_count)

            for seq, message in walk_messages(data, iex_header):
                if message[0] in (PriceLevelUpdateMessage.BUY, PriceLevelUpdateMessage.SELL):
                    print(seq, PriceLevelUpdateMessage.from_bytes(message))
                elif message[0] == TradeReportMessage.TYPE:
                    print(seq, TradeReportMessage.from_bytes(message))
                elif message[0] == OfficialPriceMessage.TYPE:
                    print(seq, OfficialPriceMessage.from_bytes(message))

    except KeyboardInterrupt:
        print("\nStopped")

if __name__ == "__main__":
    main()

