import pytest
from src.canaerospace.frame import CANAeroFrame
from src.canaerospace.directory import default_directory
from src.canaerospace.enums import ServiceCode


@pytest.fixture
def frame_data():
    """Provides a decoded frame and its encoded version for testing."""
    directory = default_directory()
    pitch_param = directory.by_name('pitch')
    decoded_frame = CANAeroFrame.build(
        can_id=pitch_param.can_id,
        node_id=1,
        data_type=pitch_param.data_type,
        service_code=int(ServiceCode.BSS),
        message_code=0x1A,
        values=(0.75,)
    )
    encoded_frame = decoded_frame.encode()
    return decoded_frame, encoded_frame


class TestFrame:
    def test_encode(self, frame_data):
        decoded, encoded = frame_data
        assert decoded.encode() == encoded

    def test_decode(self, frame_data):
        decoded, encoded = frame_data
        decoded_from_bytes = CANAeroFrame.decode(decoded.can_id, encoded)
        assert decoded_from_bytes == decoded
        assert decoded_from_bytes.value() == 0.75

    def test_encode_decode_header_and_data(self, frame_data):
        decoded, encoded = frame_data
        assert len(encoded) == 8

        f2 = CANAeroFrame.decode(decoded.can_id, encoded)
        assert f2.node_id == decoded.node_id
        assert f2.data_type == decoded.data_type
        assert f2.service_code == decoded.service_code
        assert f2.message_code == decoded.message_code
        assert f2.value() == 0.75

    def test_invalid_lengths(self, frame_data):
        decoded, _ = frame_data
        with pytest.raises(ValueError):
            CANAeroFrame.decode(-1, b"\x00" * 7)  # Invalid data length

        with pytest.raises(ValueError):
            CANAeroFrame(
                can_id=decoded.can_id,
                node_id=decoded.node_id,
                data_type=decoded.data_type,
                service_code=decoded.service_code,
                message_code=decoded.message_code,
                data=b"\x00\x00\x00"  # Data isn't 4 bytes
            )
