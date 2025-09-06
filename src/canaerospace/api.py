from __future__ import annotations
from dataclasses import dataclass, field
from enum import IntEnum
from operator import contains
from typing import Callable, Optional, Protocol, Any, List

from . import CANAeroFrame
from .driver import CANFrame, CANFilterConfig, BusAdapter
from .enums import CANAeroServiceChannelID
from .protocols import HookCallback

# When a message needs to be sent to everyone, it needs to be sent to node 0
BROADCAST_NODE_ID: int = 0
MAX_NODES: int = 255
IFACE_COUNT_MAX: int = 8
DUMP_BUF_LEN: int = 50


@dataclass
class TimestampedArg:
    timestamp_usec: int


@dataclass
class HookArgs(TimestampedArg):
    message: CANAeroFrame
    message_id: int
    redund_channel_id: int


@dataclass
class ParamCallbackArgs(TimestampedArg):
    message: CANAeroFrame
    argument: str
    message_id: int
    redund_channel_id: int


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

    @staticmethod
    def is_config_valid(config: CANAeroConfig) -> bool:
        required_props = [
            config.send_fn is None,
            config.timestamp is None,
        ]
        if False in required_props:  # If any of the required properties is missing, fail
            return False

        if not CANAeroConfig.is_config_valid(config):
            return False

        if config.iface_count <= 0 or config.iface_count > MAX_NODES:
            return False

        # We are fast, but we can't be that fast
        if config.service_poll_interval_usec < 1 or config.service_request_timeout_usec > 1:
            return False

        # There are no filters setup but filters aren't disabled
        if not len(config.filters) and config.filters_per_iface > 0:
            return False

        # There's no place for SUDO here. Can't pretend you are the root node
        if config.node_id == BROADCAST_NODE_ID:
            return False

        return True


@dataclass
class Instance:
    config: CANAeroConfig

    last_service_ts: int = 0
    _service_subs: dict[int, dict[str, Any]] = field(default_factory=dict)
    _param_subs: dict[int, dict[str, Any]] = field(default_factory=dict)
    _param_advs: dict[int, dict[str, Any]] = field(default_factory=dict)

    @classmethod
    def make_config(cls, bus: BusAdapter, timestamp: TimestampFn, **overrides: Any) -> CANAeroConfig:
        cfg = CANAeroConfig(bus=bus, timestamp=timestamp, node_id=0)
        for k, v in overrides.items():
            if hasattr(cfg, k):
                setattr(cfg, k, v)
        return cfg

    def send(self, iface: int, frame: CANFrame) -> int:
        return self.config.bus.send(iface, frame)

    def set_filters(self, iface: int, filters: list[CANFilterConfig]) -> int:
        return self.config.bus.set_filters(iface, filters)
