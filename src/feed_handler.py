import select
import config
import socket
import struct
from typing import Iterator
from iex import first_two, IEX_Header


def open_feed_socket(group: str, port: int) -> socket.socket:
    sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM, proto=socket.IPPROTO_UDP)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((group, port))
    membership = struct.pack("=4sI", socket.inet_aton(group), socket.INADDR_ANY)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, membership)

    sock.setblocking(False)
    return sock

def recieve_feeds(feeds: dict[str, tuple[str, int]]) -> Iterator[tuple[str, bytes]]:
    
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

def main():
    try:
        for feed_name, data in recieve_feeds(config.FEEDS):
            print(feed_name, len(data))
            iex_header = IEX_Header.from_bytes(data)
            print(f"# of Messages in packet: {iex_header.message_count}")
            print(f"First Message Sequence Num: {iex_header.first_message_seq_num} ")
    except:
        print("\nStopped")

if __name__ == "__main__":
    main()

