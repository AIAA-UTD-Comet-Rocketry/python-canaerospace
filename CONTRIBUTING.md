# Contributing to CANAerospace for Python

First off, thank you for considering contributing to this project! Your help is greatly appreciated. This document provides guidelines for contributing to the project to ensure a smooth and collaborative process.

## How to Contribute

### Reporting Bugs
If you find a bug, please open an issue on the GitHub repository. Be sure to include a clear title, a detailed description of the issue, and steps to reproduce it. If possible, include a code snippet that demonstrates the bug.

### Suggesting Enhancements
If you have an idea for a new feature or an enhancement to an existing one, please open an issue to discuss it. This allows us to align on the feature before you put a lot of work into it.

### Submitting Pull Requests
1.  Fork the repository and create a new branch from `main`.
2.  Make your changes in the new branch.
3.  Write tests for your changes and ensure that all existing tests pass.
4.  Update the documentation if your changes affect the public API.
5.  Submit a pull request with a clear description of your changes.

## Development Setup

To get started with development, you'll need to have Python 3.10+ and `pip` installed. It is recommended to use a virtual environment to manage your dependencies.

```bash
# Clone the repository
git clone https://github.com/SirFixAL0t/python-canaerospace.git
cd python-canaerospace

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows, use `.venv\Scripts\activate`

# Install the required dependencies
pip install -r requirements.txt
```

## Adding New Features

### 1. New ECUs

An `ECU` (Electronic Control Unit) is a class that represents a node on the CAN bus. To add a new ECU:

1.  Create a new Python file in a relevant directory (e.g., `src/canaerospace/ecu/my_new_ecu.py`).
2.  Define a class that inherits from `ECU` or composes it.
3.  Implement the logic for your specific ECU, such as registering parameters and handling received messages.

### 2. New CANAerospace Messages (Identifier Distributions)

To add a new set of CANAerospace messages, such as for a custom system like rocketry:

1.  Create a new Python file in `src/canaerospace/identifier_distribution/` (e.g., `rocketry.py`).
2.  Define a function that returns a list of dictionaries, where each dictionary represents a parameter with its `name`, `can_id`, `data_type`, and other relevant information.
3.  Add your new function to the `default_directory` builder in `src/canaerospace/directory.py`.

**Example:** `src/canaerospace/identifier_distribution/rocketry.py`
```python
def get_rocketry_parameters():
    return [
        {
            'name': 'tank_pressure',
            'can_id': 0x500,
            'data_type': DataType.FLOAT,
            'unit': 'psi'
        },
        # ... more parameters
    ]
```

### 3. New Transport Layers

The library is designed to be transport-agnostic. To add a new transport layer:

1.  Create a new class that implements the `BusAdapter` protocol defined in `src/canaerospace/driver.py`.
2.  This class must have `send(iface, frame)` and `set_filters(iface, filters)` methods.
3.  Instantiate your `CANAerospaceInstance` with your new transport adapter.

See the `README.md` for a detailed example of how to create a Redis-based transport layer.

### 4. New Services

Services are handled by the `NodeServiceHandler` in `src/canaerospace/services.py`.

1.  Add a new `ServiceCode` to the `ServiceCode` enum in `src/canaerospace/enums.py`.
2.  Implement a new `_handle_...` method in the `NodeServiceHandler` class for your new service.
3.  Add your new handler to the `_handlers` dictionary in the `NodeServiceHandler`'s `__init__` method.
4.  Add a new test for your service in `tests/test_services.py`.

### 5. New Units

Units are managed by the `CANAerospaceUnitSystem` in `src/canaerospace/units.py`.

To add a new unit:

1.  **Add the unit to the `_build_unit_map` method** in the `CANAerospaceUnitSystem` class. The key should be the string identifier for the unit, and the value should be a `pint` `Quantity` object.

    ```python
    self._unit_map = {
        # ... existing units
        "my_new_unit": self._ureg.my_new_unit,
    }
    ```

2.  **If the unit is not built into `pint`**, you must also add a custom definition for it in the `_add_custom_definitions` method. Use a `try...except` block to avoid errors if the unit is already defined in a different version of `pint`.

    ```python
    def _add_custom_definitions(self):
        try:
            _ = self._ureg.my_new_unit
        except pint.errors.UndefinedUnitError:
            self._ureg.define('my_new_unit = 123 * meter / second')
    ```

3.  **Add a test** for your new unit in `tests/test_units.py` to ensure it is correctly defined and handled.

## Testing

This project uses `pytest` for testing. To run the tests, simply run the following command from the root of the project:

```bash
pytest
```

This will automatically discover and run all the tests in the `tests/` directory.

# How to Manually Trigger the Linter

Your project is configured to use `ruff` for linting and `mypy` for type checking. You can run these tools manually from the command line to check your code before committing.

## Running `ruff`

To run the linter, execute the following command in the root of your project:

```bash
ruff check .
```

To automatically fix linting errors, you can run:

```bash
ruff check . --fix
```

### Running `mypy`

To run the type checker, execute this command:

```bash
mypy src
```

By running these commands before you commit, you can catch and fix issues early, ensuring your commits pass the CI checks on the first try.