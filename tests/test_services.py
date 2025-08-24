from src.canaerospace import CANAeroFrame
from src.canaerospace.enums import ServiceCode, DataType
from src.canaerospace.services import NodeServiceHandler


class Recorder:

    def __init(self):
        self._last = None

    def __call__(self, last):
        self._last = last

    @property
    def last(self) -> CANAeroFrame:
        return self._last

def test_ids_roundtrip():
    recorder = Recorder()
    node_serv_handler = NodeServiceHandler(recorder, node_id=0x01)
    node_serv_handler.set_ids_info(
        hw_rev=1, sw_rev=1
    )

    request = CANAeroFrame.build(
        can_id=0x01,
        node_id=0x01,
        data_type=DataType.NODATA,
        service_code=int(ServiceCode.IDS),
        message_code=1
    )

    node_serv_handler.on_request(request)

    response = recorder.last
    assert response is not None
    assert response.can_id == 0x01
    assert response.data_type == DataType.NODATA
    assert response.data == bytes([1,1,0,0]) # hw_rev, sw_rev information

def test_css_ack():
    recorder = Recorder()
    node_serv_handler = NodeServiceHandler(recorder, node_id=0x01)
    request = CANAeroFrame.build(
        can_id=0x02,
        node_id=0x01,
        data_type=DataType.NODATA,
        service_code=int(ServiceCode.CSS),
        message_code=2
    )
    node_serv_handler.on_request(request)
    assert recorder.last is not None
    assert recorder.last.can_id == 0x02
    assert recorder.last.message_code == 2