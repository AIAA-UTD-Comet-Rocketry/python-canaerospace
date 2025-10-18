
import pytest
from unittest.mock import Mock

from canaerospace.core import Canas
from canaerospace.can_frame import CanFrame
from canaerospace.constants import (
    CANAS_DATATYPE_NODATA, CANAS_MSGTYPE_NODE_SERVICE_HIGH_MAX, CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN,
    CANAS_BROADCAST_NODE_ID
)
from canaerospace.services.std_flashprog import (
    StdFlashProg, SERVICE_CODE, CANAS_SRV_FPS_RESULT_OK, CANAS_SRV_FPS_RESULT_INVALID_SECURITY_CODE,
    CANAS_SRV_FPS_RESULT_ABORT
)
from canaerospace.error import CanasError, CANAS_ERR_BAD_NODE_ID, CANAS_ERR_QUOTA_EXCEEDED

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


class TestStdSrvFPS:
    def test_incoming_request(self, mock_iface, generic_instance):
        inst = generic_instance
        security_code = 123

        request_handler = Mock(return_value=CANAS_SRV_FPS_RESULT_OK)
        fps_service = StdFlashProg(inst, request_handler)

        # Simple request
        frm = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MAX - 1, 0,
                         inst.config.node_id, CANAS_DATATYPE_NODATA, SERVICE_CODE, security_code)
        inst.update(0, frm)

        request_handler.assert_called_once_with(security_code)

        frm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MAX, 0,
                                  inst.config.node_id, CANAS_DATATYPE_NODATA, SERVICE_CODE, CANAS_SRV_FPS_RESULT_OK)
        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            sent_frame = mock_iface['send_dump'][i]
            assert sent_frame.id == frm_response.id
            assert sent_frame.data == frm_response.data

        # Broadcast request with error response
        request_handler.reset_mock()
        request_handler.return_value = CANAS_SRV_FPS_RESULT_INVALID_SECURITY_CODE
        frm = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MAX - 1, 0,
                         CANAS_BROADCAST_NODE_ID, CANAS_DATATYPE_NODATA, SERVICE_CODE, security_code)
        inst.update(0, frm)

        request_handler.assert_called_once_with(security_code)
        frm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MAX, 0,
                                  inst.config.node_id, CANAS_DATATYPE_NODATA, SERVICE_CODE, CANAS_SRV_FPS_RESULT_INVALID_SECURITY_CODE)
        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 2
            sent_frame = mock_iface['send_dump'][i]
            assert sent_frame.id == frm_response.id
            assert sent_frame.data == frm_response.data

    def test_incoming_request_with_no_handler(self, mock_iface, generic_instance):
        inst = generic_instance
        security_code = 123
        fps_service = StdFlashProg(inst, None)

        frm = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MAX - 1, 0,
                         inst.config.node_id, CANAS_DATATYPE_NODATA, SERVICE_CODE, security_code)
        inst.update(0, frm)

        frm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MAX, 0,
                                  inst.config.node_id, CANAS_DATATYPE_NODATA, SERVICE_CODE, CANAS_SRV_FPS_RESULT_ABORT)
        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            sent_frame = mock_iface['send_dump'][i]
            assert sent_frame.id == frm_response.id
            assert sent_frame.data == frm_response.data

    def test_outgoing_request(self, mock_iface, generic_instance):
        inst = generic_instance
        security_code = 123
        target_node = inst.config.node_id + 1
        response_callback = Mock()
        cb_arg = object()

        fps_service = StdFlashProg(inst, None)

        with pytest.raises(CanasError) as e:
            fps_service.request(CANAS_BROADCAST_NODE_ID,
                                security_code, response_callback, cb_arg)
        assert e.value.code == CANAS_ERR_BAD_NODE_ID

        fps_service.request(target_node, security_code,
                            response_callback, cb_arg)

        with pytest.raises(CanasError) as e:
            fps_service.request(target_node, security_code,
                                response_callback, cb_arg)
        assert e.value.code == CANAS_ERR_QUOTA_EXCEEDED

        # Emulate response
        frm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0,
                                  target_node, CANAS_DATATYPE_NODATA, SERVICE_CODE, CANAS_SRV_FPS_RESULT_INVALID_SECURITY_CODE)
        inst.update(0, frm_response)

        response_callback.assert_called_once()
        (node_id, timed_out, response_code,
         arg) = response_callback.call_args[0]
        assert node_id == target_node
        assert not timed_out
        assert response_code == CANAS_SRV_FPS_RESULT_INVALID_SECURITY_CODE
        assert arg is cb_arg

        # Timeout
        response_callback.reset_mock()
        fps_service.request(target_node, security_code,
                            response_callback, cb_arg)
        mock_iface['timestamp'] += 10000000
        inst.update(-1, None)

        response_callback.assert_called_once()
        (node_id, timed_out, response_code,
         arg) = response_callback.call_args[0]
        assert node_id == target_node
        assert timed_out
        assert arg is cb_arg
