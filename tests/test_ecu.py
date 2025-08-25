import unittest

from src.canaerospace import ECU, CANAeroFrame, DataType
from src.canaerospace.datatypes import unpack, pack
from src.canaerospace.directory import default_directory, IdentifierDirectory


class FakeTransmitter:
    def __init__(self):
        self.frames = []

    def __call__(self, frame):
        self.frames.append(frame)


class TestECU(unittest.TestCase):

    def setUp(self):
        self.transmitter = FakeTransmitter()
        self.ecu = ECU(
            node_id=4,
            directory=default_directory(),
            transmitter=self.transmitter
        )

    def assert_params_length_equal(self, target_length: int):
        return self.assertEqual(len(self.ecu._params), target_length)

    def test_register(self):
        self.assert_params_length_equal(0)
        self.ecu.register("pitch")
        self.assert_params_length_equal(1)

    def test_unregister(self):
        self.ecu.register("pitch")
        param = self.ecu.unregister("pitch")
        self.assert_params_length_equal(0)
        self.assertEqual(param.name, 'pitch')

    def test_unregister_fake(self):
        self.ecu.register("pitch")
        param = self.ecu.unregister("pitch1")
        self.assert_params_length_equal(1)
        self.assertIsNone(param)

    def test_set(self):
        self.ecu.register("pitch")
        self.assertEqual(len(self.transmitter.frames), 0)
        self.ecu.set("pitch", 0.69)
        self.assertEqual(len(self.transmitter.frames), 1)
        frame = self.transmitter.frames[0]
        self.assertEqual(frame.can_id, self.ecu._directory.by_name('pitch').can_id)
        # @TODO Adjust the frame unpacking precision so tests don't have to round to match values
        self.assertEqual(round(unpack(frame.data_type, frame.data)[0],2), 0.69)

    def test_handle_receive_nofail(self):
        frame = CANAeroFrame(
            can_id=999,
            node_id=1,
            data_type=DataType.FLOAT,
            service_code=0,
            message_code=0,
            data=pack(DataType.FLOAT, 4.20)
        )
        param = self.ecu.handle_receive(frame)
        self.assertIsNone(param)

    def test_handle_receive(self):
        self.ecu.register("pitch")
        real_param = self.ecu._directory.by_name('pitch')
        frame = CANAeroFrame(
            can_id=real_param.can_id,
            node_id=1,
            data_type=real_param.data_type,
            service_code=99,
            message_code=99,
            data=pack(real_param.data_type, 4.20)
        )
        received_param = self.ecu.handle_receive(frame)
        self.assertIsNotNone(received_param)
        self.assertEqual(received_param.service_code, 99)
        self.assertEqual(received_param.message_code, 99)


if __name__ == '__main__':
    unittest.main()
