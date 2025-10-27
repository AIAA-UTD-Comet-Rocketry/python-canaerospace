import pytest

from src.canaerospace.datatypes import PackingError, pack, unpack
from src.canaerospace.enums import DataType


class TestDatatypes:
    def test_pack_errors(self):
        with pytest.raises(PackingError):
            pack(DataType.RESVD, 123)

    def test_unpack_errors(self):
        with pytest.raises(PackingError):
            unpack(DataType.RESVD, b'\x00')

    def test_pack_unpack_symmetry(self):
        test_cases = [
            (DataType.FLOAT, (3.14,), b'\x40\x48\xf5\xc3'),
            (DataType.LONG, (-123456789,), b'\xf8\xa4\x32\xeb'),
            (DataType.ULONG, (123456789,), b'\x07\x5b\xcd\x15'),
            (DataType.SHORT, (-1234,), b'\xfb\x2e\x00\x00'),
            (DataType.USHORT, (1234,), b'\x04\xd2\x00\x00'),
            (DataType.CHAR, (-100,), b'\x9c\x00\x00\x00'),
            (DataType.UCHAR, (100,), b'\x64\x00\x00\x00'),
            (DataType.CHAR2, (-10, 20), b'\xf6\x14\x00\x00'),
            (DataType.UCHAR2, (10, 20), b'\x0a\x14\x00\x00'),
            (DataType.CHAR4, (-10, 20, -30, 40), b'\xf6\x14\xe2\x28'),
            (DataType.UCHAR4, (10, 20, 30, 40), b'\x0a\x14\x1e\x28'),
            (DataType.NODATA, (), b'\x00\x00\x00\x00'),
        ]

        for data_type, values, expected_bytes in test_cases:
            # Test packing
            packed = pack(data_type, *values)
            assert packed == expected_bytes

            # Test unpacking
            unpacked = unpack(data_type, packed)
            if data_type == DataType.FLOAT:
                assert pytest.approx(unpacked[0], 0.01) == values[0]
            else:
                assert unpacked == values
