from __future__ import annotations
from dataclasses import dataclass
from typing import Optional

from .driver import CANFrame
from .enums import DataType
from .datatypes import pack, unpack


@dataclass(frozen=True)
class CANASMessageData:
    type: DataType
    length: int
    data: bytes  # The result of calling encode()

    def __str__(self):
        return f"type={self.type.name} len={self.length} data=0x{self.data.hex()}"


@dataclass(slots=True)
class CANASMessage:
    can_id: int
    data: CANASMessageData
    node_id: int
    service_code: int
    message_code: int
    timestamp: Optional[int] = 0
    channel: Optional[str] = ''
    is_rx: Optional[bool] = False

    def __str__(self):
        return (f"id=0x{self.can_id:03X} nid={self.node_id} sc={self.service_code} mc={self.message_code} "
                f"({self.data})")


# slots=True forces immutability by forcing a new instance to be returned every call
# __slots__ becomes reserved and cannot be in the class or a TypeError is raised
@dataclass(slots=True)
class CANAeroFrame:
    can_id: int  # 11 or 29 (FD) bit identifier
    node_id: int
    data_type: DataType
    service_code: int
    message_code: int
    data: bytes  # Exactly 4 bytes!

    def __str__(self):
        return (f"id=0x{self.can_id:08X} nid={self.node_id} dt={self.data_type.name} sc={self.service_code} "
                f"mc={self.message_code} data=0x{self.data.hex()}")

    @property
    def can_message(self):
        return CANASMessage(
            can_id=self.can_id,
            data=self.can_data,
            node_id=self.node_id,
            service_code=self.service_code,
            message_code=self.message_code
        )

    @property
    def can_data(self):
        return CANASMessageData(
            type=self.data_type,
            length=len(self.data),
            data=self.encode()
        )

    @property
    def can_frame(self) -> CANFrame:
        return CANFrame(
            id=self.can_id,
            dlc=len(self.data),
            _data=self.encode()
        )

    @staticmethod
    def valid_can_data(can_data: bytes):
        return len(can_data) == 8

    def valid_node_id(self):
        return 0 <= self.node_id <= 255

    def valid_service_code(self):
        return 0 <= self.service_code <= 255

    def valid_message_code(self):
        return 0 <= self.message_code <= 255

    def valid_data_packet_length(self):
        if self.data_type == DataType.NODATA:
            return True  # NODATA does not have data hence can't validate to 4 bytes
        return len(self.data) == 4

    def validate_node_id_or_raise(self):
        if not self.valid_node_id():
            raise ValueError("node_id out of range! (0..255)")

    def validate_service_code_or_raise(self):
        if not self.valid_service_code():
            raise ValueError("service_code out of range! (0..255)")

    def validate_message_code_or_raise(self):
        if not self.valid_message_code():
            raise ValueError("message_code out of range! (0..255)")

    def validate_data_packet_length_or_raise(self):
        if not self.valid_data_packet_length():
            raise ValueError("data must be exactly 4 bytes")

    def __post_init__(self):
        self.validate_node_id_or_raise()
        self.validate_service_code_or_raise()
        self.validate_message_code_or_raise()
        self.validate_data_packet_length_or_raise()

    @classmethod
    def build(cls, *, can_id: int, node_id: int, data_type: DataType, service_code: int, message_code: int,
              values: tuple[int | float, ...] = ()) -> CANAeroFrame:
        payload = pack(data_type, *values)
        return cls(can_id, node_id, data_type, service_code, message_code, payload)

    def encode(self) -> bytes:
        """
        Message bytes breakdown
        [0..3] header: Node-ID, DataType, ServiceCode, MessageCode
        [4..7] data packet

        The data type, service_code or message_code will be forced into chars
        """
        return bytes([
            self.node_id,
            int(self.data_type) & 0xFF,
            self.service_code & 0xFF,
            self.message_code & 0xFF,
        ]) + self.data

    @staticmethod
    def validate_can_data_or_raise(can_data: bytes):
        if not CANAeroFrame.valid_can_data(can_data):
            raise ValueError("CAN data should be exactly 8 bytes")

    @classmethod
    def decode(cls, can_id: int, raw8: bytes) -> CANAeroFrame:
        CANAeroFrame.validate_can_data_or_raise(raw8)
        node_id, raw_type, service_code, message_code = raw8[0:4]
        data_type = DataType(raw_type)
        data = raw8[4:8]  # Force the data packet to be bytes 4..7

        return cls(can_id, node_id, data_type, service_code, message_code, data)

    def values(self) -> tuple[int | float, ...]:
        return unpack(self.data_type, self.data)

    def value(self):
        return self.values()[0]
