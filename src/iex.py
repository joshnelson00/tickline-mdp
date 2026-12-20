# TEX-TP header, message decoding -> feed handler
import struct
from dataclasses import dataclass
from typing import Iterator


def first_two(payload: bytes): 
    print(payload[:2].hex(" "))

@dataclass(frozen=True)
class IEXHeader:
    version: int
    message_protocol_id: int
    channel_id: int
    session_id: int
    payload_length: int
    message_count: int
    stream_offset: int
    first_message_seq_num: int
    send_time: int

    FORMAT = struct.Struct("<BxHIIHHqqq")


    @classmethod
    def from_bytes(cls, data: bytes) -> "IEXHeader":
        (version,
        message_protocol_id, 
        channel_id,
        session_id, 
        payload_length, 
        message_count,
        stream_offset, 
        first_message_seq_num,
        send_time) = cls.FORMAT.unpack_from(data)

        if version != 1:
            raise ValueError(f"Version should be 1, got {version} instead")

        return cls(
        version,
        message_protocol_id, 
        channel_id,
        session_id,
        payload_length,
        message_count,
        stream_offset,
        first_message_seq_num,
        send_time,
        )

@dataclass(frozen=True)
class PriceLevelUpdateMessage:
    side: str
    event_flags: int
    timestamp: int
    symbol: str
    size: int
    price: int

    FORMAT = struct.Struct("<BBq8sIq")

    BUY = 0x38
    SELL = 0x35


    @classmethod
    def from_bytes(cls, data: bytes) -> "PriceLevelUpdateMessage":

        message_type, event_flags, timestamp, symbol, size, price = cls.FORMAT.unpack_from(data)

        if message_type == cls.BUY:
            side = "buy"
        elif message_type == cls.SELL:
            side = "sell"
        else:
            raise ValueError(f"not a price level upate: type {message_type:#04x}")
        
        symbol = symbol.decode("utf-8").strip()

        return cls(
            side,
            event_flags,
            timestamp,
            symbol,
            size,
            price
        )

