from __future__ import annotations
from typing import Tuple
import struct
from .enums import DataType

# As per CANAS 1.7 Spec - Use Big Endian (BE) for wire-representation
BE = ">"


class PackingError(Exception):
    pass


def pack(data_type: DataType, *values: int | float | bytes) -> bytes:
    """Pack data into bytes, and pad values with less than 4 bytes with 0x00"""
    match data_type:
        case DataType.NODATA:
            return b"\x00\x00\x00\x00"  # 4 empty bytes

        case DataType.FLOAT:
            return struct.pack(BE + "f", float(values[0]))

        case DataType.LONG:
            return struct.pack(BE + "i", int(values[0]))
        case DataType.ULONG:
            return struct.pack(BE + "I", int(values[0]))

        case DataType.SHORT:
            # Pad to 4 bytes
            return struct.pack(BE + "h", int(values[0])) + b"\x00\x00"
        case DataType.USHORT:
            return struct.pack(BE + "H", int(values[0])) + b"\x00\x00"

        case DataType.CHAR:
            return struct.pack(BE + "b", int(values[0])) + b"\x00\x00\x00"
        case DataType.UCHAR:
            return struct.pack(BE + "B", int(values[0])) + b"\x00\x00\x00"

        # Special 32-bit halves of IEEE-754 doubles. Assembled and sent in two frames by the user
        case DataType.DOUBLEH | DataType.DOUBLEL:
            return struct.pack(BE + "I", int(values[0]))

        # Supported Aggregate DataTypes
        case DataType.CHAR2:
            return struct.pack(BE + "bb", int(values[0]), int(values[1])) + b"\x00\x00"
        case DataType.UCHAR2:
            return struct.pack(BE + "BB", int(values[0]), int(values[1])) + b"\x00\x00"

        case DataType.CHAR4:
            return struct.pack(BE + "bbbb", *[int(v) for v in values[:4]])
        case DataType.UCHAR4:
            return struct.pack(BE + "BBBB", *[int(v) for v in values[:4]])
        case _:
            raise PackingError(f"Unsupported data type: {data_type}")


def unpack(data_type: DataType, data: bytes, precision: int = 2) -> Tuple[int | float, ...]:
    payload = data[:4]
    match data_type:
        case DataType.NODATA:
            return ()
        case DataType.FLOAT:
            # round floats to precision=2
            return (round(struct.unpack(BE + "f", payload)[0], precision),)
        case DataType.LONG:
            return (struct.unpack(BE + "i", payload)[0],)
        case DataType.ULONG:
            return (struct.unpack(BE + "I", payload)[0],)
        case DataType.SHORT:
            return (struct.unpack(BE + "h", payload[:2])[0],)
        case DataType.USHORT:
            return (struct.unpack(BE + "H", payload[:2])[0],)
        case DataType.CHAR:
            return (struct.unpack(BE + "b", payload[:1])[0],)
        case DataType.UCHAR:
            return (struct.unpack(BE + "B", payload[:1])[0],)
        case DataType.CHAR2 | DataType.UCHAR2:
            use_format = "bb" if data_type is DataType.UCHAR2 else "BB"
            return (struct.unpack(BE + use_format, payload[:2])[0],)
        case DataType.CHAR4 | DataType.UCHAR4:
            use_format = "bbbb" if data_type is DataType.UCHAR2 else "BBBB"
            return struct.unpack(BE + use_format, payload)
        case DataType.DOUBLEH | DataType.DOUBLEL:
            return (round(struct.unpack(BE + "I", payload)[0], precision),)
        case _:
            raise PackingError(f"Unsupported DataType: {
                               data_type}. Can't unpack")
