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


class TestStdSrvIDS:
    def test_ids_request(self):
        # Arrange
        send_callback = Mock()
        handler = NodeServiceHandler(send_callback, MY_NODE_ID)
        handler.set_ids_info(hw_rev=1, sw_rev=2,
                             identifier_distribution=3, header_type=4)

        # Act
        request_frame = make_frame(
            msg_id=CANAeroMessageTypeID.NODE_SERVICE_LOW.value[0].value,
            node_id=MY_NODE_ID,
            data_type=DataType.NODATA,
            srv_code=int(ServiceCode.IDS),
            msg_code=0)
        handler.on_request(request_frame)

        # Assert
        send_callback.assert_called_once()
        response_frame: CANAeroFrame = send_callback.call_args[0][0]

        assert response_frame.can_id == request_frame.can_id + 1
        assert response_frame.service_code == int(ServiceCode.IDS)
        assert response_frame.data_type == DataType.UCHAR4
        assert response_frame.values() == (1, 2, 3, 4)
