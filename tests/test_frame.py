from src.canaerospace import CANAeroFrame
from src.canaerospace.directory import default_directory, IdentifierDirectory
from src.canaerospace.enums import ServiceCode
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
        decoded: CANAeroFrame = CANAeroFrame.decode(self.decoded.can_id, self.encoded)
        self.assertEqual(decoded, self.decoded)
        self.assertEqual(decoded.value(), 0.75)


if __name__ == '__main__':
    unittest.main()
