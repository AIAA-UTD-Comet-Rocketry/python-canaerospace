import math
import sys
from dataclasses import dataclass, field
from typing import Optional, List
from enum import IntEnum
from .utils import canaerospace_logger


class CANAerospaceSwitchReasons(IntEnum):
    REASON_NONE = 0
    REASON_INIT = 1
    REASON_TIMEOUT = 2
    REASON_FOM = 3


@dataclass
class CANAerospaceGRRConfig:
    channel_timeout_usec: int = 0
    fom_hysteresis: float = math.nan
    num_channels: int = 0
    min_fom_switch_interval_usec: int = 0

    def _config_ok(self) -> bool:
        if self.channel_timeout_usec < 1:
            return False

        if not math.isfinite(self.fom_hysteresis) or self.fom_hysteresis < 0.0:
            return False

        if self.num_channels < 1:
            return False

        if self.fom_hysteresis == 0.0 and self.min_fom_switch_interval_usec == 0:
            return False

        return True


@dataclass
class CANAerospaceGRRChannelState:
    fom: float = -sys.float_info.max
    last_update_timestamp_usec: int = 0


@dataclass
class CANAerospaceGRRInstance:
    config: CANAerospaceGRRConfig
    channels: List[CANAerospaceGRRChannelState] = field(init=False)
    active_channel: int = 0
    last_switch_timestamp_usec: int = 0

    def __post_init__(self):
        if not self.config._config_ok():
            raise ValueError("Invalid GRR configuration")
        self.channels = [CANAerospaceGRRChannelState()
                         for _ in range(self.config.num_channels)]

    def _validate_active_channel(self, redundant_channel: int) -> bool:
        return 0 <= redundant_channel < self.config.num_channels

    def override_active_channel(self, redundant_channel: int):
        if not self._validate_active_channel(redundant_channel):
            raise ValueError("Channel index out of range")
        self.active_channel = redundant_channel

    def get_last_switch_timestamp(self) -> int:
        return self.last_switch_timestamp_usec

    def get_channel_state(self, channel_index: int) -> tuple[float, int]:
        if not self._validate_active_channel(channel_index):
            raise IndexError("Channel index out of range")
        channel = self.channels[channel_index]
        return channel.fom, channel.last_update_timestamp_usec

    def get_active_channel(self) -> int:
        return self.active_channel

    def update(self, redundant_channel: int, fom: float, timestamp: int) -> Optional[int]:
        if not self._validate_active_channel(redundant_channel):
            raise ValueError("Channel index out of range")
        if timestamp == 0:
            raise ValueError("Invalid timestamp")

        if math.isnan(fom):
            fom = -sys.float_info.max

        updating_channel = self.channels[redundant_channel]
        updating_channel.fom = fom
        updating_channel.last_update_timestamp_usec = timestamp

        active_channel_state = self.channels[self.active_channel]
        reason = CANAerospaceSwitchReasons.REASON_NONE

        if self.last_switch_timestamp_usec == 0:  # First ever switch
            reason = CANAerospaceSwitchReasons.REASON_INIT
        elif redundant_channel != self.active_channel:
            # By Timeout
            time_threshold = active_channel_state.last_update_timestamp_usec + \
                self.config.channel_timeout_usec
            if timestamp > time_threshold:
                reason = CANAerospaceSwitchReasons.REASON_TIMEOUT

            # By FOM
            fom_threshold = active_channel_state.fom + self.config.fom_hysteresis
            fom_switch_dead_time = self.last_switch_timestamp_usec + \
                self.config.min_fom_switch_interval_usec
            if updating_channel.fom > fom_threshold and timestamp > fom_switch_dead_time:
                # Timeout has higher priority
                if reason != CANAerospaceSwitchReasons.REASON_TIMEOUT:
                    reason = CANAerospaceSwitchReasons.REASON_FOM

        if reason != CANAerospaceSwitchReasons.REASON_NONE:
            canaerospace_logger.debug(f'Selecting better channel {
                                      self.active_channel} --> {redundant_channel}; Reason: {reason.name}')
            self.active_channel = redundant_channel
            self.last_switch_timestamp_usec = timestamp

        return reason
