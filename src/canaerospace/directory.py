from __future__ import annotations
from dataclasses import dataclass
from typing import Dict
from .enums import DataType

@dataclass(frozen=True) # Frozen makes the object instance immutable
class ParameterDef:
    name: str
    can_id: int
    data_type: DataType
    unit: str

class IdentifierDirectory:
    """ Holds the identifier distribution. Either default or user-defined"""
    def __init__(self) -> None:
        self._by_name: Dict[str, ParameterDef] = {}
        self._by_id: Dict[int, ParameterDef] = {}

    def is_parameter_def_unique(self, param: ParameterDef) -> bool:
        return param.name in self._by_name or param.can_id in self._by_id

    def validate_parameter_def_or_raise(self, param: ParameterDef) -> None:
        if not self.is_parameter_def_unique(param):
            raise ValueError(f"Duplicate name {param.name} or CAN-ID {param.can_id} in directory")

    def add(self, param: ParameterDef) -> None:
        self.validate_parameter_def_or_raise(param)
        self._by_name[param.name] = param
        self._by_id[param.can_id] = param

    def by_name(self, name: str) -> ParameterDef:
        return self._by_name[name]

    def by_id(self, can_id: int) -> ParameterDef:
        return self._by_id[can_id]


def default_directory() -> IdentifierDirectory():
    directory = IdentifierDirectory()
    # Quickly define the supported parameters.
    # @TODO Move to JSON file
    # @TODO Add all CANAS 1.7 supported parameters
    # @TODO Add missing CAN messages for rocket purposes
    parameters = [
        {"name": "pitch", "can_id": 350, "data_type": DataType.FLOAT, "unit": "deg"},
        {"name": "yaw", "can_id": 351, "data_type": DataType.FLOAT, "unit": "deg"},
        {"name": "roll", "can_id": 352, "data_type": DataType.FLOAT, "unit": "deg"},
        {"name": "speed", "can_id": 353, "data_type": DataType.FLOAT, "unit": "m/s"},
        {"name": "accel", "can_id": 354, "data_type": DataType.FLOAT, "unit": "m/s^2"},
        {"name": "aoa", "can_id": 355, "data_type": DataType.FLOAT, "unit": "deg"},
    ]

    # Add all supported parameters
    for param in parameters:
        directory.add(ParameterDef(**param))

    return directory