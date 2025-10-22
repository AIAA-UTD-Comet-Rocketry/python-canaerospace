from unittest.mock import Mock

from src.canaerospace.frame import CANAeroFrame
from src.canaerospace.enums import DataType, ServiceCode, CANAeroMessageTypeID
from src.canaerospace.services import NodeServiceHandler
from tests.conftest import MY_NODE_ID


def make_frame(msg_id, node_id, data_type: DataType, srv_code, msg_code, *payload):
    return CANAeroFrame.build(
        can_id=msg_id,
        node_id=node_id,
        data_type=data_type,
        service_code=srv_code,
        message_code=msg_code,
        values=payload)


class TestStdData:
    def test_dds_request(self):
        # Arrange
        send_callback = Mock()
        handler = NodeServiceHandler(send_callback, MY_NODE_ID)

        # Act
        request_frame = make_frame(
            msg_id=CANAeroMessageTypeID.NODE_SERVICE_LOW.value[0].value,
            node_id=MY_NODE_ID,
            data_type=DataType.MEMID,
            srv_code=int(ServiceCode.DDS),
            msg_code=123)
        handler.on_request(request_frame)

        # Assert
        send_callback.assert_called_once()
        response_frame: CANAeroFrame = send_callback.call_args[0][0]

        assert response_frame.can_id == request_frame.can_id + 1
        assert response_frame.service_code == int(ServiceCode.DDS)
        assert response_frame.data_type == DataType.LONG
        assert response_frame.values() == (0,)  # Current implementation returns 0

    def test_dus_request(self):
        # Arrange
        send_callback = Mock()
        handler = NodeServiceHandler(send_callback, MY_NODE_ID)

        # Act
        request_frame = make_frame(
            msg_id=CANAeroMessageTypeID.NODE_SERVICE_LOW.value[0].value,
            node_id=MY_NODE_ID,
            data_type=DataType.MEMID,
            srv_code=int(ServiceCode.DUS),
            msg_code=456)
        handler.on_request(request_frame)

        # Assert
        send_callback.assert_called_once()
        response_frame: CANAeroFrame = send_callback.call_args[0][0]

        assert response_frame.can_id == request_frame.can_id + 1
        assert response_frame.service_code == int(ServiceCode.DUS)
        assert response_frame.data_type == DataType.LONG
        assert response_frame.values() == (0,)  # Current implementation returns 0
