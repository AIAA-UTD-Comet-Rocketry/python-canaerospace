import pytest
import math

from src.canaerospace.generic_redundancy_resolver import (
    CANAerospaceGRRConfig as GrrConfig,
    CANAerospaceGRRInstance as Grr,
    CANAerospaceSwitchReasons
)


class TestGrr:
    def test_generic(self):
        cfg = GrrConfig()
        cfg.channel_timeout_usec = 20000
        cfg.fom_hysteresis = 0.2
        cfg.min_fom_switch_interval_usec = 500000
        cfg.num_channels = 3

        grr = Grr(config=cfg)

        # Initial state
        assert grr.get_active_channel() == 0
        assert grr.get_last_switch_timestamp() == 0

        for i in range(3):
            fom, timestamp = grr.get_channel_state(i)
            assert fom < -1e30  # Approx -FLT_MAX
            assert timestamp == 0

        # First update
        assert grr.update(0, 1.0, 100) == CANAerospaceSwitchReasons.REASON_INIT
        assert grr.get_active_channel() == 0
        assert grr.get_last_switch_timestamp() == 100

        # FOM comparison with hysteresis and min switching interval constraint
        assert grr.update(0, 1.0, 200) == CANAerospaceSwitchReasons.REASON_NONE
        # Min interval constraint
        assert grr.update(1, 2.0, 300) == CANAerospaceSwitchReasons.REASON_NONE
        assert grr.update(
            0, 0.0, 1000000) == CANAerospaceSwitchReasons.REASON_NONE
        assert grr.update(
            1, 0.1, 1000100) == CANAerospaceSwitchReasons.REASON_NONE
        assert grr.get_active_channel() == 0
        assert grr.get_last_switch_timestamp() == 100

        # Switching
        assert grr.update(
            1, 0.3, 1000200) == CANAerospaceSwitchReasons.REASON_FOM
        assert grr.update(
            2, 0.3, 1600000) == CANAerospaceSwitchReasons.REASON_TIMEOUT
        assert grr.get_active_channel() == 2
        assert grr.get_last_switch_timestamp() == 1600000

        # NAN FOM
        assert grr.update(
            2, float('nan'), 3000000) == CANAerospaceSwitchReasons.REASON_NONE
        assert grr.update(
            0, -1., 3000100) == CANAerospaceSwitchReasons.REASON_FOM
        assert grr.get_active_channel() == 0
        assert grr.get_last_switch_timestamp() == 3000100

        # Manual override
        grr.override_active_channel(2)
        assert grr.get_active_channel() == 2
        assert grr.update(
            0, -1., 4000000) == CANAerospaceSwitchReasons.REASON_TIMEOUT
        # Min interval constraint
        assert grr.update(
            1, 0.3, 4000100) == CANAerospaceSwitchReasons.REASON_NONE
        assert grr.update(
            1, 1.0, 5000000) == CANAerospaceSwitchReasons.REASON_TIMEOUT
        assert grr.get_active_channel() == 1
        assert grr.get_last_switch_timestamp() == 5000000

        # Channel state
        fom, timestamp = grr.get_channel_state(0)
        assert fom == -1.0
        assert timestamp == 4000000

        fom, timestamp = grr.get_channel_state(1)
        assert fom == 1.0
        assert timestamp == 5000000

        fom, timestamp = grr.get_channel_state(2)
        assert math.isinf(fom) and fom < 0  # Check for -inf
        assert timestamp == 3000000

    def test_forced_channel_initialization(self):
        cfg = GrrConfig()
        cfg.channel_timeout_usec = 20000
        cfg.fom_hysteresis = 0.2
        cfg.min_fom_switch_interval_usec = 500000
        cfg.num_channels = 3

        grr = Grr(config=cfg)
        grr.override_active_channel(2)
        assert grr.get_active_channel() == 2
        assert grr.update(2, 0.0, 100) == CANAerospaceSwitchReasons.REASON_NONE
        assert grr.get_active_channel() == 2

    def test_validation(self):
        cfg = GrrConfig()
        with pytest.raises(ValueError):
            Grr(config=cfg)

        cfg.channel_timeout_usec = 20000
        cfg.fom_hysteresis = 0.2
        cfg.min_fom_switch_interval_usec = 500000
        cfg.num_channels = 3

        cfg.fom_hysteresis = 0.0
        cfg.min_fom_switch_interval_usec = 0
        with pytest.raises(ValueError):
            Grr(config=cfg)

        cfg.fom_hysteresis = 0.2
        cfg.min_fom_switch_interval_usec = 500000
        grr = Grr(config=cfg)

        with pytest.raises(IndexError):
            grr.get_channel_state(3)

        grr.get_channel_state(0)
        grr.get_channel_state(2)

        with pytest.raises(ValueError):
            grr.override_active_channel(3)

        with pytest.raises(ValueError):
            grr.update(3, 0.0, 1)

        with pytest.raises(ValueError):
            grr.update(1, 0.0, 0)
