from typing import Dict
import pint

ureg = pint.UnitRegistry()
Q_ = ureg.Quantity

if 'mach' not in ureg:
    ureg.define('mach = 1 / (343 * (meter / second))')


def get_unit_map() -> Dict[str, ureg.Quantity]:
    return {
        "norm": ureg.dimensionless,
        "gravity": ureg.meter_per_second_squared,
        "grams": ureg.gram,
        "degree": ureg.degree,
        "degree_per_second": (ureg.degree / ureg.second),
        "meter_second_square": ureg.meter_per_second_squared,
        "meter_per_second": (ureg.meter / ureg.second),
        "meter": ureg.meter,
        "hertz": ureg.hertz,
        "newton": ureg.newton,
        "newton_per_second": (ureg.newton / ureg.second),
        "new_second_square": (ureg.newton / (ureg.second ** 2)),
        "kelvin": ureg.kelvin,
        "mach": ureg.mach,
        "hpa": ureg.hectopascals,
        "temp": ureg.kelvin,
        "liter": ureg.liter,
        "liter_per_hour": (ureg.liter / ureg.hour),
        "kilogram": ureg.kilogram,
        "volt": ureg.volt,
        "ampere": ureg.ampere
    }


unit_map = get_unit_map()
