# main program: multicast -> decoded messages

import socket
import struct
import config

sockets = []

for feed in config.FEEDS:
    sock = socket.socket(family=socket.AF_INET, type=socket.SOCK_DGRAM, proto=socket.IPPROTO_UDP)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)

    sock.bind(feed)
    sockets.append(sock)
