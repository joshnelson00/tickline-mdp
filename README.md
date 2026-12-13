# Tickline (working name)

A Python learning project that decodes real stock exchange market data from a packet capture, one layer at a time. It reads an IEX DEEP pcapng file and will eventually print every market data message to the console on a timer.

This is step 1 of a larger market data platform (replayer, feed handler, and consumer). See `PRD.md` for the full plan.

---

## Current status

The program can open a pcapng file, walk through every block in it, and pull out each captured network packet.

```bash
python main.py --file 20230822_IEXTP1_DEEP1.0.pcap --bytes 4096
```

| Argument | Meaning |
|---|---|
| `--file` | Path to the pcapng capture (required) |
| `--bytes` | How many bytes of the file to read (required) |

Right now it prints each packet's raw bytes as hex.

---

## How the data is structured

Each captured packet is wrapped in several layers. The program peels them off from the outside in.

```
pcapng file
└── Block (Enhanced Packet, type 0x6)          ← done
    └── packet data
        ├── Ethernet header    (14 bytes)      ← next
        ├── IPv4 header        (usually 20)
        ├── UDP header         (8 bytes)
        └── IEX-TP header      (40 bytes)
            └── IEX messages   (price levels, trades, status, ...)
```

### pcapng blocks

A pcapng file is a chain of blocks. Every block starts the same way, so you can jump from one to the next without understanding what's inside:

```
[ type: 4 bytes ][ length: 4 bytes ][ body ... ][ length again: 4 bytes ]
```

- Next block starts at `offset + length`.
- Body is `data[offset + 8 : offset + length - 4]`.
- All pcapng fields are **little-endian** (`<` in `struct`).

| Type | Name | Contents |
|---|---|---|
| `0x0A0D0D0A` | Section Header | File info: byte order, version, options |
| `0x00000001` | Interface Description | Info about the capture interface (incl. timestamp units) |
| `0x00000006` | Enhanced Packet | One captured packet |

### Enhanced Packet block body

| Body bytes | Field | Notes |
|---|---|---|
| 0–3 | Interface ID | Usually 0 |
| 4–7 | Timestamp (high 32 bits) | Combined as `(high << 32) \| low` |
| 8–11 | Timestamp (low 32 bits) | |
| 12–15 | Captured length | How many packet bytes are in the file |
| 16–19 | Original length | Size on the wire |
| 20 → 20 + captured length | Packet data | Padded to a multiple of 4 bytes, so always slice with captured length |

---

## Code structure

| Piece | Kind | Job |
|---|---|---|
| `Block` | frozen dataclass | Cut one block out of the bytes (`from_bytes`) |
| `EnhancedPacket` | frozen dataclass | Interpret a type 0x6 block (`from_block`) |
| `IncompleteBlockError` | exception | Signals the data ended partway through a block |
| `walk_blocks(data)` | generator | Walk the file block by block; stop cleanly at a partial block |
| `walk_packets(blocks)` | generator | Keep only Enhanced Packet blocks and convert them |
| `main()` | function | Parse arguments, read the file, print packets |

The generators chain together:

```
walk_blocks(data) → walk_packets(...) → for loop in main()
```

Design rules used so far:
- One dataclass per binary structure, built by a classmethod (`from_bytes` / `from_block`).
- Dataclasses are frozen so decoded data can't be changed by accident.
- Walking the file is kept separate from interpreting what's inside a block.
- `try` blocks wrap only the line that can raise the expected error.
- Slicing never raises on short data, so lengths are checked before slicing.

---

## Done

- [x] Read raw bytes from the capture file
- [x] Identify the file format from the magic number (pcapng)
- [x] Decode the Section Header Block by hand and with `struct`
- [x] `Block` dataclass with length validation and `IncompleteBlockError`
- [x] `EnhancedPacket` dataclass with combined 64-bit timestamp
- [x] `walk_blocks` generator
- [x] `walk_packets` generator
- [x] Print each packet's bytes

---

## To do

### Clean-up (small)
- [ ] Add a `hexdump()` helper so packets print like Wireshark (offset, hex, text columns)
- [ ] Print a header line per packet with `enumerate` (packet number, lengths, timestamp)
- [ ] Show the block type in hex in the `from_block` error message
- [ ] Check `captured_len` fits inside the block body before slicing
- [ ] Move argument parsing into its own `parse_args()` function

### Decode the network layers
- [ ] `EthernetFrame` dataclass: destination MAC, source MAC, EtherType (`">6s6sH"`, **big-endian**). Expect `0x0800`.
- [ ] Format MAC addresses as `01:00:5e:57:15:04`
- [ ] `IPv4Header` dataclass: header length from the low 4 bits of the first byte × 4, protocol (expect 17 = UDP), source/destination IP
- [ ] `UdpHeader` dataclass: ports (expect 10378) and length
- [ ] Function that returns the UDP payload, or `None` if the packet isn't IPv4/UDP

### Decode IEX
- [ ] `IexTpHeader` dataclass (40 bytes, `"<BBHIIHHqqq"`): protocol ID, message count, first sequence number, send time
- [ ] Skip heartbeat packets (message count 0)
- [ ] `walk_messages` generator: read each 2-byte length, yield each message with its sequence number
- [ ] Message type lookup table (`S`, `P`, `O`, `H`, `I`, `8`, `5`, `T`, ...)
- [ ] Decode price level updates (`"<cBq8sIq"`); prices are integers with 4 implied decimals
- [ ] Decode status messages (type, status, timestamp, symbol) and system events

### Print on a timer
- [ ] Loop over messages: print one, then `time.sleep(interval)`
- [ ] `--interval` argument (`type=float`, seconds)
- [ ] Exit cleanly on Ctrl+C (`KeyboardInterrupt`)
- [ ] `--prices` flag to show only price level messages

### Make it robust
- [ ] Read timestamp units from the Interface Description block and print readable times
- [ ] Check sequence numbers increase by exactly 1 (first step toward gap detection)
- [ ] Read the file block by block instead of loading `--bytes` into memory, so a full multi-GB day works
- [ ] Unit tests with `pytest`:
  - [ ] Timestamp split and rebuild round-trips
  - [ ] `Block.from_bytes` on a complete block, a partial block, and a corrupt length
  - [ ] `walk_blocks` stops cleanly at the end of the data
  - [ ] Decoding the known WDC packet gives sell side, size 0, price $40.83

### Later (from the PRD)
- [ ] Split into modules (`pcapng.py`, `network.py`, `iex.py`, `cli.py`)
- [ ] Replayer: send packets as UDP multicast on feeds A and B
- [ ] Feed handler: receive multicast, merge A/B, detect gaps, publish to Kafka
- [ ] Consumer: keep the latest quote per symbol

---

## References

- pcapng format: https://datatracker.ietf.org/doc/draft-ietf-opsawg-pcapng/
- IEX market data specs (IEX-TP, DEEP, TOPS): https://www.iex.io/resources/trading/market-data
- IEX historical data downloads: https://iextrading.com/trading/market-data/
- Python `struct` module: https://docs.python.org/3/library/struct.html
- Wireshark IEX dissectors: https://github.com/Open-Markets-Initiative/wireshark-lua
