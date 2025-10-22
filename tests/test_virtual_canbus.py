import pytest
import can

from src.canaerospace.directory import default_directory, IdentifierDirectory
from src.canaerospace.enums import ServiceCode
from src.canaerospace.frame import CANAeroFrame
from src.canaerospace.transport.virtual import get_bus


@pytest.fixture
def virtual_bus():
    bus = get_bus()
    yield bus
    bus.shutdown()


@pytest.fixture
def test_frame():
    d: IdentifierDirectory = default_directory()
    param = d.by_name('pitch')
    return CANAeroFrame.build(
        can_id=param.can_id,
        node_id=0x01,
        data_type=param.data_type,
        service_code=int(ServiceCode.BSS),
        message_code=0x01,
        values=(0.64,)
    )


class TestVirtualCanbus:
    def test_send_and_receive_frame(self, virtual_bus, test_frame):
        # Create a python-can message
        msg_to_send = can.Message(
            arbitration_id=test_frame.can_id,
            data=test_frame.encode(),
            is_extended_id=False
        )

        virtual_bus.send(msg_to_send)
        received_msg = virtual_bus.recv(timeout=1)

        assert received_msg is not None
        assert received_msg.arbitration_id == test_frame.can_id
        assert received_msg.data == test_frame.encode()
