import sys
from collections.abc import Callable
from pathlib import Path
from unittest.mock import Mock, create_autospec

import pytest

from src.canaerospace.driver import BusAdapter, CANFrame
from src.canaerospace.instance import CANAerospaceInstance
from src.canaerospace.protocols import (
    HookCallback,
    ParamCallback,
    ServicePollCallback,
    ServiceRequestCallback,
    ServiceResponseCallback,
)
from src.canaerospace.types import CANAeroConfig

IFACE_COUNT = 3
MY_NODE_ID = 42


class MockIface:
    def __init__(self):
        self.send_returns = [1] * IFACE_COUNT
        self.filter_return = 0
        self.send_dump = [None] * IFACE_COUNT
        self.send_counter = [0] * IFACE_COUNT
        self.filters = [[] for _ in range(IFACE_COUNT)]
        self.timestamp = 1

        self.drv_send = Mock(
            spec=Callable[[int, CANFrame], int], side_effect=self._drv_send)
        self.drv_filter = Mock(
            spec=Callable[[int, list], int], side_effect=self._drv_filter)
        self.get_timestamp = Mock(
            spec=Callable[[], int], side_effect=self._get_timestamp)

        self.hook_callback = Mock(spec=HookCallback)
        self.param_callback = Mock(spec=ParamCallback)
        self.srv_poll_callback = Mock(spec=ServicePollCallback)
        self.srv_request_callback = Mock(spec=ServiceRequestCallback)
        self.srv_response_callback = Mock(spec=ServiceResponseCallback)

    def _drv_send(self, iface_idx, frame):
        assert 0 <= iface_idx < IFACE_COUNT
        self.send_dump[iface_idx] = frame
        self.send_counter[iface_idx] += 1
        return self.send_returns[iface_idx]

    def _drv_filter(self, iface_idx, filters):
        assert 0 <= iface_idx < IFACE_COUNT
        self.filters[iface_idx] = filters
        return self.filter_return

    def _get_timestamp(self):
        return self.timestamp


@pytest.fixture
def mock_iface():
    return MockIface()


@pytest.fixture
def mock_bus_adapter(mock_iface):
    bus_adapter = create_autospec(BusAdapter)
    bus_adapter.send.side_effect = mock_iface.drv_send
    bus_adapter.set_filters.side_effect = mock_iface.drv_filter
    return bus_adapter


@pytest.fixture
def generic_instance(mock_iface, mock_bus_adapter):
    """A generic CANAS instance for testing."""
    config = CANAeroConfig(
        bus=mock_bus_adapter,
        node_id=MY_NODE_ID,
        filters=[],
        send_fn=mock_iface.drv_send,
        filter_fn=mock_iface.drv_filter,
        timestamp=mock_iface.get_timestamp,
        hook=mock_iface.hook_callback,
    )
    config.iface_count = IFACE_COUNT

    inst = CANAerospaceInstance(config=config)
    return inst


@pytest.fixture(autouse=True)
def clean_sys_path_for_tests():
    """
    This fixture runs for every test and modifies sys.path to ensure
    that `import src.canaerospace` will fail. This helps enforce
    correct packaging and import patterns in tests.
    The original sys.path is restored after each test.
    """
    original_sys_path = sys.path[:]
    project_root = str(Path(__file__).parent.parent)
    src_root = str(Path(__file__).parent.parent / "src")

    # To simulate an installed environment, we need to remove the project's source
    # directories from the Python path.
    sys.path = [p for p in sys.path if p not in [project_root, src_root]]

    yield

    # Restore sys.path to avoid side effects on other tests
    sys.path = original_sys_path
