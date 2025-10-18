
import pytest

from canaerospace.can_frame import CanFrame
from canaerospace.message import Message
from canaerospace.constants import CANAS_DATATYPE_UDEF_BEGIN_, CANAS_DUMP_BUF_LEN
from canaerospace.util import dump_can_frame, dump_message


def make_frame(msg_id, redund_chan_id, node_id, data_type, srv_code, msg_code, *payload):
    frame_data = [node_id, data_type, srv_code, msg_code] + list(payload)
    frame_id = msg_id
    if redund_chan_id:
        frame_id |= (redund_chan_id << 16) | 0x80000000  # CANAS_CAN_FLAG_EFF

    return CanFrame(id=frame_id, data=bytes(frame_data), dlc=len(frame_data))


class TestDump:
    def test_can_frame_buf_space(self):
        frm = make_frame(1234, 255, 0, CANAS_DATATYPE_UDEF_BEGIN_,
                         0, 0, 0xde, 0xad, 0xbe, 0xef)
        dump_str = dump_can_frame(frm)
        assert len(dump_str) < CANAS_DUMP_BUF_LEN - 2

    def test_message_buf_space(self):
        msg = Message()
        msg.data.length = 4
        msg.data.type = CANAS_DATATYPE_UDEF_BEGIN_

        dump_str = dump_message(msg)
        assert len(dump_str) < CANAS_DUMP_BUF_LEN - 2
