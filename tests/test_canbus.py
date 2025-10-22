import pytest
import can

from src.canaerospace import CANAeroFrame, DataType


@pytest.fixture
def virtual_bus():
    """Provides a virtual CAN bus that receives its own messages."""
    bus = can.interface.Bus(
        channel='vcan0', interface='virtual', receive_own_messages=True)
    yield bus
    bus.shutdown()


class TestCANAeroFrameBus:
    def test_send_and_receive_frame(self, virtual_bus):
        frame = CANAeroFrame.build(
            can_id=0x01,
            node_id=0xAF,
            service_code=0x01,
            message_code=0x01,
            data_type=DataType.FLOAT,
            values=(100.02,)
        )

        msg = can.Message(
            arbitration_id=frame.can_id,
            data=frame.encode(),
            is_extended_id=False
        )

        virtual_bus.send(msg)

        received_msg = virtual_bus.recv(timeout=1.0)
        assert received_msg is not None, "No Message Received"

        rcvd_frame = CANAeroFrame.decode(
            received_msg.arbitration_id, received_msg.data)
        assert rcvd_frame.can_id == 0x01
        assert rcvd_frame.node_id == 0xAF
        assert rcvd_frame.data_type == DataType.FLOAT
        assert rcvd_frame.value() == pytest.approx(100.02)

    def test_multiple_frames(self, virtual_bus):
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
                values=(2.0,)
            ),
            CANAeroFrame.build(
                can_id=0x03,
                node_id=0xCF,
                service_code=0xCC,
                message_code=0xDD,
                data_type=DataType.FLOAT,
                values=(0.0,)
            )
        ]

        for frame in frames:
            msg = can.Message(arbitration_id=frame.can_id,
                              data=frame.encode(), is_extended_id=False)
            virtual_bus.send(msg)

        recvd_frames = []
        for _ in frames:
            msg = virtual_bus.recv(timeout=1.0)
            assert msg is not None, 'No Message Received'
            recvd_frames.append(CANAeroFrame.decode(
                msg.arbitration_id, msg.data))

        assert len(frames) == len(recvd_frames)
        for sent, received in zip(frames, recvd_frames):
            assert sent == received

    def test_no_message_timeout(self, virtual_bus):
        msg = virtual_bus.recv(timeout=0.01)
        assert msg is None, 'Message should not be received'
