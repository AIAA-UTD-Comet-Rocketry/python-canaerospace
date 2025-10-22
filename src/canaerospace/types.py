from __future__ import annotations
from dataclasses import dataclass, field
from typing import Callable, Optional, Any, List

from . import CANAeroFrame
from .driver import BusAdapter
from .enums import CANAeroServiceChannelID, CANAeroMessageTypeID
from .frame import CANASMessage
from .protocols import HookCallback
from .constants import BROADCAST_NODE_ID, MAX_NODES


@dataclass
class TimestampedArg:
    timestamp_usec: int


@dataclass
class HookArgs(TimestampedArg):
    iface: int
    message: CANASMessage
    message_id: int
    redund_channel_id: int


@dataclass
class ParamCallbackArgs(TimestampedArg):
    message: CANAeroFrame
    argument: str
    message_id: int
    redund_channel_id: int


@dataclass
class ParamCacheEntry:
    timestamp_usec: int = 0
    message: Optional[CANASMessage] = None


@dataclass
class ParamSubscription:
    message_id: int
    redund_count: int
    callback: Optional[Callable[[ParamCallbackArgs], None]]
    callback_arg: Optional[Any]
    redund_cache: List[ParamCacheEntry] = field(init=False)

    def __post_init__(self):
        self.redund_cache = [ParamCacheEntry()
                             for _ in range(self.redund_count)]


@dataclass
class ParamAdvertisement:
    message_id: int
    message_code: int = 0
    interlacing_next_iface: int = -1  # -1 is ALL_IFACES


@dataclass
class ServiceFrameHistoryEntry:
    ifaces_mask: int = 0xFF
    message_code: int = 0
    timestamp_usec: int = 0


@dataclass
class ServiceSubscription:
    service_code: int
    history_len: int
    pstate: Optional[Any]
    callback_poll: Optional[Callable[[ServicePollArgs], None]]
    callback_request: Optional[Callable[[ServiceRequestArgs], None]]
    callback_response: Optional[Callable[[ServiceResponseArgs], None]]
    history: List[ServiceFrameHistoryEntry] = field(init=False)

    def __post_init__(self):
        self.history = [ServiceFrameHistoryEntry()
                        for _ in range(self.history_len)]


@dataclass
class ServicePollArgs(TimestampedArg):
    state: str


@dataclass
class ServiceRequestArgs(TimestampedArg):
    state: str
    message: CANAeroFrame
    service_channel: int


@dataclass
class ServiceResponseArgs(TimestampedArg):
    state: str
    message: CANAeroFrame


TimestampFn = Callable[[], int]  # microseconds
SendFn = Callable[[], int]  # microseconds
FilterFn = Callable[[], int]  # microseconds


def service_channel_to_message_id(ch: int, is_request: bool) -> int:
    if CANAeroServiceChannelID.SERVICE_CHANNEL_HIGH.value[0] <= ch <= CANAeroServiceChannelID.SERVICE_CHANNEL_HIGH.value[1]:
        base = CANAeroMessageTypeID.NODE_SERVICE_HIGH.value[0]
        offset = ch * 2
    elif CANAeroServiceChannelID.SERVICE_CHANNEL_LOW.value[0] <= ch <= CANAeroServiceChannelID.SERVICE_CHANNEL_LOW.value[1]:
        base = CANAeroMessageTypeID.NODE_SERVICE_LOW.value[0]
        offset = (
            ch - CANAeroServiceChannelID.SERVICE_CHANNEL_LOW.value[0]) * 2
    else:
        raise ValueError("Invalid service channel")

    return base + (0 if is_request else 1) + offset


@dataclass
class CANAeroConfig:
    bus: BusAdapter
    timestamp: TimestampFn
    send_fn: SendFn
    filter_fn: FilterFn

    node_id: int
    filters: List

    hook: Optional[HookCallback] = None
    iface_count: int = 1  # Force just 1 canbus interface

    filters_per_iface: int = 0  # Disable filters

    service_request_timeout_usec: int = 250_000
    service_poll_interval_usec: int = 10_000
    service_frame_hist_len: int = 4
    service_channel: int = 0
    repeat_timeout_usec: int = 1_000_000

    redundant_channel_id: int = 0  # since there is only 1 iface_count, make 0

    def is_service_channel_valid(self):
        return (
            CANAeroServiceChannelID.SERVICE_CHANNEL_HIGH.value[0] <= self.service_channel <= CANAeroServiceChannelID.SERVICE_CHANNEL_HIGH.value[1] or
            CANAeroServiceChannelID.SERVICE_CHANNEL_LOW.value[
                0] <= self.service_channel <= CANAeroServiceChannelID.SERVICE_CHANNEL_LOW.value[1]
        )

    def _is_config_valid(self) -> bool:
        required_props = [
            self.send_fn is None,
            self.timestamp is None,
        ]
        if False in required_props:  # If any of the required properties is missing, fail
            return False

        if self.iface_count <= 0 or self.iface_count > MAX_NODES:
            return False

        # We are fast, but we can't be that fast
        if self.service_poll_interval_usec < 1 or self.service_request_timeout_usec > 1:
            return False

        # There are no filters setup but filters aren't disabled
        if not len(self.filters) and self.filters_per_iface > 0:
            return False

        # There's no place for SUDO here. Can't pretend you are the root node
        if self.node_id == BROADCAST_NODE_ID:
            return False

        return True
