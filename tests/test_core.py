
import pytest
from unittest.mock import Mock, call

from src.canaerospace.api import CANAeroConfig
from src.canaerospace.core import CANAerospaceInstance
from src.canaerospace.driver import BusAdapter, CANFlag, CANFrame
from src.canaerospace.errors import CANASError
from src.canaerospace.frame import CANAeroFrame, CANASMessage, CANASMessageData
from src.canaerospace.enums import DataType, ErrorCode, CANAeroServiceChannelID

# From test.hpp
IFACE_COUNT = 3
MY_NODE_ID = 42


@pytest.fixture
def mock_iface():
    """A mock canaerospace interface."""
    iface = {
        'send_returns': [1] * IFACE_COUNT,
        'filter_return': 0,
        'send_dump': [None] * IFACE_COUNT,
        'send_counter': [0] * IFACE_COUNT,
        'filters': [[] for _ in range(IFACE_COUNT)],
        'timestamp': 1
    }

    def drv_send(iface_idx, frame):
        assert 0 <= iface_idx < IFACE_COUNT
        iface['send_dump'][iface_idx] = frame
        iface['send_counter'][iface_idx] += 1
        return iface['send_returns'][iface_idx]

    def drv_filter(iface_idx, filters):
        assert 0 <= iface_idx < IFACE_COUNT
        iface['filters'][iface_idx] = filters
        return iface['filter_return']

    def get_timestamp():
        return iface['timestamp']

    iface['drv_send'] = Mock(side_effect=drv_send)
    iface['drv_filter'] = Mock(side_effect=drv_filter)
    iface['get_timestamp'] = Mock(side_effect=get_timestamp)
    iface['hook_callback'] = Mock()
    iface['param_callback'] = Mock()
    iface['srv_poll_callback'] = Mock()
    iface['srv_request_callback'] = Mock()
    iface['srv_response_callback'] = Mock()

    return iface


@pytest.fixture
def generic_instance(mock_iface):
    """A generic Canas instance for testing."""
    config = CANAeroConfig(
        bus=BusAdapter(),
        node_id=MY_NODE_ID,
        iface_count=IFACE_COUNT,
        filters=[],
        send_fn=mock_iface['drv_send'],
        filter_fn=mock_iface['drv_filter'],
        timestamp=mock_iface['get_timestamp'],
        hook=mock_iface['hook_callback'],
    )

    inst = CANAerospaceInstance(config=config)
    return inst


def make_frame(msg_id, redund_chan_id, node_id, data_type: DataType, srv_code, msg_code, payload):

    if redund_chan_id:
        msg_id |= (redund_chan_id << 16) | CANFlag.EFF  # CANAS_CAN_FLAG_EFF

    return CANAeroFrame.build(
        can_id=msg_id,
        node_id=node_id,
        data_type=data_type,
        service_code=srv_code,
        message_code=msg_code,
        values=payload)


