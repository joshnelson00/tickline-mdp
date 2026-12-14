# main program: file -> multicast

import socket
from typing import Iterable
import time

MCAST_GRP = '239.255.0.1'
MCAST_PORT = 5000 
MCAST_TTL = 1


def pub_packets(payloads: Iterable[bytes], socket: socket.socket) -> None:

    for payload in payloads:
        socket.sendto(payload, (MCAST_GRP, MCAST_PORT))

        sleep_int_ms = 1000 / 1000
        time.sleep(sleep_int_ms)

