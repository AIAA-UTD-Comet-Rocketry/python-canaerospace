
import pytest
from unittest.mock import Mock
import struct

from canaerospace.core import Canas
from canaerospace.can_frame import CanFrame
from canaerospace.constants import CANAS_BROADCAST_NODE_ID, CANAS_DATATYPE_ULONG, CANAS_MSGTYPE_NODE_SERVICE_LOW_MIN
from canaerospace.services.std_nodesync import StdNodeSync, SERVICE_CODE
from canaerospace.error import CanasError, CANAS_ERR_ENTRY_EXISTS

# From test.hpp
IFACE_COUNT = 3
MY_NODE_ID = 42


@pytest.fixture
def mock_iface():
    """A mock canaerospace interface."""
    iface = {
        'send_returns': [1] * IFACE_COUNT,
        'send_dump': [None] * IFACE_COUNT,
        'send_counter': [0] * IFACE_COUNT,
        'timestamp': 1
    }

    def drv_send(iface_idx, frame):
        assert 0 <= iface_idx < IFACE_COUNT
        iface['send_dump'][iface_idx] = frame
        iface['send_counter'][iface_idx] += 1
        return iface['send_returns'][iface_idx]

    def get_timestamp():
        return iface['timestamp']

    iface['drv_send'] = Mock(side_effect=drv_send)
    iface['get_timestamp'] = Mock(side_effect=get_timestamp)
    iface['nss_callback'] = Mock()

    return iface


@pytest.fixture
def generic_instance(mock_iface):
    """A generic Canas instance for testing."""
    config = Canas.Config()
    config.iface_count = IFACE_COUNT
    config.node_id = MY_NODE_ID
    config.fn_send = mock_iface['drv_send']
    config.fn_timestamp = mock_iface['get_timestamp']

    inst = Canas(config)
    return inst


def make_frame(msg_id, redund_chan_id, node_id, data_type, srv_code, msg_code, *payload):
    frame_data = [node_id, data_type, srv_code, msg_code] + list(payload)
    frame_id = msg_id
    if redund_chan_id:
        frame_id |= (redund_chan_id << 16) | 0x80000000  # CANAS_CAN_FLAG_EFF

    return CanFrame(id=frame_id, data=bytes(frame_data), dlc=len(frame_data))


def extract_canas_message_data(frame):
    node_id = frame.data[0]
    data_type = frame.data[1]
    service_code = frame.data[2]
    message_code = frame.data[3]
    payload = frame.data[4:]
    return {
        'node_id': node_id,
        'data_type': data_type,
        'service_code': service_code,
        'message_code': message_code,
        'payload': payload
    }


class TestStdSrvNSS:
    def test_everything(self, mock_iface, generic_instance):
        inst = generic_instance

        for i in range(IFACE_COUNT):
            mock_iface['send_returns'][i] = 1
            mock_iface['send_counter'][i] = 0

        nss_service = StdNodeSync(inst, mock_iface['nss_callback'])

        with pytest.raises(CanasError) as e:
            StdNodeSync(inst, mock_iface['nss_callback'])
        assert e.value.code == CANAS_ERR_ENTRY_EXISTS

        timestamp = 123456
        nss_service.publish(timestamp)

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            sent_frame = mock_iface['send_dump'][i]
            msg = extract_canas_message_data(sent_frame)

            assert msg['message_code'] == 0
            assert msg['node_id'] == CANAS_BROADCAST_NODE_ID
            assert msg['service_code'] == SERVICE_CODE
            assert msg['data_type'] == CANAS_DATATYPE_ULONG

            (unpacked_ts,) = struct.unpack('>I', msg['payload'])
            assert unpacked_ts == timestamp

        incoming_ts = 0xdeadface
        payload = struct.pack('>I', incoming_ts)
        frame = make_frame(CANAS_MSGTYPE_NODE_SERVICE_LOW_MIN, 0, CANAS_BROADCAST_NODE_ID,
                           CANAS_DATATYPE_ULONG, SERVICE_CODE, 0,
                           *payload)

        mock_iface['nss_callback'].reset_mock()
        inst.update(0, frame)

        mock_iface['nss_callback'].assert_called_once_with(incoming_ts)

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
