from unittest.mock import Mock

from src.canaerospace.enums import CANAeroMessageTypeID, DataType, ServiceCode
from src.canaerospace.frame import build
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


class TestStdSrvNSS:
    def test_nss_request(self):
        # Arrange
        send_callback = Mock()
        handler = NodeServiceHandler(send_callback, MY_NODE_ID)

        # Act
        request_message = make_message(
            msg_id=CANAeroMessageTypeID.NODE_SERVICE_LOW.value[0],
            node_id=MY_NODE_ID,
            data_type=DataType.NODATA,
            srv_code=int(ServiceCode.NSS),
            msg_code=0)
        handler.on_request(request_message)

        # Assert
        send_callback.assert_called_once()
        response_message = send_callback.call_args[0][0]

        assert response_message.can_id == request_message.can_id + 1
        assert response_message.service_code == int(ServiceCode.NSS)
        assert response_message.data_type == DataType.NODATA
        assert response_message.values() == ()  # No data for NSS
