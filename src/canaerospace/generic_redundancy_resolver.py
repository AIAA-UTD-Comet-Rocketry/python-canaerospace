import math
import sys
from dataclasses import dataclass, field
from typing import Optional, List
from enum import IntEnum

from src.canaerospace.api import TimestampFn
from src.canaerospace.utils import canaerospace_logger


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
    # fom = Figure Of Merit
    fom: float = -sys.float_info.max
    last_update_timestamp_usec: int = 0


@dataclass
class CANAerospaceGRRInstance:
    _instantiated = False
    config: Optional[CANAerospaceGRRConfig] = None
    channels: List[CANAerospaceGRRChannelState] = field(default_factory=list)
    active_channel: int = 0
    last_switch_timestamp_usec: int = 0

    def __post_init__(self):
        if self.config is None:
            return
        self.channels = [CANAerospaceGRRChannelState()
                         for _ in range(self.config.num_channels)]

    @staticmethod
    def _validate_active_channel(redundant_channel: int, config_num_channels: int) -> bool:
        if config_num_channels <= redundant_channel:
            canaerospace_logger.error(f"{redundant_channel=} exceeds {
                                      config_num_channels=}")
            return False
        return True

    def override_active_channel(self, redundant_channel: int, timestamp_fn: TimestampFn) -> Optional[int]:
        if not self._validate_active_channel(redundant_channel, self.config.num_channels):
            return None
        self.active_channel = redundant_channel
        self.last_switch_timestamp_usec = timestamp_fn()
        return 0

    def get_last_switch_timestamp(self) -> int:
        return self.last_switch_timestamp_usec

    def update(self, redundant_channel: int, fom: float, timestamp: int) -> Optional[int]:
        if not self._validate_active_channel(redundant_channel, self.config.num_channels) or timestamp == 0:
            return None

        if math.isnan(fom):
            fom = -sys.float_info.max

        updating_channel = self.channels[redundant_channel]
        updating_channel.fom = fom
        updating_channel.last_update_timestamp_usec = self.last_switch_timestamp_usec

        active_channel = self.channels[self.active_channel]
        reason = CANAerospaceSwitchReasons.REASON_NONE

        if self.last_switch_timestamp_usec == 0:  # First ever switch
            reason = CANAerospaceSwitchReasons.REASON_INIT

        # Update Switch Reason by timeout
        if reason == CANAerospaceSwitchReasons.REASON_NONE and redundant_channel != self.active_channel:
            time_threshold = active_channel.last_update_timestamp_usec + \
                self.config.channel_timeout_usec
            if updating_channel.last_update_timestamp_usec > time_threshold:
                reason = CANAerospaceSwitchReasons.REASON_TIMEOUT

        # By FOM
        if reason == CANAerospaceSwitchReasons.REASON_NONE and redundant_channel != self.active_channel:
            fom_threshold = active_channel.fom + self.config.fom_hysteresis
            fom_switch_dead_time = self.last_switch_timestamp_usec + \
                self.config.min_fom_switch_interval_usec
            if updating_channel.fom > fom_threshold and timestamp > fom_switch_dead_time:
                reason = CANAerospaceSwitchReasons.REASON_FOM

        if reason != CANAerospaceSwitchReasons.REASON_NONE:
            canaerospace_logger.debug(f'Selecting better channel {
                                      active_channel=} --> {redundant_channel=}; Reason: {reason}')
            self.active_channel = redundant_channel
            self.last_switch_timestamp_usec = timestamp

        return reason
