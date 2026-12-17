# main program: file -> multicast

import socket
from typing import Iterable
import time

import config

def pub_packets(payloads: Iterable[bytes], sock: socket.socket) -> None:

    for payload in payloads:
        for group in config.FEEDS:
            sock.sendto(payload, group)

            sleep_int_ms = 1000 / 1000
            time.sleep(sleep_int_ms)
