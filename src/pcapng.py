import argparse
import struct
import time
from dataclasses import dataclass
from typing import Iterator, Iterable
from debug import hexdump

SECTION_HEADER = 0x0A0D0D0A
INTERFACE_DESCRIPTION = 0x00000001
ENHANCED_PACKET = 0x00000006
ETHERTYPE_IPV4 = 0x0800
IP_PROTOCOL_UDP = 17

class IncompleteBlockError(ValueError):
    """The data ends before this block does."""

@dataclass(frozen=True)
class Block:
    block_type: int
    length: int
    body: bytes

    FORMAT = struct.Struct("<II")

    @classmethod
    def from_bytes(cls, data: bytes, offset: int = 0) -> "Block":
        if offset + cls.FORMAT.size > len(data):
            raise IncompleteBlockError(f"No room for a block header at offset {offset}")

        block_type, block_length = cls.FORMAT.unpack_from(data, offset)

        if block_length < 12:
            raise ValueError(f"corrupt block at offset {offset}")
        if offset + block_length > len(data):
            raise IncompleteBlockError(
                    f"block at offset {offset} needs {block_length} bytes,"
                    f"only {len(data) - offset} available"
                                       )
        body = data[offset + 8: offset + block_length - 4]
        return cls(block_type, block_length, body)

@dataclass(frozen=True)
class EnhancedPacket:
    interface_id: int
    timestamp: int
    captured_len: int
    original_len: int
    data: bytes

    FORMAT = struct.Struct("<IIIII")

    @classmethod
    def from_block(cls, block: Block) -> "EnhancedPacket":
        if block.block_type != ENHANCED_PACKET:
            raise ValueError(f"expected block type 0x6, but got {block.block_type}")

        interface_id, ts_high, ts_low, captured_len, original_len = cls.FORMAT.unpack_from(block.body, 0)
        timestamp = (ts_high << 32)| ts_low
        data = block.body[cls.FORMAT.size : cls.FORMAT.size + captured_len]
        return cls(interface_id, timestamp, captured_len, original_len, data)


def walk_blocks(data: bytes) -> Iterator[Block]:
    offset = 0
    while offset < len(data):
        try:
            block = Block.from_bytes(data, offset=offset)
        except IncompleteBlockError:
            return

        yield block
        offset += block.length

def walk_packets(blocks: Iterable[Block]) -> Iterator[EnhancedPacket]:
    for block in blocks:
        if block.block_type == ENHANCED_PACKET:
            yield EnhancedPacket.from_block(block=block)



def main():
    argument_parser = argparse.ArgumentParser()
    argument_parser.add_argument("--file", required=True, help="file containing pcap data")
    argument_parser.add_argument("--bytes",type=int, required=True, help="# of bytes to process")
    args = argument_parser.parse_args()

    with open(args.file, "rb") as f:
        data = f.read(args.bytes)
    for counter, packet in enumerate(walk_packets(walk_blocks(data)), start=1):
        print(f"Packet {counter}: {packet.captured_len} bytes (original {packet.original_len}), timestamp {packet.timestamp}")
        print(hexdump(packet.data))
        time.sleep(500 / 1000)
        


if __name__ == "__main__":
    main()
