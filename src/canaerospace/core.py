from enum import Enum
from mailbox import Message
from typing import Optional, Tuple
from .driver import CAN_MASK_STDID, CAN_MASK_EXTID, CANFlag, CANFrame
from .api import CANAerospaceInstance, CANAeroConfig
from .enums import CANAeroMessageTypeID, MessageGroupID

# from .message import CANAeroMessage, CANAeroMessageData

DEFAULT_REPEAT_TIMEOUT_USED = 30 * 1_000_000
ALL_IFACES = -1
REDUND_CHAN_MULT = 65536


class MessageGroup:
    @staticmethod
    def detect_message_group_id_from_id(msg_id: int) -> MessageGroupID:
        if (
                MessageGroup.range_inclusive(msg_id, *CANAeroMessageTypeID.EMERGENCY_EVENTS.value) or
                MessageGroup.range_inclusive(msg_id, *CANAeroMessageTypeID.USER_DEFINED_HIGH.value) or
                MessageGroup.range_inclusive(msg_id, *CANAeroMessageTypeID.NORMAL_OPERATION.value) or
                MessageGroup.range_inclusive(msg_id, *CANAeroMessageTypeID.USER_DEFINED_LOW.value) or
                MessageGroup.range_inclusive(
                    msg_id, *CANAeroMessageTypeID.DEBUG_SERVICE.value)
        ):
            return MessageGroupID.PARAMETER
        if (
            MessageGroup.range_inclusive(msg_id, *CANAeroMessageTypeID.NODE_SERVICE_HIGH.value) or
            MessageGroup.range_inclusive(
                msg_id, *CANAeroMessageTypeID.NODE_SERVICE_LOW.value)
        ):
            return MessageGroupID.SERVICE

        # The msg_id of the message isn't something we were expecting. Short of panic, return a Whiskey Tango Foxtrot type
        return MessageGroupID.WTF

    @staticmethod
    def range_inclusive(x: int, min_v: int, max_v: int) -> bool:
        return min_v <= x <= max_v

    @staticmethod
    def diff_u8(first: int, second: int) -> int:
        diff = first - second
        if diff <= -128:
            return 256 + diff
        elif diff >= 127:
            return diff - 256
        return diff
