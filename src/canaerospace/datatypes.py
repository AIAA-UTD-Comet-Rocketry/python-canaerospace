from __future__ import annotations
from typing import Tuple
import struct
from .enums import DataType

# As per CANAS 1.7 Spec - Use Big Endian (BE) for wire-representation
BE = ">"


class PackingError(Exception):
    pass


def pack(data_type: DataType, *values: int | float | str) -> bytes:
    """Pack data into bytes, ensuring the result is exactly 4 bytes."""
    try:
        payload = b''
        match data_type:
            case DataType.NODATA:
                if values:
                    raise PackingError("NODATA should not have values")
                payload = b''

            case DataType.FLOAT:
                if len(values) != 1:
                    raise PackingError(
                        f"FLOAT requires exactly one value, got {len(values)}")
                payload = struct.pack(BE + "f", float(values[0]))

            case DataType.LONG | DataType.ULONG | DataType.MEMID | DataType.DOUBLEH | DataType.DOUBLEL:
                if len(values) != 1:
                    raise PackingError(
                        f"{data_type.name} requires exactly one value, got {len(values)}")
                fmt_map = {
                    DataType.LONG: "i",
                    DataType.ULONG: "I",
                    DataType.MEMID: "I",
                    DataType.DOUBLEH: "I",
                    DataType.DOUBLEL: "I",
                }
                payload = struct.pack(BE + fmt_map[data_type], int(values[0]))

            case DataType.SHORT | DataType.USHORT:
                if len(values) != 1:
                    raise PackingError(
                        f"{data_type.name} requires exactly one value, got {len(values)}")
                fmt = "h" if data_type == DataType.SHORT else "H"
                payload = struct.pack(BE + fmt, int(values[0]))

            case DataType.CHAR | DataType.UCHAR:
                if len(values) != 1:
                    raise PackingError(
                        f"{data_type.name} requires exactly one value, got {len(values)}")
                fmt = "b" if data_type == DataType.CHAR else "B"
                payload = struct.pack(BE + fmt, int(values[0]))

            case DataType.ACHAR:
                if len(values) == 1 and isinstance(values[0], str) and len(values[0]) == 1:
                    payload = values[0].encode('ascii')
                else:
                    raise PackingError(
                        "ACHAR requires a single one-character string")

            case DataType.CHAR2 | DataType.UCHAR2:
                if len(values) != 2:
                    raise PackingError(f"{data_type.name} requires two values")
                fmt = "bb" if data_type == DataType.CHAR2 else "BB"
                payload = struct.pack(BE + fmt, *[int(v) for v in values])

            case DataType.ACHAR2:
                if len(values) == 1 and isinstance(values[0], str) and len(values[0]) == 2:
                    payload = values[0].encode('ascii')
                elif len(values) == 2 and all(isinstance(v, str) and len(v) == 1 for v in values):
                    payload = "".join(values).encode('ascii')
                else:
                    raise PackingError(
                        "ACHAR2 requires a two-character string or two single characters")

            case DataType.CHAR4 | DataType.UCHAR4:
                if len(values) != 4:
                    raise PackingError(
                        f"{data_type.name} requires four values")
                fmt = "bbbb" if data_type == DataType.CHAR4 else "BBBB"
                payload = struct.pack(BE + fmt, *[int(v) for v in values])

            case DataType.ACHAR4:
                if len(values) == 1 and isinstance(values[0], str) and len(values[0]) == 4:
                    payload = values[0].encode('ascii')
                elif len(values) == 4 and all(isinstance(v, str) and len(v) == 1 for v in values):
                    payload = "".join(values).encode('ascii')
                else:
                    raise PackingError(
                        "ACHAR4 requires a four-character string or four single characters")

            case _:
                raise PackingError(
                    f"Unsupported or reserved data type for packing: {data_type.name}")

        return payload.ljust(4, b'\x00')

    except (struct.error, TypeError, ValueError, AttributeError, IndexError) as e:
        raise PackingError(f"Failed to pack {data_type.name} with values {
                           values}: {e}") from e


def unpack(data_type: DataType, data: bytes, precision: int = 2) -> Tuple[int | float, ...]:
    payload = data[:4]
    try:
        match data_type:
            case DataType.NODATA:
                return ()
            case DataType.FLOAT:
                return (round(struct.unpack(BE + "f", payload)[0], precision),)
            case DataType.LONG:
                return (struct.unpack(BE + "i", payload)[0],)
            case DataType.ULONG | DataType.MEMID:
                return (struct.unpack(BE + "I", payload)[0],)
            case DataType.SHORT:
                return (struct.unpack(BE + "h", payload[:2])[0],)
            case DataType.USHORT:
                return (struct.unpack(BE + "H", payload[:2])[0],)
            case DataType.CHAR:
                return (struct.unpack(BE + "b", payload[:1])[0],)
            case DataType.UCHAR:
                return (struct.unpack(BE + "B", payload[:1])[0],)
            case DataType.ACHAR:
                return (payload[:1].decode('ascii'),)
            case DataType.CHAR2:
                return struct.unpack(BE + "bb", payload[:2])
            case DataType.UCHAR2:
                return struct.unpack(BE + "BB", payload[:2])
            case DataType.ACHAR2:
                return tuple(payload[:2].decode('ascii'))
            case DataType.CHAR4:
                return struct.unpack(BE + "bbbb", payload)
            case DataType.UCHAR4:
                return struct.unpack(BE + "BBBB", payload)
            case DataType.ACHAR4:
                return tuple(payload.decode('ascii'))
            case DataType.DOUBLEH | DataType.DOUBLEL:
                return (round(struct.unpack(BE + "I", payload)[0], precision),)
            case _:
                raise PackingError(
                    f"Unsupported or reserved data type for unpacking: {data_type.name}")
    except (struct.error, UnicodeDecodeError) as e:
        raise PackingError(f"Failed to unpack {
                           data_type} from data {data}: {e}") from e
