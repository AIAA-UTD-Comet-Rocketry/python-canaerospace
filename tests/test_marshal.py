
import pytest

from canaerospace.marshal import host_to_network, network_to_host
from canaerospace.message import MessageData
from canaerospace.constants import (
    CANAS_DATATYPE_RESVD_BEGIN_, CANAS_DATATYPE_UDEF_END_, CANAS_DATATYPE_ULONG,
    CANAS_DATATYPE_USHORT2, CANAS_DATATYPE_UDEF_BEGIN_, CANAS_DATATYPE_NODATA,
    CANAS_DATATYPE_RESVD_END_, CANAS_DATATYPE_BLONG, CANAS_DATATYPE_CHAR
)
from canaerospace.error import CanasError, CANAS_ERR_BAD_DATA_TYPE, CANAS_ERR_ARGUMENT


class TestMarshal:
    def test_host_to_network_errors(self):
        msg_data = MessageData()

        msg_data.type = CANAS_DATATYPE_RESVD_BEGIN_
        with pytest.raises(CanasError) as e:
            host_to_network(msg_data)
        assert e.value.code == CANAS_ERR_BAD_DATA_TYPE

        msg_data.type = CANAS_DATATYPE_UDEF_END_
        msg_data.length = 5
        with pytest.raises(CanasError) as e:
            host_to_network(msg_data)
        assert e.value.code == CANAS_ERR_BAD_DATA_TYPE

    def test_host_to_network(self):
        msg_data = MessageData()

        msg_data.container.ULONG = 0xdeadbeef
        msg_data.type = CANAS_DATATYPE_ULONG
        msg_data.length = 123  # Must be ignored
        payload = host_to_network(msg_data)
        assert payload == b'\xde\xad\xbe\xef'

        msg_data.container.USHORT2 = [0xcafe, 0xface]
        msg_data.type = CANAS_DATATYPE_USHORT2
        payload = host_to_network(msg_data)
        assert payload == b'\xca\xfe\xfa\xce'

        msg_data.type = CANAS_DATATYPE_UDEF_BEGIN_
        msg_data.length = 3
        msg_data.container.UCHAR4 = [12, 34, 56, 78]
        payload = host_to_network(msg_data)
        assert payload == bytes([12, 34, 56])

        msg_data.type = CANAS_DATATYPE_UDEF_END_
        msg_data.length = 0
        msg_data.container.LONG = 0x1deface1
        payload = host_to_network(msg_data)
        assert payload == b''

    def test_network_to_host_errors(self):
        payload = b''

        with pytest.raises(CanasError) as e:
            network_to_host(payload, 5, CANAS_DATATYPE_NODATA)
        assert e.value.code == CANAS_ERR_BAD_DATA_TYPE

        with pytest.raises(CanasError) as e:
            network_to_host(payload, 0, CANAS_DATATYPE_RESVD_BEGIN_)
        assert e.value.code == CANAS_ERR_BAD_DATA_TYPE

        with pytest.raises(CanasError) as e:
            network_to_host(payload, 4, CANAS_DATATYPE_RESVD_END_)
        assert e.value.code == CANAS_ERR_BAD_DATA_TYPE

        with pytest.raises(CanasError) as e:
            network_to_host(payload, 3, CANAS_DATATYPE_BLONG)
        assert e.value.code == CANAS_ERR_BAD_DATA_TYPE

        with pytest.raises(CanasError) as e:
            network_to_host(payload, 2, CANAS_DATATYPE_CHAR)
        assert e.value.code == CANAS_ERR_BAD_DATA_TYPE

    def test_network_to_host(self):
        payload = b'\xde\xad\xbe\xef'
        msg_data = network_to_host(payload, 4, CANAS_DATATYPE_ULONG)
        assert msg_data.container.ULONG == 0xdeadbeef

        payload = b'\xde\xad\xbe'
        msg_data = network_to_host(payload, 3, CANAS_DATATYPE_UDEF_BEGIN_)
        assert msg_data.container.UCHAR3[0] == 0xde
        assert msg_data.container.UCHAR3[1] == 0xad
        assert msg_data.container.UCHAR3[2] == 0xbe
