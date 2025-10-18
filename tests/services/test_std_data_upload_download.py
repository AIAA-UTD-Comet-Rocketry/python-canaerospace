
import pytest
from unittest.mock import Mock
import struct

from canaerospace.core import Canas
from canaerospace.can_frame import CanFrame
from canaerospace.services.std_data_upload_download import (
    StdData, SERVICE_CODE_DDS, SERVICE_CODE_DUS, CANAS_SRV_DDS_RESPONSE_XON, CANAS_SRV_DDS_RESPONSE_ABORT,
    CANAS_SRV_DUS_RESPONSE_OK, CANAS_SRV_DATA_SESSION_OK
)
from canaerospace.constants import (
    CANAS_MSGTYPE_NODE_SERVICE_LOW_MIN, CANAS_DATATYPE_MEMID, CANAS_DATATYPE_LONG, CANAS_DATATYPE_CHKSUM,
    CANAS_DATATYPE_UCHAR4, CANAS_DATATYPE_UCHAR2, CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN, CANAS_DATATYPE_UCHAR3,
    CANAS_BROADCAST_NODE_ID
)
from canaerospace.error import CanasError, CANAS_ERR_ENTRY_EXISTS, CANAS_ERR_ARGUMENT, CANAS_ERR_BAD_NODE_ID

# From test.hpp
IFACE_COUNT = 3
MY_NODE_ID = 42
UPDATE_TIME_STEP = 20000
PAYLOAD_BYTES_PER_MESSAGE = 4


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


