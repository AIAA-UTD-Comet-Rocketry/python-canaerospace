import pytest
from src.canaerospace.api import CANASMessageData
from src.canaerospace.driver import CANFlag
from src.canaerospace.errors import CANASError
from src.canaerospace.frame import CANAeroFrame, CANASMessage
from src.canaerospace.enums import DataType, ErrorCode, CANAeroMessageTypeID
from src.canaerospace.datatypes import pack, unpack
from tests.conftest import IFACE_COUNT, MY_NODE_ID


def make_frame(msg_id, redund_chan_id, node_id, data_type: DataType, srv_code, msg_code, *payload):
    if redund_chan_id:
        msg_id |= (redund_chan_id << 16) | CANFlag.EFF.value()

    return CANAeroFrame.build(
        can_id=msg_id,
        node_id=node_id,
        data_type=data_type,
        service_code=srv_code,
        message_code=msg_code,
        values=payload)


class TestCore:
    def test_simple(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.update_timestamp(IFACE_COUNT - 1, None, 1)
        frm = make_frame(123, 0, 90, DataType.NODATA, 0, 1)

        with pytest.raises(CANASError) as e:
            inst.update_timestamp(IFACE_COUNT, frm.can_frame, 2)
        assert e.value.code == ErrorCode.ARGUMENT

        with pytest.raises(CANASError) as e:
            inst.update_timestamp(-1, frm.can_frame, 3)
        assert e.value.code == ErrorCode.ARGUMENT

        inst.update_timestamp(IFACE_COUNT, None, 2)
        inst.update_timestamp(-1, None, 3)

        for i in range(IFACE_COUNT):
            assert len(mock_iface.filters[i]) == 1
            assert mock_iface.filters[i][0].mask == CANFlag.RTR.value

    def test_data_validation(self, generic_instance):
        inst = generic_instance

        frm = make_frame(123, 0, MY_NODE_ID, DataType.CHAR2, 0, 1, ord('a'))
        with pytest.raises(CANASError) as e:
            inst.update_timestamp(0, frm.can_frame, 1)
        assert e.value.code == ErrorCode.BAD_DATA_TYPE

        frm = make_frame(123, 0, MY_NODE_ID, DataType.ACHAR,
                         0, 1, ord('a'), ord('b'), ord('c'))
        with pytest.raises(CANASError) as e:
            inst.update_timestamp(0, frm.can_frame, 1)
        assert e.value.code == ErrorCode.BAD_DATA_TYPE

        frm = make_frame(123, 0, MY_NODE_ID, DataType.RESVD, 0, 1)
        with pytest.raises(CANASError) as e:
            inst.update_timestamp(0, frm.can_frame, 1)
        assert e.value.code == ErrorCode.BAD_DATA_TYPE

        frm = make_frame(123, 0, MY_NODE_ID, DataType.URESVD, 0, 1)
        inst.update_timestamp(0, frm.can_frame, 1)

        frm = make_frame(123, 0, MY_NODE_ID, DataType.FLOAT,
                         0, 1, 0.0, 0.0, 0.0, 0.0)
        inst.update_timestamp(0, frm.can_frame, 1)

    def test_param_ignoring(self, mock_iface, generic_instance):
        inst = generic_instance
        frm = make_frame(123, 0, MY_NODE_ID, DataType.ACHAR2,
                         0, 1, ord('a'), ord('b'))
        inst.update_timestamp(0, frm.can_frame, 1)
        mock_iface.param_callback.assert_not_called()
        mock_iface.hook_callback.assert_called_once()

    def test_param_reception(self, mock_iface, generic_instance):
        inst = generic_instance
        frm = make_frame(123, 0, 90, DataType.ACHAR2, 0, 1, ord('a'), ord('b'))

        with pytest.raises(ValueError):
            inst.param_subscribe(123, 0, mock_iface.param_callback)

        inst.param_subscribe(123, 8, mock_iface.param_callback)
        inst.update_timestamp(0, frm.can_frame, 1)

        mock_iface.param_callback.assert_called_once()
        mock_iface.hook_callback.assert_called_once()

        cb_args = mock_iface.param_callback.call_args[0][0]
        assert cb_args.message.node_id == 90
        assert cb_args.message.service_code == 0
        assert cb_args.message.message_code == 1
        assert len(cb_args.message.data) == 2
        assert cb_args.message.data_type == DataType.ACHAR2
        assert cb_args.message.values()[0] == ord('a')
        assert cb_args.message.values()[1] == ord('b')

    def test_repeated_param_filtering(self, mock_iface, generic_instance):
        inst = generic_instance
        frm = make_frame(123, 0, 90, DataType.ACHAR2, 0, 1, ord('a'), ord('b'))
        inst.param_subscribe(123, 8, mock_iface.param_callback)

        inst.update_timestamp(0, frm.can_frame, 1)
        assert mock_iface.param_callback.call_count == 1

        inst.update_timestamp(1, frm.can_frame, 1)
        assert mock_iface.param_callback.call_count == 1

        mock_iface.timestamp = 60 * 1000 * 1000
        inst.update_timestamp(1, frm.can_frame, mock_iface.timestamp)
        assert mock_iface.param_callback.call_count == 2
        assert mock_iface.hook_callback.call_count == 3

    def test_param_publication(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.param_advertise(123, False)
        with pytest.raises(ValueError):
            inst.param_advertise(123, True)

        with pytest.raises(ValueError):
            inst.param_advertise(
                CANAeroMessageTypeID.NODE_SERVICE_LOW.value[0].value, False)

        packed_data = pack(DataType.ACHAR2, ord('a'), ord('b'))
        data = CANASMessageData(type=DataType.ACHAR2,
                                length=len(packed_data), data=packed_data)

        mock_iface.send_returns = [0] * IFACE_COUNT
        with pytest.raises(RuntimeError):  # Expecting a driver error
            inst.param_publish(123, data, 34)

        mock_iface.send_counter = [0] * IFACE_COUNT
        mock_iface.send_dump = [None] * IFACE_COUNT
        mock_iface.drv_send.reset_mock()

        mock_iface.send_returns = [0, 1, 1]
        inst.param_publish(123, data, 34)

        with pytest.raises(ValueError):
            inst.param_publish(124, data, 34)

        reference = make_frame(
            123, 0, MY_NODE_ID, DataType.ACHAR2, 34, 1, ord('a'), ord('b'))
        for i in range(IFACE_COUNT):
            assert mock_iface.send_counter[i] == 1
            sent_frame = mock_iface.send_dump[i]
            assert sent_frame.id == reference.can_id
            assert sent_frame.data == reference.encode()
            assert sent_frame.dlc == len(reference.encode())

    def test_param_publication_with_interlacing(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.param_advertise(123, True)

        packed_data = pack(DataType.ACHAR2, ord('a'), ord('b'))
        data = CANASMessageData(type=DataType.ACHAR2,
                                length=len(packed_data), data=packed_data)

        mock_iface.send_returns = [1] * IFACE_COUNT

        inst.param_publish(123, data, 34)
        inst.param_publish(123, data, 34)
        inst.param_publish(123, data, 34)

        for i in range(IFACE_COUNT):
            assert mock_iface.send_counter[i] == 1
            reference = make_frame(
                123, 0, MY_NODE_ID, DataType.ACHAR2, 34, i, ord('a'), ord('b'))
            sent_frame = mock_iface.send_dump[i]
            assert sent_frame.id == reference.can_id
            assert sent_frame.data == reference.encode()
            assert sent_frame.dlc == len(reference.encode())

    def test_service_ignoring(self, mock_iface, generic_instance):
        inst = generic_instance
        frm = make_frame(196, 2, MY_NODE_ID, DataType.ULONG,
                         8, 1, 0xde, 0xad, 0xfa, 0xce)
        inst.update_timestamp(1, frm.can_frame, 1)

        frm = make_frame(196, 2, MY_NODE_ID, DataType.RESVD, 8, 1)
        with pytest.raises(CANASError) as e:
            inst.update_timestamp(1, frm.can_frame, 1)
        assert e.value.code == ErrorCode.BAD_DATA_TYPE

        mock_iface.srv_poll_callback.assert_not_called()
        mock_iface.srv_request_callback.assert_not_called()
        mock_iface.srv_response_callback.assert_not_called()
        assert mock_iface.hook_callback.call_count == 1
        hook_args = mock_iface.hook_callback.call_args[0][0]
        assert unpack(hook_args.message.data.type,
                      hook_args.message.data.data)[0] == 0xdeadface

        inst.service_register(8, mock_iface.srv_poll_callback,
                              mock_iface.srv_request_callback, mock_iface.srv_response_callback)
        inst.service_register(9, mock_iface.srv_poll_callback,
                              mock_iface.srv_request_callback, mock_iface.srv_response_callback)
        inst.service_register(10, None, None, None)

        with pytest.raises(ValueError):
            inst.service_register(8, None, None, None)

        with pytest.raises(ValueError):
            inst.service_unregister(11)

        frm = make_frame(196, 2, 1, DataType.URESVD, 8, 1, 0xca, 0xfe)
        inst.update_timestamp(2, frm.can_frame, 2)
        mock_iface.srv_poll_callback.assert_not_called()
        mock_iface.srv_request_callback.assert_not_called()
        mock_iface.srv_response_callback.assert_not_called()
        assert mock_iface.hook_callback.call_count == 2

        frm = make_frame(2000, 2, MY_NODE_ID,
                         DataType.URESVD, 11, 1, 0xca, 0xfe)
        inst.update_timestamp(2, frm.can_frame, 2)
        mock_iface.srv_poll_callback.assert_not_called()
        mock_iface.srv_request_callback.assert_not_called()
        mock_iface.srv_response_callback.assert_not_called()
        assert mock_iface.hook_callback.call_count == 3

        inst.service_unregister(9)
        inst.service_unregister(8)
        inst.service_unregister(10)

    def test_service_poll(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.service_register(8, mock_iface.srv_poll_callback,
                              mock_iface.srv_request_callback, mock_iface.srv_response_callback)
        inst.service_register(9, mock_iface.srv_poll_callback,
                              mock_iface.srv_request_callback, mock_iface.srv_response_callback)
        inst.service_register(10, None, None, None)

        inst.update_timestamp(0, None, 1)
        mock_iface.srv_poll_callback.assert_not_called()
        mock_iface.hook_callback.assert_not_called()

        inst.update_timestamp(-1, None, 1000000)
        assert mock_iface.srv_poll_callback.call_count == 2
        mock_iface.hook_callback.assert_not_called()

        frm = make_frame(196, 2, MY_NODE_ID, DataType.NODATA, 48, 1)
        with pytest.raises(CANASError) as e:
            inst.update_timestamp(-1, frm.can_frame, 2000000)
        assert e.value.code == ErrorCode.ARGUMENT
        with pytest.raises(CANASError) as e:
            inst.update_timestamp(IFACE_COUNT, frm.can_frame, 2000000)
        assert e.value.code == ErrorCode.ARGUMENT

        inst.update_timestamp(2, frm.can_frame, 2000000)
        assert mock_iface.srv_poll_callback.call_count == 4
        assert mock_iface.hook_callback.call_count == 1

        inst.update_timestamp(-1, None, 2000001)
        assert mock_iface.srv_poll_callback.call_count == 4
        assert mock_iface.hook_callback.call_count == 1

        inst.update_timestamp(IFACE_COUNT, None, 3000000)
        assert mock_iface.srv_poll_callback.call_count == 6
        assert mock_iface.hook_callback.call_count == 1

        mock_iface.srv_request_callback.assert_not_called()
        mock_iface.srv_response_callback.assert_not_called()

    def test_service_reception(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.service_register(
            8, None, mock_iface.srv_request_callback, mock_iface.srv_response_callback)

        frm = make_frame(128, 2, MY_NODE_ID, DataType.ULONG,
                         8, 1, 0xde, 0xad, 0xfa, 0xce)
        inst.update_timestamp(0, frm.can_frame, 1)
        assert mock_iface.srv_request_callback.call_count == 1
        assert mock_iface.srv_response_callback.call_count == 0

        cb_args = mock_iface.srv_request_callback.call_args[0][0]
        assert cb_args.service_channel == 0
        assert cb_args.timestamp_usec == 1
        assert cb_args.message.values()[0] == 0xdeadface
        assert cb_args.message.data_type == DataType.ULONG
        assert cb_args.message.service_code == 8
        assert cb_args.message.node_id == MY_NODE_ID

        inst.config.service_channel = 101
        frm = make_frame(2003, 56, MY_NODE_ID + 1, DataType.URESVD, 8, 1)
        inst.update_timestamp(0, frm.can_frame, 2)
        assert mock_iface.srv_request_callback.call_count == 1
        assert mock_iface.srv_response_callback.call_count == 1

    def test_service_repetitions(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.service_register(8, mock_iface.srv_poll_callback,
                              mock_iface.srv_request_callback, mock_iface.srv_response_callback)

        frm = make_frame(196, 2, MY_NODE_ID, DataType.ULONG,
                         8, 1, 0xde, 0xad, 0xfa, 0xce)

        inst.update_timestamp(0, frm.can_frame, 1)
        assert mock_iface.srv_request_callback.call_count == 1
        assert mock_iface.hook_callback.call_count == 1

        inst.update_timestamp(0, frm.can_frame, 10)
        assert mock_iface.srv_request_callback.call_count == 2
        assert mock_iface.hook_callback.call_count == 2

        inst.update_timestamp(1, frm.can_frame, 20)
        inst.update_timestamp(2, frm.can_frame, 30)
        inst.update_timestamp(1, frm.can_frame, 40)
        inst.update_timestamp(2, frm.can_frame, 50)
        assert mock_iface.srv_request_callback.call_count == 2
        assert mock_iface.hook_callback.call_count == 6

        inst.update_timestamp(2, frm.can_frame, 60)
        inst.update_timestamp(1, frm.can_frame, 70)
        inst.update_timestamp(0, frm.can_frame, 80)
        assert mock_iface.srv_request_callback.call_count == 3
        assert mock_iface.hook_callback.call_count == 9

        inst.update_timestamp(0, frm.can_frame, 60 * 1000000)
        inst.update_timestamp(1, frm.can_frame, 120 * 1000000)
        inst.update_timestamp(2, frm.can_frame, 180 * 1000000)
        assert mock_iface.srv_poll_callback.call_count == 3
        assert mock_iface.srv_request_callback.call_count == 6
        assert mock_iface.hook_callback.call_count == 12

    def test_service_state(self, generic_instance):
        inst = generic_instance

        state1 = object()
        state2 = object()
        state3 = 12345

        inst.service_register(8, None, None, None, pstate=state1)
        inst.service_register(9, None, None, None, pstate=state2)
        inst.service_register(10, None, None, None)

        assert inst.service_get_state(8) is state1
        assert inst.service_get_state(9) is state2

        inst.service_set_state(9, state3)
        assert inst.service_get_state(9) == state3

        inst.service_set_state(8, None)
        assert inst.service_get_state(8) is None

        with pytest.raises(ValueError):
            inst.service_get_state(88)

        with pytest.raises(ValueError):
            inst.service_set_state(88, None)

    def test_service_sending(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.config.service_channel = 2

        packed_data = pack(DataType.ULONG, 0xdeface11)
        msg_data = CANASMessageData(
            type=DataType.ULONG, length=len(packed_data), data=packed_data)
        msg = CANASMessage(can_id=0, node_id=MY_NODE_ID + 1,
                           service_code=8, message_code=123, data=msg_data)

        mock_iface.send_returns = [0, 1, 1]

        with pytest.raises(TypeError):
            inst.service_send_request(None)

        inst.service_send_request(msg)

        reference = make_frame(132, 0, msg.node_id,
                               DataType.ULONG, 8, 123, 0xde, 0xfa, 0xce, 0x11)
        for i in range(IFACE_COUNT):
            assert mock_iface.send_counter[i] == 1
            sent_frame = mock_iface.send_dump[i]
            assert sent_frame.id == reference.can_id
            assert sent_frame.data == reference.encode()
            assert sent_frame.dlc == len(reference.encode())

        msg.node_id = MY_NODE_ID
        with pytest.raises(ValueError):
            inst.service_send_request(msg)

        with pytest.raises(ValueError):
            inst.service_send_response(
                msg, CANAeroMessageTypeID.NODE_SERVICE_LOW.value[0].value - 1)

        msg.node_id = MY_NODE_ID + 1
        with pytest.raises(ValueError):
            inst.service_send_response(msg, 2)

        msg.node_id = MY_NODE_ID
        inst.service_send_response(msg, 2)

        reference = make_frame(133, 0, msg.node_id,
                               DataType.ULONG, 8, 123, 0xde, 0xfa, 0xce, 0x11)
        for i in range(IFACE_COUNT):
            assert mock_iface.send_counter[i] == 2
            sent_frame = mock_iface.send_dump[i]
            assert sent_frame.id == reference.can_id
            assert sent_frame.data == reference.encode()
            assert sent_frame.dlc == len(reference.encode())
