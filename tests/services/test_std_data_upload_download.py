from unittest.mock import Mock

from src.canaerospace.frame import build
from src.canaerospace.enums import DataType, ServiceCode, CANAeroMessageTypeID
from src.canaerospace.services import NodeServiceHandler
from tests.conftest import MY_NODE_ID


nsl_min = CANAeroMessageTypeID.NODE_SERVICE_LOW.value[0]


def make_message(msg_id, node_id, data_type: DataType, srv_code, msg_code, *payload):
    return build(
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
        request_message = make_message(
            nsl_min,
            MY_NODE_ID,
            DataType.NODATA,
            int(ServiceCode.DDS.value),
            123
        )

        handler.on_request(request_message)

        # Assert
        send_callback.assert_called_once()
        response_message = send_callback.call_args[0][0]

        assert response_message.can_id == request_message.can_id + 1
        assert response_message.service_code == int(ServiceCode.DDS.value)
        assert response_message.data_type == DataType.LONG
        assert response_message.values() == (0,)

    def test_dus_request(self):
        # Arrange
        send_callback = Mock()
        handler = NodeServiceHandler(send_callback, MY_NODE_ID)

        # Act
        request_message = make_message(
            nsl_min,
            MY_NODE_ID,
            DataType.NODATA,
            int(ServiceCode.DUS.value),
            255
        )
        handler.on_request(request_message)

        # Assert
        send_callback.assert_called_once()
        response_message = send_callback.call_args[0][0]

        assert response_message.can_id == request_message.can_id + 1
        assert response_message.service_code == int(ServiceCode.DUS.value)
        assert response_message.data_type == DataType.LONG
        assert response_message.values() == (0,)
