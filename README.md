# CANAerospace for Python

A Python implementation of the CANaerospace protocol, designed for hardware-agnostic CAN communication, testing, and simulation.

# Features
* mjs513/CANaerospace Compatible API (WIP)
* Hardware-agnostic CAN (Standard and FD)
* Built-in support for redundant CAN bus
* CANAS 1.7 DataTypes, packing, and unpacking
* Parameter subscription and advertisement
* Service handling with a centralized `NodeServiceHandler`
* Modular Identifier Directory support
* Support for virtual can (python-can), socket-can (python-can), and other `python-can` backends
* Transmission scheduling for time-triggered messages
* Unit system using `pint` for dimensional analysis

# Roadmap

This project is actively under development. Here is a roadmap of the key features and improvements that are planned:

### Core Logic (`instance.py`)
- [ ] **Implement the main `update` method**: This is the heart of the CANaerospace instance, responsible for processing incoming CAN frames, detecting message types, and dispatching them to the correct handlers (parameter subscriptions or service handlers).
- [ ] **Implement Repeated Message Filtering**: Add logic to filter out repeated messages based on timestamps and message codes, as specified in the CANaerospace protocol.
- [ ] **Implement Timeout Handling**: Add logic to handle timeouts for services and other time-sensitive operations.

### Advanced Service Handling
- [ ] **Stateful, Multi-Frame Services**: Refactor the `NodeServiceHandler` or create new classes to manage stateful, multi-frame services like Data Download (DDS) and Data Upload (DUS). This will involve handling session management, data chunking, and checksum verification.
- [ ] **Complete Service Implementation**: Implement the full logic for all services defined in the `ServiceCode` enum, including error handling and all specified message codes.

### Comprehensive Testing
- [ ] **Expand Test Coverage for Core Logic**: Write detailed tests for the `update` method and its associated logic.
- [ ] **Full Service Lifecycle Tests**: Create tests that cover the complete lifecycle of each service, including multi-frame transfers, error conditions, and timeouts.
- [ ] **Integration Tests**: Add integration tests that simulate a complete CAN bus with multiple nodes to verify the interaction between different components of the library.

### Documentation
- [ ] **API Reference**: Generate a complete API reference using a tool like Sphinx.
- [ ] **Usage Examples**: Provide more detailed examples of how to use the library for common tasks, such as creating an ECU, sending and receiving messages, and interacting with services.

# Unit Testing

This project uses `pytest` for unit testing. Tests are organized by functionality and follow standard `pytest` conventions.

# Structure
```text
ROOT/tests/conftest.py  # Global configuration, helper functions, fixtures, etc
ROOT/tests/test_{YOUR_AREA}.py
```

## Example

```python
import pytest

# Use fixtures to set up test data and resources
@pytest.fixture
def my_data():
    return [1, 2, 3]

# Write simple, focused test functions
def test_my_data_length(my_data):
    assert len(my_data) == 3

# Use pytest.raises to test for exceptions
def test_for_raises():
    with pytest.raises(KeyError):
        my_dict = {}
        _ = my_dict['non_existent_key']
```

## Development

### Linting
Pre-commit hooks for linting are enabled. More info at https://pre-commit.com/
