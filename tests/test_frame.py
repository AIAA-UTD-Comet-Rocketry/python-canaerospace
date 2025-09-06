from src.canaerospace import CANAeroFrame
from src.canaerospace.directory import default_directory, IdentifierDirectory
from src.canaerospace.enums import ServiceCode, DataType
import unittest


class FrameTest(unittest.TestCase):
    def setUp(self):
        self.directory: IdentifierDirectory = default_directory()
        pitch_param = self.directory.by_name('pitch')
        self.decoded = CANAeroFrame.build(
            can_id=pitch_param.can_id,
            node_id=1,
            data_type=pitch_param.data_type,
            service_code=int(ServiceCode.BSS),
            message_code=0x1A,
            values=(0.75,)
        )
        self.encoded = self.decoded.encode()

    def test_encode(self):
        encoded = self.decoded.encode()
        self.assertEqual(encoded, self.encoded)

    def test_decode(self):
        decoded: CANAeroFrame = CANAeroFrame.decode(
            self.decoded.can_id, self.encoded)
        self.assertEqual(decoded, self.decoded)
        self.assertEqual(decoded.value(), 0.75)

    def test_encode_decode_header_and_data(self):
        self.assertEqual(len(self.encoded), 8)
        f2 = CANAeroFrame.decode(self.decoded.can_id, self.encoded)
        self.assertEqual(f2.node_id, self.decoded.node_id)
        self.assertEqual(f2.data_type, self.decoded.data_type)
        self.assertEqual(f2.service_code, self.decoded.service_code)
        self.assertEqual(f2.message_code, self.decoded.message_code)
        self.assertEqual(f2.value(), 0.75)

    def test_invalid_lengths(self):
        with self.assertRaises(ValueError):
            CANAeroFrame.decode(-1, b"\x00" * 7)  # Invalid CAN-ID
        with self.assertRaises(ValueError):
            CANAeroFrame(
                can_id=self.decoded.can_id,
                node_id=self.decoded.node_id,
                data_type=self.decoded.data_type,
                service_code=self.decoded.service_code,
                message_code=self.decoded.message_code,
                data=b"\x00\x00\x00"  # Data isn't 4 bytes
            )


if __name__ == '__main__':
    unittest.main()
