MCAST_PORT = 5000
MCAST_TTL = 1

UNITS = {
    0: {
        "A": ("239.255.1.1", MCAST_PORT),
        "B": ("239.255.2.1", MCAST_PORT),
    },
    1: {
        "A": ("239.255.1.2", MCAST_PORT),
        "B": ("239.255.2.2", MCAST_PORT),
    },
}

FEEDS = {
    (unit, feed_name): address
    for unit, feeds in UNITS.items()
    for feed_name, address in feeds.items()
}
