from src.canaerospace import CANAeroFrame, DataType
from src.canaerospace.enums import ServiceCode


def test_encode_decode_float():
    frame = CANAeroFrame.build(
        can_id=350,
        node_id=1,
        data_type=DataType.FLOAT,
        service_code=int(ServiceCode.BSS),
        message_code=0x1A, values=(0.75,)
    )
    encoded = frame.encode()
    decoded_frame = CANAeroFrame.decode(350, encoded)
    assert decoded_frame.node_id == 1
    assert decoded_frame.data_type == DataType.FLOAT
    assert decoded_frame.values()[0] == 0.75
