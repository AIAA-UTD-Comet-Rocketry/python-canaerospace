from src.canaerospace.frame import CANAeroFrame, CANASMessage, CANASMessageData
from src.canaerospace.enums import DataType
from src.canaerospace.constants import DUMP_BUF_LEN
from src.canaerospace.driver import CANFlag


class TestDump:
    def test_can_frame_buf_space(self):
        """
        This test mirrors the C++ test 'DumpTest, CanFrameBufSpace'.
        It checks if the string representation of a CANAeroFrame fits within
        the expected buffer length.
        """
        can_id = 1234
        redund_chan_id = 255
        if redund_chan_id:
            can_id |= (redund_chan_id << 16) | CANFlag.EFF.value()

        frm = CANAeroFrame.build(
            can_id=can_id,
            node_id=0,
            data_type=DataType.URESVD,
            service_code=0,
            message_code=0,
            values=(0xde, 0xad, 0xbe, 0xef)
        )

        dump_str = str(frm)
        assert len(dump_str) < DUMP_BUF_LEN - 2

    def test_message_buf_space(self):
        """
        This test mirrors the C++ test 'DumpTest, MessageBufSpace'.
        It checks if the string representation of a CANASMessage fits within
        the expected buffer length.
        """
        msg_data = CANASMessageData(
            type=DataType.URESVD,
            length=4,
            data=b'\xde\xad\xbe\xef'
        )

        msg = CANASMessage(
            can_id=0x4D2,
            node_id=42,
            service_code=1,
            message_code=2,
            data=msg_data
        )

        dump_str = str(msg)
        assert len(dump_str) < DUMP_BUF_LEN - 2
