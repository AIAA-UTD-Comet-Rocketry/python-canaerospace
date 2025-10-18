
import pytest
from unittest.mock import Mock

from canaerospace.core import Canas
from canaerospace.can_frame import CanFrame
from canaerospace.services.std_identification import StdIdentification, IdsPayload, SERVICE_CODE
from canaerospace.constants import (
    CANAS_MSGTYPE_NODE_SERVICE_LOW_MIN, CANAS_DATATYPE_NODATA, CANAS_DATATYPE_UCHAR4,
    CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN, CANAS_BROADCAST_NODE_ID, CANAS_MAX_NODES
)
from canaerospace.error import CanasError, CANAS_ERR_QUOTA_EXCEEDED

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


def make_payload():
    payload = IdsPayload()
    payload.hardware_revision = 1
    payload.software_revision = 2
    payload.id_distribution = 3
    payload.header_type = 4
    return payload


class TestStdSrvIDS:
    def test_response(self, mock_iface, generic_instance):
        inst = generic_instance
        payload = make_payload()

        frm_request = make_frame(CANAS_MSGTYPE_NODE_SERVICE_LOW_MIN, 0, inst.config.node_id,
                                 CANAS_DATATYPE_NODATA, SERVICE_CODE, 0)

        frm_expected_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_LOW_MIN + 1, 0, inst.config.node_id,
                                           CANAS_DATATYPE_UCHAR4, SERVICE_CODE, 0,
                                           payload.hardware_revision, payload.software_revision,
                                           payload.id_distribution, payload.header_type)

        ids_service = StdIdentification(inst, payload, 8)

        inst.update(0, frm_request)

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            sent_frame = mock_iface['send_dump'][i]
            assert sent_frame.id == frm_expected_response.id
            assert sent_frame.data == frm_expected_response.data

    def test_request_unicast(self, mock_iface, generic_instance):
        inst = generic_instance
        payload = make_payload()
        target_node_id = 1
        done_callback = Mock()

        frm_expected_request = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN, 0, target_node_id,
                                          CANAS_DATATYPE_NODATA, SERVICE_CODE, 0)

        ids_service = StdIdentification(inst, payload, 1)

        ids_service.request(target_node_id, done_callback)

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            sent_frame = mock_iface['send_dump'][i]
            assert sent_frame.id == frm_expected_request.id
            assert sent_frame.data == frm_expected_request.data

        with pytest.raises(CanasError) as e:
            ids_service.request(target_node_id, done_callback)
        assert e.value.code == CANAS_ERR_QUOTA_EXCEEDED

        frm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, target_node_id,
                                  CANAS_DATATYPE_UCHAR4, SERVICE_CODE, 0,
                                  payload.hardware_revision, payload.software_revision,
                                  payload.id_distribution, payload.header_type)

        inst.update(0, frm_response)

        done_callback.assert_called_once()
        (node_id, rcvd_payload) = done_callback.call_args[0]
        assert node_id == target_node_id
        assert rcvd_payload.hardware_revision == payload.hardware_revision
        assert rcvd_payload.software_revision == payload.software_revision
        assert rcvd_payload.id_distribution == payload.id_distribution
        assert rcvd_payload.header_type == payload.header_type

    def test_request_broadcast(self, mock_iface, generic_instance):
        inst = generic_instance
        payload = make_payload()
        done_callback = Mock()

        ids_service = StdIdentification(inst, payload, 253)
        with pytest.raises(CanasError) as e:
            ids_service.request(CANAS_BROADCAST_NODE_ID, done_callback)
        assert e.value.code == CANAS_ERR_QUOTA_EXCEEDED

        # Re-init with enough slots
        ids_service = StdIdentification(inst, payload, 254)
        ids_service.request(CANAS_BROADCAST_NODE_ID, done_callback)

        for node in range(1, CANAS_MAX_NODES + 1):
            if node == inst.config.node_id:
                continue

            for i in range(IFACE_COUNT):
                mock_iface['timestamp'] += 100
                frm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, node,
                                          CANAS_DATATYPE_UCHAR4, SERVICE_CODE, 0,
                                          payload.hardware_revision, payload.software_revision,
                                          payload.id_distribution, payload.header_type)
                inst.update(i, frm_response, mock_iface['timestamp'])

        assert done_callback.call_count == CANAS_MAX_NODES - 1

        # Test timeouts
        done_callback.reset_mock()
        ids_service.request(CANAS_BROADCAST_NODE_ID, done_callback)

        responded_nodes = {12, 23, 123}
        for node in responded_nodes:
            mock_iface['timestamp'] += 100
            frm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, node,
                                      CANAS_DATATYPE_UCHAR4, SERVICE_CODE, 0,
                                      payload.hardware_revision, payload.software_revision,
                                      payload.id_distribution, payload.header_type)
            inst.update(node % IFACE_COUNT, frm_response,
                        mock_iface['timestamp'])

        assert done_callback.call_count == 3

        mock_iface['timestamp'] += 100000000
        inst.update(-1, None, mock_iface['timestamp'])

        assert done_callback.call_count == CANAS_MAX_NODES - 1
        # Check that the last calls were timeouts (payload is None)
        for call in done_callback.call_args_list:
            if call[0][0] not in responded_nodes:
                assert call[0][1] is None

    def test_request_mixed(self, mock_iface, generic_instance):
        inst = generic_instance
        payload = make_payload()
        done_callback = Mock()
        foreign_node_id = inst.config.node_id + 1

        ids_service = StdIdentification(inst, payload, 255)

        ids_service.request(foreign_node_id, done_callback)
        ids_service.request(CANAS_BROADCAST_NODE_ID, done_callback)

        for node in range(1, CANAS_MAX_NODES + 1):
            if node == inst.config.node_id:
                continue
            mock_iface['timestamp'] += 100
            frm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, node,
                                      CANAS_DATATYPE_UCHAR4, SERVICE_CODE, 0,
                                      payload.hardware_revision, payload.software_revision,
                                      payload.id_distribution, payload.header_type)
            inst.update(node % IFACE_COUNT, frm_response,
                        mock_iface['timestamp'])

        assert done_callback.call_count == 254

        # Last response for the unicast request
        frm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, foreign_node_id,
                                  CANAS_DATATYPE_UCHAR4, SERVICE_CODE, 0,
                                  payload.hardware_revision, payload.software_revision,
                                  payload.id_distribution, payload.header_type)
        mock_iface['timestamp'] += 100
        inst.update(0, frm_response, mock_iface['timestamp'])
        mock_iface['timestamp'] += 100
        inst.update(0, frm_response, mock_iface['timestamp'])
        mock_iface['timestamp'] += 100
        inst.update(0, frm_response, mock_iface['timestamp'])

        assert done_callback.call_count == 255
