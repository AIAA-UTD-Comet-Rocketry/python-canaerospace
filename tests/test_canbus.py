import unittest
import can
from can.interfaces.virtual import VirtualBus

from src.canaerospace import CANAeroFrame, DataType
from src.canaerospace.frame import CANASMessage


class TestCANAeroFrameBus(unittest.TestCase):
    def setUp(self):
        self.bus_channel = 'vcan0'
        self.bus_type = 'virtual'
        self.bus = VirtualBus(
            channel=self.bus_channel,
            bustype=self.bus_type,
            # Without this the tests will fail as the virtual bus will NOT receive the messages it sends.
            receive_own_messages=True
        )

    def tearDown(self):
        self.bus.shutdown()

    def test_send_and_receive_frame(self):
        frame = CANAeroFrame.build(
            can_id=0x01,
            node_id=0xAF,
            service_code=0x01,
            message_code=0x01,
            data_type=DataType.FLOAT,
            values=(100.02,)
        )
        msg = frame.can_message
        self.bus.send(msg)

        # @TODO Add converter from Message to CANASMessage
        received: CANASMessage = self.bus.recv(timeout=1.0)
        self.assertIsNotNone(received, "No Message Received")
        # Arbitration_id === CAN-ID
        # Convert received.data.data to received.message.data
        rcvd_frame = CANAeroFrame.decode(received.can_id, received.data.data)
        self.assertEqual(rcvd_frame.can_id, 0x01)
        self.assertEqual(rcvd_frame.node_id, 0xAF)
        self.assertEqual(rcvd_frame.data_type, DataType.FLOAT)
        self.assertEqual(rcvd_frame.value(), 100.02)

    def test_multiple_frames(self):
        frames = [
            CANAeroFrame.build(
                can_id=0x01,
                node_id=0xAF,
                service_code=0x01,
                message_code=0x01,
                data_type=DataType.FLOAT,
                values=(100.02,)
            ),
            CANAeroFrame.build(
                can_id=0x02,
                node_id=0xBF,
                service_code=0xAA,
                message_code=0xBB,
                data_type=DataType.FLOAT,
                values=(2,)
            ),
            CANAeroFrame.build(
                can_id=0x03,
                node_id=0xCF,
                service_code=0xCC,
                message_code=0xDD,
                data_type=DataType.FLOAT,
                values=(0,)
            )
        ]

        for frame in frames:
            self.bus.send(frame.can_message)

        recvd_frames = []
        for _ in frames:
            # @TODO Add converter from Message to CANASMessage
            msg: CANASMessage = self.bus.recv(timeout=1.0)
            self.assertIsNotNone(msg, 'No Message Received')
            recvd_frames.append(CANAeroFrame.decode(msg.can_id, msg.data.data))

        # We received the same amount we sent
        self.assertEqual(len(frames), len(recvd_frames))
        # zip makes a tuple from positional values of the given iterables (frames[i], recvd_frames)
        for sent, received in zip(frames, recvd_frames):
            self.assertEqual(sent, received)

    def test_no_message_timeout(self):
        msg = self.bus.recv(timeout=0.01)
        self.assertIsNone(msg, 'No Message Received')


if __name__ == '__main__':
    unittest.main()
