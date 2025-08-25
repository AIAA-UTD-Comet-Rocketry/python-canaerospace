from src.canaerospace.enums import TransmissionInterval, DataType
from src.canaerospace.units import unit_map as units
from src.canaerospace.directory import default_directory, IdentifierDirectory

us12_5ms = TransmissionInterval.US_12_5MS
param: IdentifierDirectory = default_directory()


_slots = [
    {"prefix": "A", "index": 0, "parameter": param.by_name("body_long_accel"), "interval": us12_5ms},
    {"prefix": "A", "index": 1, "parameter": param.by_name("body_lat_accel"), "interval": us12_5ms},
    {"prefix": "A", "index": 2, "parameter": param.by_name("body_norm_accel"), "interval": us12_5ms},
    {"prefix": "A", "index": 3, "parameter": param.by_name("body_pitch_rate"), "interval": us12_5ms},
    {"prefix": "A", "index": 4, "parameter": param.by_name("body_roll_rate"), "interval": us12_5ms},
    {"prefix": "A", "index": 5, "parameter": param.by_name("body_yaw_rate"), "interval": us12_5ms},
    {"prefix": "A", "index": 6, "parameter": param.by_name("rudder_position"), "interval": us12_5ms},
    {"prefix": "A", "index": 7, "parameter": param.by_name("stabilizer_position"), "interval": us12_5ms},
    {"prefix": "A", "index": 8, "parameter": param.by_name("elevator_position"), "interval": us12_5ms},
    {"prefix": "A", "index": 9, "parameter": param.by_name("left_aileron_position"), "interval": us12_5ms},
    {"prefix": "A", "index": 10, "parameter": param.by_name("right_aileron_position"), "interval": us12_5ms},
    {"prefix": "A", "index": 11, "parameter": param.by_name("body_pitch_angle"), "interval": us12_5ms},
    {"prefix": "A", "index": 12, "parameter": param.by_name("body_sideslip"), "interval": us12_5ms},
    {"prefix": "A", "index": 13, "parameter": param.by_name("altitude_rate"), "interval": us12_5ms},
    {"prefix": "A", "index": 14, "parameter": param.by_name("indicated_airspeed"), "interval": us12_5ms},
    
]
