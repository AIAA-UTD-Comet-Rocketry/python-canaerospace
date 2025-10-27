# python-canerospace Architecture

This document provides an overview of the `python-canerospace` library's architecture, its core components, their relationships, and a comparison with the `mjs513/CANaerospace` C++ implementation.

## Core Components

The library is designed around a few key components that work together to provide a complete CANaerospace implementation.

### `ECU` (Electronic Control Unit)

-   **File:** `src/canaerospace/ecu.py`
-   **Description:** The `ECU` class is the central component of the library, representing a single node (or Electronic Control Unit) on the CAN bus. It is responsible for:
    -   Managing parameters that the ECU can send or receive.
    -   Registering and unregistering parameters.
    -   Sending and receiving CANaerospace messages.
    -   Interacting with the `IdentifierDirectory` to look up parameter definitions.

### `CANASMessage`

-   **File:** `src/canaerospace/frame.py`
-   **Description:** `CANASMessage` is a dataclass that represents a single CANaerospace message. It encapsulates all the fields of a CANaerospace frame, including:
    -   `can_id`: The CAN identifier.
    -   `node_id`: The ID of the sending node.
    -   `data_type`: The type of data in the message.
    -   `service_code`: The service code for service messages.
    -   `message_code`: The message code, used for sequencing.
    -   `data`: The 4-byte data payload.
-   The `frame.py` module also provides functions for building, encoding, and decoding these messages.

### `NodeServiceHandler`

-   **File:** `src/canaerospace/services.py`
-   **Description:** This class is responsible for handling incoming CANaerospace service requests, such as:
    -   Identification Service (IDS)
    -   Node Service Status (NSS)
    -   and other standard CANaerospace services.
-   It receives a service request message and generates the appropriate response.

### `PythonCANAdapter`

-   **File:** `src/canaerospace/driver.py`
-   **Description:** The `PythonCANAdapter` acts as a bridge between the `python-canerospace` library and the underlying `python-can` library. It is responsible for:
    -   Sending and receiving raw CAN frames.
    -   Configuring CAN filters.
    -   Adapting the `CANASMessage` format to the `can.Message` format used by `python-can`.

### `IdentifierDirectory`

-   **File:** `src/canaerospace/directory.py`
-   **Description:** This class manages the mapping between human-readable parameter names and their corresponding CANaerospace identifiers (CAN IDs, data types, etc.). It allows the `ECU` to look up the definition of a parameter by its name.

## Component Relationships

1.  An **`ECU`** is initialized with a `node_id` and an `IdentifierDirectory`.
2.  The `ECU` uses a `transmitter` function to send messages. This function is typically provided by an instance of the **`PythonCANAdapter`**.
3.  When the `ECU` needs to send a parameter value, it looks up the parameter definition in the **`IdentifierDirectory`** and uses the `build` function from `frame.py` to create a **`CANASMessage`**.
4.  This `CANASMessage` is then passed to the `transmitter` (the **`PythonCANAdapter`**), which encodes it into a raw CAN frame and sends it on the bus.
5.  Incoming raw CAN frames are received by the **`PythonCANAdapter`**, which decodes them into **`CANASMessage`** objects.
6.  The `CANASMessage` is then passed to the `ECU`'s `handle_receive` method.
7.  If the message is a service request, the `ECU` can delegate it to the **`NodeServiceHandler`** to generate a response.

## Comparison with `mjs513/CANaerospace` (C++)

This Python implementation shares many concepts with the `mjs513/CANaerospace` C++ library but with some key differences in design and philosophy.

| `python-canerospace` Component | `mjs513/CANaerospace` Counterpart | Key Differences |
| :--- | :--- | :--- |
| `ECU` | `ECU` class | The core concept is similar. The Python version uses dependency injection for the transmitter, making it more flexible. |
| `CANASMessage` | `CANaerospace_msg` struct | Python's `CANASMessage` is a dataclass, providing a more modern and readable interface. |
| `NodeServiceHandler` | Service handling methods within the `ECU` class | Service handling is encapsulated in a dedicated class in the Python version, promoting separation of concerns. |
| `PythonCANAdapter` | Hardware Abstraction Layer (e.g., `SocketCAN`, `PCAN`) | The Python version uses a protocol-based approach (`BusAdapter`) for its driver, allowing for easier extension with new CAN interfaces. |
| `IdentifierDirectory` | Parameter database/lookup | The concept is the same, but the Python implementation is more explicit and decoupled from the `ECU`. |
