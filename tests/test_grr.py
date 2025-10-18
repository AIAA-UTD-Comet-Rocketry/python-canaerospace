
import pytest
import math

from canaerospace.generic_redundancy_resolver import Grr, GrrConfig, CANAS_GRR_REASON_INIT, CANAS_GRR_REASON_NONE, CANAS_GRR_REASON_FOM, CANAS_GRR_REASON_TIMEOUT
from canaerospace.error import CanasError, CANAS_ERR_ARGUMENT


class TestGrr:
    def test_generic(self):
        cfg = GrrConfig()
        cfg.channel_timeout_usec = 20000
        cfg.fom_hysteresis = 0.2
        cfg.min_fom_switch_interval_usec = 500000
        cfg.num_channels = 3

        grr = Grr(cfg)

        # Initial state
        assert grr.get_active_channel() == 0
        assert grr.get_last_switch_timestamp() == 0

        for i in range(3):
            fom, timestamp = grr.get_channel_state(i)
            assert fom == 0.0
            assert timestamp == 0

        # First update
        assert grr.update(0, 1.0, 100) == CANAS_GRR_REASON_INIT
        assert grr.get_active_channel() == 0
        assert grr.get_last_switch_timestamp() == 100

        # FOM comparison with hysteresis and min switching interval constraint
        assert grr.update(0, 1.0, 200) == CANAS_GRR_REASON_NONE
        # Min interval constraint
        assert grr.update(1, 2.0, 300) == CANAS_GRR_REASON_NONE
        assert grr.update(0, 0.0, 1000000) == CANAS_GRR_REASON_NONE
        assert grr.update(1, 0.1, 1000100) == CANAS_GRR_REASON_NONE
        assert grr.get_active_channel() == 0
        assert grr.get_last_switch_timestamp() == 100

        # Switching
        assert grr.update(1, 0.3, 1000200) == CANAS_GRR_REASON_FOM
        assert grr.update(2, 0.3, 1600000) == CANAS_GRR_REASON_TIMEOUT
        assert grr.get_active_channel() == 2
        assert grr.get_last_switch_timestamp() == 1600000

        # NAN FOM
        assert grr.update(2, float('nan'), 3000000) == CANAS_GRR_REASON_NONE
        assert grr.update(0, -1., 3000100) == CANAS_GRR_REASON_FOM
        assert grr.get_active_channel() == 0
        assert grr.get_last_switch_timestamp() == 3000100

        # Manual override
        grr.override_active_channel(2)
        assert grr.get_active_channel() == 2
        assert grr.update(0, -1., 4000000) == CANAS_GRR_REASON_TIMEOUT
        # Min interval constraint
        assert grr.update(1, 0.3, 4000100) == CANAS_GRR_REASON_NONE
        assert grr.update(1, 1.0, 5000000) == CANAS_GRR_REASON_TIMEOUT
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

        grr = Grr(cfg)
        grr.override_active_channel(2)
        assert grr.get_active_channel() == 2
        assert grr.update(2, 0.0, 100) == CANAS_GRR_REASON_NONE
        assert grr.get_active_channel() == 2

    def test_validation(self):
        cfg = GrrConfig()
        with pytest.raises(CanasError) as e:
            Grr(cfg)
        assert e.value.code == CANAS_ERR_ARGUMENT

        cfg.channel_timeout_usec = 20000
        cfg.fom_hysteresis = 0.2
        cfg.min_fom_switch_interval_usec = 500000
        cfg.num_channels = 3

        grr = Grr(cfg)
        # In Python, there's no manual memory management, so dispose is not needed.

        cfg.fom_hysteresis = 0.0
        cfg.min_fom_switch_interval_usec = 0
        with pytest.raises(CanasError) as e:
            Grr(cfg)
        assert e.value.code == CANAS_ERR_ARGUMENT

        cfg.fom_hysteresis = 0.2
        cfg.min_fom_switch_interval_usec = 500000
        grr = Grr(cfg)

        with pytest.raises(CanasError) as e:
            grr.get_channel_state(3)
        assert e.value.code == CANAS_ERR_ARGUMENT

        grr.get_channel_state(0)
        grr.get_channel_state(2)

        with pytest.raises(CanasError) as e:
            grr.override_active_channel(3)
        assert e.value.code == CANAS_ERR_ARGUMENT

        with pytest.raises(CanasError) as e:
            grr.update(3, 0.0, 1)
        assert e.value.code == CANAS_ERR_ARGUMENT

        with pytest.raises(CanasError) as e:
            grr.update(1, 0.0, 0)
        assert e.value.code == CANAS_ERR_ARGUMENT