def msgcount_by_datalen(datalen):
    return ((datalen - 1) // PAYLOAD_BYTES_PER_MESSAGE) + 1


def compute_checksum(data):
    return sum(data)


class TestStdData:
    def test_dds_transmission(self, mock_iface, generic_instance):
        inst = generic_instance
        slave_dl_req_cb = Mock()
        slave_dl_done_cb = Mock()
        slave_ul_req_cb = Mock()
        data_service = StdData(inst, 3, slave_dl_req_cb,
                               slave_dl_done_cb, slave_ul_req_cb)

        remote_node_id = inst.config.node_id + 1
        memid = 0xdeadbeef
        data = b"'You promised me Mars colonies. Instead, I got Facebook.' - Buzz Aldrin"
        checksum = compute_checksum(data)
        msgcount = msgcount_by_datalen(len(data))

        master_dl_done_cb = Mock()
        cb_arg = object()
        data_service.download_to(
            remote_node_id, memid, data, master_dl_done_cb, cb_arg)

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            msg = extract_canas_message_data(mock_iface['send_dump'][i])
            assert msg['node_id'] == remote_node_id
            assert msg['service_code'] == SERVICE_CODE_DDS
            assert msg['data_type'] == CANAS_DATATYPE_MEMID
            assert msg['message_code'] == msgcount
            unpacked_memid, = struct.unpack('>I', msg['payload'])
            assert unpacked_memid == memid

        sdrm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, remote_node_id,
                                   CANAS_DATATYPE_LONG, SERVICE_CODE_DDS, 0,
                                   0, 0, 0, 1)  # XON
        inst.update(0, sdrm_response)
        master_dl_done_cb.assert_not_called()

        for i in range(msgcount):
            mock_iface['timestamp'] += UPDATE_TIME_STEP
            inst.update(-1, None, mock_iface['timestamp'])

        checksum_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, remote_node_id,
                                       CANAS_DATATYPE_CHKSUM, SERVICE_CODE_DDS, 0,
                                       *struct.pack('>I', checksum))
        mock_iface['timestamp'] += UPDATE_TIME_STEP
        inst.update(1, checksum_response, mock_iface['timestamp'])

        master_dl_done_cb.assert_called_once()
        (args,) = master_dl_done_cb.call_args[0]
        assert args.parg is cb_arg
        assert args.node_id == remote_node_id
        assert args.memid == memid
        assert args.status == CANAS_SRV_DATA_SESSION_OK

    def test_dds_reception(self, mock_iface, generic_instance):
        inst = generic_instance
        slave_dl_req_cb = Mock(return_value=CANAS_SRV_DDS_RESPONSE_XON)
        slave_dl_done_cb = Mock()
        slave_ul_req_cb = Mock()
        data_service = StdData(inst, 1, slave_dl_req_cb,
                               slave_dl_done_cb, slave_ul_req_cb)

        msgcount = 2
        memid = 0xdeadbeef
        sdrm_request = make_frame(CANAS_MSGTYPE_NODE_SERVICE_LOW_MIN, 0, inst.config.node_id,
                                  CANAS_DATATYPE_MEMID, SERVICE_CODE_DDS, msgcount,
                                  *struct.pack('>I', memid))

        payload_messages = [
            make_frame(CANAS_MSGTYPE_NODE_SERVICE_LOW_MIN, 0, inst.config.node_id,
                       CANAS_DATATYPE_UCHAR4, SERVICE_CODE_DDS, 0, *b'Hell'),
            make_frame(CANAS_MSGTYPE_NODE_SERVICE_LOW_MIN, 0, inst.config.node_id,
                       CANAS_DATATYPE_UCHAR2, SERVICE_CODE_DDS, 1, *b'o!')
        ]
        hello = b"Hello!"
        checksum = compute_checksum(hello)

        inst.update(0, sdrm_request)

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            msg = extract_canas_message_data(mock_iface['send_dump'][i])
            assert msg['node_id'] == inst.config.node_id
            assert msg['data_type'] == CANAS_DATATYPE_LONG
            assert msg['service_code'] == SERVICE_CODE_DDS
            assert msg['message_code'] == msgcount
            unpacked_resp, = struct.unpack('>i', msg['payload'])
            assert unpacked_resp == CANAS_SRV_DDS_RESPONSE_XON

        slave_dl_req_cb.assert_called_once_with(memid, 5)  # 5 is datalen

        for i in range(msgcount):
            mock_iface['timestamp'] += UPDATE_TIME_STEP
            inst.update(i % IFACE_COUNT,
                        payload_messages[i], mock_iface['timestamp'])

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 2
            msg = extract_canas_message_data(mock_iface['send_dump'][i])
            assert msg['data_type'] == CANAS_DATATYPE_CHKSUM
            unpacked_chk, = struct.unpack('>I', msg['payload'])
            assert unpacked_chk == checksum

        slave_dl_done_cb.assert_called_once()
        (memid_cb, data_cb) = slave_dl_done_cb.call_args[0]
        assert memid_cb == memid
        assert data_cb == hello

    def test_dus_reception(self, mock_iface, generic_instance):
        inst = generic_instance
        slave_dl_req_cb = Mock()
        slave_dl_done_cb = Mock()
        slave_ul_req_cb = Mock()
        data_service = StdData(inst, 2, slave_dl_req_cb,
                               slave_dl_done_cb, slave_ul_req_cb)

        remote_node_id = inst.config.node_id + 1
        memid = 0xdeadbeef
        the_cat = b"The cat"
        checksum = compute_checksum(the_cat)
        msgcount = msgcount_by_datalen(len(the_cat))

        payload_messages = [
            make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, remote_node_id,
                       CANAS_DATATYPE_UCHAR4, SERVICE_CODE_DUS, 0, *b'The '),
            make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, remote_node_id,
                       CANAS_DATATYPE_UCHAR3, SERVICE_CODE_DUS, 1, *b'cat')
        ]

        master_upload_done_cb = Mock()
        cb_arg = object()
        data_service.upload_from(remote_node_id, memid, len(
            the_cat), master_upload_done_cb, cb_arg)

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            msg = extract_canas_message_data(mock_iface['send_dump'][i])
            assert msg['node_id'] == remote_node_id
            assert msg['service_code'] == SERVICE_CODE_DUS
            assert msg['data_type'] == CANAS_DATATYPE_MEMID
            assert msg['message_code'] == msgcount
            unpacked_memid, = struct.unpack('>I', msg['payload'])
            assert unpacked_memid == memid

        surm_response = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, remote_node_id,
                                   CANAS_DATATYPE_LONG, SERVICE_CODE_DUS, 0,
                                   0, 0, 0, 0)  # OK
        mock_iface['timestamp'] += UPDATE_TIME_STEP
        inst.update(0, surm_response, mock_iface['timestamp'])

        for i in range(msgcount):
            mock_iface['timestamp'] += UPDATE_TIME_STEP
            inst.update(i % IFACE_COUNT,
                        payload_messages[i], mock_iface['timestamp'])

        master_upload_done_cb.assert_not_called()

        checksum_message = make_frame(CANAS_MSGTYPE_NODE_SERVICE_HIGH_MIN + 1, 0, remote_node_id,
                                      CANAS_DATATYPE_CHKSUM, SERVICE_CODE_DUS, msgcount - 1,
                                      *struct.pack('>I', checksum))
        mock_iface['timestamp'] += UPDATE_TIME_STEP
        inst.update(0, checksum_message, mock_iface['timestamp'])

        master_upload_done_cb.assert_called_once()
        (args,) = master_upload_done_cb.call_args[0]
        assert args.status == CANAS_SRV_DATA_SESSION_OK
        assert args.datalen == len(the_cat)
        assert args.memid == memid
        assert args.node_id == remote_node_id
        assert args.parg is cb_arg
        assert args.pdata == the_cat

    def test_dus_transmission(self, mock_iface, generic_instance):
        inst = generic_instance
        data = b"Strictly no elephants."
        checksum = compute_checksum(data)
        msgcount = msgcount_by_datalen(len(data))

        def slave_upload_request_callback(memid, expected_datalen):
            return CANAS_SRV_DUS_RESPONSE_OK, data

        slave_dl_req_cb = Mock()
        slave_dl_done_cb = Mock()
        data_service = StdData(inst, 1, slave_dl_req_cb,
                               slave_dl_done_cb, slave_upload_request_callback)

        memid = 0xdeadbeef
        surm_request = make_frame(CANAS_MSGTYPE_NODE_SERVICE_LOW_MIN, 0, inst.config.node_id,
                                  CANAS_DATATYPE_MEMID, SERVICE_CODE_DUS, msgcount,
                                  *struct.pack('>I', memid))
        inst.update(0, surm_request)

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            mock_iface['send_counter'][i] = 0  # Reset for next check
            msg = extract_canas_message_data(mock_iface['send_dump'][i])
            assert msg['node_id'] == inst.config.node_id
            assert msg['service_code'] == SERVICE_CODE_DUS
            assert msg['data_type'] == CANAS_DATATYPE_LONG
            assert msg['message_code'] == msgcount
            unpacked_resp, = struct.unpack('>i', msg['payload'])
            assert unpacked_resp == CANAS_SRV_DUS_RESPONSE_OK

        for i in range(msgcount + 2):
            mock_iface['timestamp'] += UPDATE_TIME_STEP
            inst.update(0, None, mock_iface['timestamp'])

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == msgcount + 1
            msg = extract_canas_message_data(mock_iface['send_dump'][i])
            assert msg['node_id'] == inst.config.node_id
            assert msg['service_code'] == SERVICE_CODE_DUS
            assert msg['data_type'] == CANAS_DATATYPE_CHKSUM
            unpacked_chk, = struct.unpack('>I', msg['payload'])
            assert unpacked_chk == checksum
