from unittest.mock import Mock

from src.canaerospace.frame import build
from src.canaerospace.enums import DataType, ServiceCode, CANAeroMessageTypeID
from src.canaerospace.services import NodeServiceHandler
from tests.conftest import MY_NODE_ID


def make_message(msg_id, node_id, data_type: DataType, srv_code, msg_code, *payload):
    return build(
        can_id=msg_id,
        node_id=node_id,
        data_type=data_type,
        service_code=srv_code,
        message_code=msg_code,
        values=payload)


class TestStdSrvFPS:
    def test_incoming_request(self):
        # Arrange
        send_callback = Mock()
        handler = NodeServiceHandler(send_callback, MY_NODE_ID)
        security_code = 123

        # Act
        request_message = make_message(
            msg_id=CANAeroMessageTypeID.NODE_SERVICE_HIGH.value[1] - 1,
            node_id=MY_NODE_ID,
            data_type=DataType.NODATA,
            srv_code=int(ServiceCode.FPS),
            msg_code=security_code)
        handler.on_request(request_message)

        # Assert
        send_callback.assert_called_once()
        response_message = send_callback.call_args[0][0]

        assert response_message.can_id == request_message.can_id + 1
        assert response_message.service_code == int(ServiceCode.FPS)
        # Current implementation always returns 0 (OK)
        assert response_message.message_code == 0
        assert response_message.data_type == DataType.NODATA
