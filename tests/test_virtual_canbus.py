import unittest
import can

from src.canaerospace.directory import default_directory, IdentifierDirectory
from src.canaerospace.enums import ServiceCode
from src.canaerospace.frame import CANAeroFrame
from src.canaerospace.transport.virtual import get_bus


class TestCANAeroFrame(unittest.TestCase):

    def setUp(self):
        self.bus = get_bus()
        d: IdentifierDirectory = default_directory()
        param = d.by_name('pitch')
        self.frame = CANAeroFrame.build(
            can_id=param.can_id,
            node_id=0x01,
            data_type=param.data_type,
            service_code=int(ServiceCode.BSS),
            message_code=0x01,
            values=(0.64,)
        )

    def tearDown(self):
        self.bus.shutdown()

    def test_send_and_receive_frame(self):
        self.bus.send(self.frame.encode())
        received = self.bus.recv()
        self.assertIsNotNone(received)

