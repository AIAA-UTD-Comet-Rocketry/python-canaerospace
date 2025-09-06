import unittest

from src.canaerospace import DataType
from src.canaerospace.datatypes import pack, unpack, PackingError


class TestDataTypes(unittest.TestCase):
    def setUp(self):
        pass

    def tearDown(self):
        pass

    def test_float_roundtrip(self):
        raw = pack(DataType.FLOAT, 123.4)
        (val,) = unpack(DataType.FLOAT, raw)
        self.assertEqual(val, 123.4)

    def test_long_roundtrip(self):
        raw = pack(DataType.LONG, -1234)
        (val,) = unpack(DataType.LONG, raw)
        self.assertEqual(val, -1234)

    def test_ulong_roundtrip(self):
        raw = pack(DataType.ULONG, 0xABCDEF & 0xFFFFFFFF)
        (val,) = unpack(DataType.ULONG, raw)
        self.assertEqual(val, 0xABCDEF & 0xFFFFFFFF)

    def test_short_and_ushort_pack_pad(self):
        raw_s = pack(DataType.SHORT, -32767)
        raw_us = pack(DataType.USHORT, 420)
        self.assertEqual(len(raw_s), 4)
        self.assertEqual(len(raw_us), 4)
        self.assertEqual(unpack(DataType.SHORT, raw_s), (-32767,))
        self.assertEqual(unpack(DataType.USHORT, raw_us), (420,))

    def test_char_variants(self):
        rawc = pack(DataType.CHAR4, 0, 2, 3, 4)
        self.assertEqual(unpack(DataType.CHAR4, rawc), (0, 2, 3, 4))
        rawuc = pack(DataType.UCHAR4, 1, 2, 3, 0)
        self.assertEqual(unpack(DataType.UCHAR4, rawuc), (1, 2, 3, 0))

    def test_double_halves(self):
        hi = 0xFEF00000
        lo = 0x00000000
        self.assertEqual(
            unpack(DataType.DOUBLEH, pack(DataType.DOUBLEH, hi)), (hi,))
        self.assertEqual(
            unpack(DataType.DOUBLEL, pack(DataType.DOUBLEL, lo)), (lo,))

    def test_invalid_type(self):
        with self.assertRaises(PackingError):
            pack(DataType.RESVD, 1)


if __name__ == '__main__':
    unittest.main()