class TestCore:
    def test_simple(self, mock_iface, generic_instance):
        # with pytest.raises(TypeError):
        #     Canas(Canas.Config())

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
            assert len(mock_iface['filters'][i]) == 1
            assert mock_iface['filters'][i][0].mask == CANFlag.EFF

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

        frm = make_frame(123, 0, MY_NODE_ID, DataType.FLOAT, 0, 1, 0, 0, 0, 0)
        inst.update_timestamp(0, frm.can_frame, 1)

    def test_param_ignoring(self, mock_iface, generic_instance):
        inst = generic_instance
        frm = make_frame(123, 0, MY_NODE_ID, DataType.ACHAR2,
                         0, 1, ord('a'), ord('b'))
        inst.update_timestamp(0, frm.can_frame, 1)
        mock_iface['param_callback'].assert_not_called()
        mock_iface['hook_callback'].assert_called_once()

    def test_param_reception(self, mock_iface, generic_instance):
        inst = generic_instance
        frm = make_frame(123, 0, 90, DataType.ACHAR2, 0, 1, ord('a'), ord('b'))

        with pytest.raises(CANASError) as e:
            inst.param_subscribe(123, 0, mock_iface['param_callback'])
        assert e.value.code == ErrorCode.BAD_REDUND_CHAN

        inst.param_subscribe(123, 8, mock_iface['param_callback'])
        inst.update_timestamp(0, frm.can_frame, 1)

        mock_iface['param_callback'].assert_called_once()
        mock_iface['hook_callback'].assert_called_once()

        cb_args = mock_iface['param_callback'].call_args[0][0]
        assert cb_args.message.node_id == 90
        assert cb_args.message.service_code == 0
        assert cb_args.message.message_code == 1
        assert cb_args.message.data.length == 2
        assert cb_args.message.data.type == DataType.ACHAR2
        assert cb_args.message.data.container.ACHAR2[0] == ord('a')
        assert cb_args.message.data.container.ACHAR2[1] == ord('b')

    def test_repeated_param_filtering(self, mock_iface, generic_instance):
        inst = generic_instance
        frm = make_frame(123, 0, 90, DataType.ACHAR2, 0, 1, ord('a'), ord('b'))
        inst.param_subscribe(123, 8, mock_iface['param_callback'])

        inst.update_timestamp(0, frm.can_frame, 1)
        assert mock_iface['param_callback'].call_count == 1

        inst.update_timestamp(1, frm.can_frame, 1)
        assert mock_iface['param_callback'].call_count == 1

        mock_iface['timestamp'] = 60 * 1000 * 1000
        inst.update_timestamp(1, frm.can_frame, mock_iface['timestamp'])
        assert mock_iface['param_callback'].call_count == 2
        assert mock_iface['hook_callback'].call_count == 3

    def test_param_publication(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.param_advertise(123, False)
        with pytest.raises(CANASError) as e:
            inst.param_advertise(123, True)
        assert e.value.code == ErrorCode.ENTRY_EXISTS

        with pytest.raises(CANASError) as e:
            inst.param_advertise(
                CANAeroServiceChannelID.SERVICE_CHANNEL_LOW.value[0], False)
        assert e.value.code == ErrorCode.BAD_MESSAGE_ID

        # @TODO Fix this direct conversion from cpp to use frames and encoding
        """
        data = CANASMessageData(type=DataType.ACHAR2, length=2, data=[ord('a'), ord('b')])
        data.type = CANAS_DATATYPE_ACHAR2
        data.container.ACHAR2 = [ord('a'), ord('b')]

        mock_iface['send_returns'] = [0] * IFACE_COUNT
        with pytest.raises(CANASError) as e:
            inst.param_publish(123, data, 34)
        assert e.value.code == CANAS_ERR_DRIVER

        mock_iface['send_counter'] = [0] * IFACE_COUNT
        mock_iface['send_dump'] = [None] * IFACE_COUNT
        mock_iface['drv_send'].reset_mock()

        mock_iface['send_returns'] = [0, 1, 1]
        inst.param_publish(123, data, 34)

        with pytest.raises(CANASError) as e:
            inst.param_publish(124, data, 34)
        assert e.value.code == CANAS_ERR_NO_SUCH_ENTRY

        reference = make_frame(123, 0, MY_NODE_ID, CANAS_DATATYPE_ACHAR2, 34, 1, ord('a'), ord('b'))
        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            sent_frame = mock_iface['send_dump'][i]
            assert sent_frame.id == reference.id
            assert sent_frame.data == reference.data
            assert sent_frame.dlc == reference.dlc
        """

    def test_param_publication_with_interlacing(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.param_advertise(123, True)

        """
        data = MessageData()
        data.type = CANAS_DATATYPE_ACHAR2
        data.container.ACHAR2 = [ord('a'), ord('b')]

        mock_iface['send_returns'] = [1] * IFACE_COUNT

        inst.param_publish(123, data, 34)
        inst.param_publish(123, data, 34)
        inst.param_publish(123, data, 34)

        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            reference = make_frame(123, 0, MY_NODE_ID, CANAS_DATATYPE_ACHAR2, 34, i, ord('a'), ord('b'))
            sent_frame = mock_iface['send_dump'][i]
            assert sent_frame.id == reference.id
            assert sent_frame.data == reference.data
            assert sent_frame.dlc == reference.dlc
        """

    def test_service_ignoring(self, mock_iface, generic_instance):
        inst = generic_instance
        frm = make_frame(196, 2, MY_NODE_ID, DataType.ULONG,
                         8, 1, 0xde, 0xad, 0xfa, 0xce)
        inst.update_timestamp(1, frm.can_frame, 1)

        frm = make_frame(196, 2, MY_NODE_ID, DataType.RESVD, 8, 1)
        with pytest.raises(CANASError) as e:
            inst.update_timestamp(1, frm.can_frame, 1)
        assert e.value.code == ErrorCode.BAD_DATA_TYPE

        mock_iface['srv_poll_callback'].assert_not_called()
        mock_iface['srv_request_callback'].assert_not_called()
        mock_iface['srv_response_callback'].assert_not_called()
        assert mock_iface['hook_callback'].call_count == 1
        hook_args = mock_iface['hook_callback'].call_args[0][0]
        assert hook_args.message.data.container.ULONG == 0xdeadface

        inst.service_register(8, mock_iface['srv_poll_callback'],
                              mock_iface['srv_request_callback'], mock_iface['srv_response_callback'])
        inst.service_register(9, mock_iface['srv_poll_callback'],
                              mock_iface['srv_request_callback'], mock_iface['srv_response_callback'])
        inst.service_register(10, None, None, None)

        with pytest.raises(CANASError) as e:
            inst.service_register(8, None, None, None)
        assert e.value.code == ErrorCode.ENTRY_EXISTS

        with pytest.raises(CANASError) as e:
            inst.service_unregister(11)
        assert e.value.code == ErrorCode.NO_SUCH_ENTRY

        frm = make_frame(196, 2, 1, DataType.URESVD, 8, 1, 0xca, 0xfe)
        inst.update_timestamp(2, frm.can_frame, 2)
        mock_iface['srv_poll_callback'].assert_not_called()
        mock_iface['srv_request_callback'].assert_not_called()
        mock_iface['srv_response_callback'].assert_not_called()
        assert mock_iface['hook_callback'].call_count == 2

        frm = make_frame(2000, 2, MY_NODE_ID,
                         DataType.URESVD, 11, 1, 0xca, 0xfe)
        inst.update_timestamp(2, frm.can_frame, 2)
        mock_iface['srv_poll_callback'].assert_not_called()
        mock_iface['srv_request_callback'].assert_not_called()
        mock_iface['srv_response_callback'].assert_not_called()
        assert mock_iface['hook_callback'].call_count == 3

        inst.service_unregister(9)
        inst.service_unregister(8)
        inst.service_unregister(10)

    def test_service_poll(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.service_register(8, mock_iface['srv_poll_callback'],
                              mock_iface['srv_request_callback'], mock_iface['srv_response_callback'])
        inst.service_register(9, mock_iface['srv_poll_callback'],
                              mock_iface['srv_request_callback'], mock_iface['srv_response_callback'])
        inst.service_register(10, None, None, None)

        inst.update_timestamp(0, None, 1)
        mock_iface['srv_poll_callback'].assert_not_called()
        mock_iface['hook_callback'].assert_not_called()

        inst.update_timestamp(-1, None, 1000000)
        assert mock_iface['srv_poll_callback'].call_count == 2
        mock_iface['hook_callback'].assert_not_called()

        frm = make_frame(196, 2, MY_NODE_ID, DataType.NODATA, 48, 1)
        with pytest.raises(CANASError) as e:
            inst.update_timestamp(-1, frm.can_frame, 2000000)
        assert e.value.code == ErrorCode.ARGUMENT
        with pytest.raises(CANASError) as e:
            inst.update_timestamp(IFACE_COUNT, frm.can_frame, 2000000)
        assert e.value.code == ErrorCode.ARGUMENT

        inst.update_timestamp(2, frm.can_frame, 2000000)
        assert mock_iface['srv_poll_callback'].call_count == 4
        assert mock_iface['hook_callback'].call_count == 1

        inst.update_timestamp(-1, None, 2000001)
        assert mock_iface['srv_poll_callback'].call_count == 4
        assert mock_iface['hook_callback'].call_count == 1

        inst.update_timestamp(IFACE_COUNT, None, 3000000)
        assert mock_iface['srv_poll_callback'].call_count == 6
        assert mock_iface['hook_callback'].call_count == 1

        mock_iface['srv_request_callback'].assert_not_called()
        mock_iface['srv_response_callback'].assert_not_called()

    def test_service_reception(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.service_register(
            8, None, mock_iface['srv_request_callback'], mock_iface['srv_response_callback'])

        frm = make_frame(128, 2, MY_NODE_ID, DataType.ULONG,
                         8, 1, 0xde, 0xad, 0xfa, 0xce)
        inst.update_timestamp(0, frm.can_frame, 1)
        assert mock_iface['srv_request_callback'].call_count == 1
        assert mock_iface['srv_response_callback'].call_count == 0

        cb_args = mock_iface['srv_request_callback'].call_args[0][0]
        assert cb_args.service_channel == 0
        assert cb_args.timestamp_usec == 1
        assert cb_args.message.data.container.ULONG == 0xdeadface
        assert cb_args.message.data.type == DataType.ULONG
        assert cb_args.message.service_code == 8
        assert cb_args.message.node_id == MY_NODE_ID

        inst.config.service_channel = 101
        frm = make_frame(2003, 56, MY_NODE_ID + 1, DataType.URESVD, 8, 1)
        inst.update_timestamp(0, frm.can_frame, 2)
        assert mock_iface['srv_request_callback'].call_count == 1
        assert mock_iface['srv_response_callback'].call_count == 1

    def test_service_repetitions(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.service_register(8, mock_iface['srv_poll_callback'],
                              mock_iface['srv_request_callback'], mock_iface['srv_response_callback'])

        frm = make_frame(196, 2, MY_NODE_ID, DataType.ULONG,
                         8, 1, 0xde, 0xad, 0xfa, 0xce)

        inst.update_timestamp(0, frm.can_frame, 1)
        assert mock_iface['srv_request_callback'].call_count == 1
        assert mock_iface['hook_callback'].call_count == 1

        inst.update_timestamp(0, frm.can_frame, 10)
        assert mock_iface['srv_request_callback'].call_count == 2
        assert mock_iface['hook_callback'].call_count == 2

        inst.update_timestamp(1, frm.can_frame, 20)
        inst.update_timestamp(2, frm.can_frame, 30)
        inst.update_timestamp(1, frm.can_frame, 40)
        inst.update_timestamp(2, frm.can_frame, 50)
        assert mock_iface['srv_request_callback'].call_count == 2
        assert mock_iface['hook_callback'].call_count == 6

        inst.update_timestamp(2, frm.can_frame, 60)
        inst.update_timestamp(1, frm.can_frame, 70)
        inst.update_timestamp(0, frm.can_frame, 80)
        assert mock_iface['srv_request_callback'].call_count == 3
        assert mock_iface['hook_callback'].call_count == 9

        inst.update_timestamp(0, frm.can_frame, 60 * 1000000)
        inst.update_timestamp(1, frm.can_frame, 120 * 1000000)
        inst.update_timestamp(2, frm.can_frame, 180 * 1000000)
        assert mock_iface['srv_poll_callback'].call_count == 3
        assert mock_iface['srv_request_callback'].call_count == 6
        assert mock_iface['hook_callback'].call_count == 12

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

        with pytest.raises(CANASError) as e:
            inst.service_get_state(88)
        assert e.value.code == ErrorCode.NO_SUCH_ENTRY

        with pytest.raises(CANASError) as e:
            inst.service_set_state(88, None)
        assert e.value.code == ErrorCode.NO_SUCH_ENTRY

    def test_service_sending(self, mock_iface, generic_instance):
        inst = generic_instance
        inst.config.service_channel = 2

        msg = Message()
        msg.message_code = 123
        msg.node_id = MY_NODE_ID + 1
        msg.service_code = 8
        msg.data.type = DataType.ULONG
        msg.data.container.ULONG = 0xdeface11

        mock_iface['send_returns'] = [0, 1, 1]

        with pytest.raises(TypeError):
            inst.service_send_request(None)

        inst.service_send_request(msg)

        reference = make_frame(132, 0, msg.node_id,
                               DataType.ULONG, 8, 123, 0xde, 0xfa, 0xce, 0x11)
        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 1
            sent_frame = mock_iface['send_dump'][i]
            assert sent_frame.id == reference.can_id
            assert sent_frame.data == reference.data
            assert sent_frame.dlc == len(reference.can_data)

        msg.node_id = MY_NODE_ID
        with pytest.raises(CANASError) as e:
            inst.service_send_request(msg)
        assert e.value.code == ErrorCode.BAD_NODE_ID

        with pytest.raises(CANASError) as e:
            inst.service_send_response(
                msg, CANAeroServiceChannelID.SERVICE_CHANNEL_HIGH.value[0] + 1)
        assert e.value.code == ErrorCode.BAD_SERVICE_CHAN

        msg.node_id = MY_NODE_ID + 1
        with pytest.raises(CANASError) as e:
            inst.service_send_response(msg, 2)
        assert e.value.code == ErrorCode.BAD_NODE_ID

        msg.node_id = MY_NODE_ID
        inst.service_send_response(msg, 2)

        reference = make_frame(133, 0, msg.node_id,
                               DataType.ULONG, 8, 123, 0xde, 0xfa, 0xce, 0x11)
        for i in range(IFACE_COUNT):
            assert mock_iface['send_counter'][i] == 2
            sent_frame: CANFrame = mock_iface['send_dump'][i]
            assert sent_frame.id == reference.can_id
            assert sent_frame.data == reference.data
            assert sent_frame.dlc == len(reference.can_data)
