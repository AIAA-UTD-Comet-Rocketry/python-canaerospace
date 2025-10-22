import pytest

from src.canaerospace import ECU, CANAeroFrame, DataType
from src.canaerospace.directory import default_directory
from tests import FakeTransmitter


@pytest.fixture
def ecu_and_transmitter():
    transmitter = FakeTransmitter()
    ecu = ECU(
        node_id=4,
        directory=default_directory(),
        transmitter=transmitter
    )
    return ecu, transmitter


class TestECU:
    def test_register(self, ecu_and_transmitter):
        ecu, _ = ecu_and_transmitter
        assert len(ecu._params) == 0
        ecu.register("pitch")
        assert len(ecu._params) == 1

    def test_unregister(self, ecu_and_transmitter):
        ecu, _ = ecu_and_transmitter
        ecu.register("pitch")
        param = ecu.unregister("pitch")
        assert len(ecu._params) == 0
        assert param.name == 'pitch'

    def test_unregister_fake(self, ecu_and_transmitter):
        ecu, _ = ecu_and_transmitter
        ecu.register("pitch")
        param = ecu.unregister("pitch1")
        assert len(ecu._params) == 1
        assert param is None

    def test_set(self, ecu_and_transmitter):
        ecu, transmitter = ecu_and_transmitter
        ecu.register("pitch")
        assert len(transmitter.frames) == 0
        ecu.set("pitch", 0.69)
        assert len(transmitter.frames) == 1
        frame = transmitter.frames[0]
        assert frame.can_id == ecu._directory.by_name('pitch').can_id
        assert frame.value() == 0.69

    def test_handle_receive_nofail(self, ecu_and_transmitter):
        ecu, _ = ecu_and_transmitter
        frame = CANAeroFrame.build(
            can_id=999,
            node_id=1,
            data_type=DataType.FLOAT,
            service_code=0,
            message_code=0,
            values=(4.20,)
        )
        param = ecu.handle_receive(frame)
        assert param is None

    def test_handle_receive(self, ecu_and_transmitter):
        ecu, _ = ecu_and_transmitter
        ecu.register("pitch")
        real_param = ecu._directory.by_name('pitch')
        frame = CANAeroFrame.build(
            can_id=real_param.can_id,
            node_id=1,
            data_type=real_param.data_type,
            service_code=99,
            message_code=99,
            values=(0.69,)
        )
        received_param = ecu.handle_receive(frame)
        assert received_param is not None
        assert received_param.service_code == 99
        assert received_param.message_code == 99
        assert frame.value() == 0.69
