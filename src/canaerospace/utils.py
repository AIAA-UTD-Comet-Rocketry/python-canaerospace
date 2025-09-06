from dataclasses import dataclass


@dataclass()
class IdentifierDistributionConfiguration:

    FLIGHT_STATE: bool = True  # 5.1
    FLIGHT_CONTROLS: bool = True  # 5.2
    AIRCRAFT_ENGINE: bool = True  # 5.3
    POWER_TRANSMISSION: bool = True  # 5.4
    HYDRAULIC_SYSTEMS: bool = True  # 5.5
    ELECTRIC_SYSTEM: bool = True  # 5.6
    NAVIGATION_SYSTEM: bool = True  # 5.7
    LANDING_GEAR: bool = True  # 5.8
    MISCELLANEOUS: bool = True  # 5.9
    #  RESERVED: bool = False  # 5.10 NOT YET SUPPORTED


identifier_distribution_configuration = IdentifierDistributionConfiguration()
