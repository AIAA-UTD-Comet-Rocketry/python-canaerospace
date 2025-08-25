import unittest

from src.canaerospace import ECU
from src.canaerospace.directory import default_directory, IdentifierDirectory


class FakeTransmitter:
    def __init__(self):
        self.frames = []

    def __call__(self, frame):
        self.frames.append(frame)


# def test_ecu_transmitter():
#     transmitter = FakeTransmitter()
#     ecu = ECU(
#         node_id=4,
#         directory=default_directory(),
#         transmitter=transmitter
#     )
#     assert len(transmitter.frames) == 0
#     ecu.register("pitch")
#     ecu.set("pitch", 0.69)
#     assert len(transmitter.frames) == 1
#     assert transmitter.frames[0]["pitch"] == 0.69


class TestECU(unittest.TestCase):

    def setUp(self):
        self.reset_ecu()

    def reset_ecu(self):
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
        self.reset_ecu()

    def test_unregister(self):
        self.ecu.register("pitch")
        param = self.ecu.unregister("pitch")
        self.assert_params_length_equal(0)
        self.assertEqual(param.name, 'pitch')
        self.reset_ecu()

    def test_unregister_fake(self):
        self.ecu.register("pitch")
        param = self.ecu.unregister("pitch1")
        self.assert_params_length_equal(1)
        self.assertIsNone(param)
        self.reset_ecu()

    def test_set(self):
        self.ecu.register("pitch")
        assert len(self.transmitter.frames) == 0

    #
    # def test_handle_receive(self):
    #     self.fail()


if __name__ == '__main__':
    unittest.main()
