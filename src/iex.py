# TEX-TP header, message decoding -> feed handler
from annotationlib import Format
import struct
from dataclasses import dataclass
from typing import Iterator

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

@dataclass(frozen=True)
class TradeReportMessage:
    sale_condition_flags: int
    timestamp: int
    symbol: str
    size: int
    price: int
    trade_id: int

    TYPE = 0x54

    FORMAT = struct.Struct("<xBq8sIqq")

    @classmethod
    def from_bytes(cls, data: bytes) -> "TradeReportMessage":
        sale_condition_flags, timestamp, symbol, size, price, trade_id = cls.FORMAT.unpack_from(data)
        
        symbol = symbol.decode("utf-8").strip()

        return cls(
            sale_condition_flags,
            timestamp,
            symbol,
            size,
            price,
            trade_id
        )

@dataclass(frozen=True)
class OfficialPriceMessage:
    price_type: str
    timestamp: int
    symbol: str
    official_price: int

    TYPE = 0x58
    OPENING_TYPE = 0x51
    CLOSING_TYPE = 0x4d

    FORMAT = struct.Struct("<xBq8sq")

    @classmethod
    def from_bytes(cls, data: bytes) -> "OfficialPriceMessage":
        price_type, timestamp, symbol, official_price = cls.FORMAT.unpack_from(data)
        
        if price_type == cls.OPENING_TYPE:
            price_type = "opening"
        elif price_type == cls.CLOSING_TYPE:
            price_type = "closing"
        else:
            raise ValueError(f"Price Type is not valid (need opening or Closing; Price Type: {price_type}")

        symbol = symbol.decode("utf-8").strip()

        return cls(
            price_type,
            timestamp,
            symbol,
            official_price,
        )
