"""
FloatTwin 4.0 - Experimental Scenario Definitions and Injectors.
Supports the 10 reproducible benchmark scenarios required for digital twin
performance validation and IEEE experimental evaluations.
"""
from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ScenarioType(str, Enum):
    EXP01_NORMAL_SUNNY = "exp01_normal_sunny"
    EXP02_CLOUDY_VARIABLE = "exp02_cloudy_variable"
    EXP03_HIGH_AMBIENT_TEMP = "exp03_high_ambient_temp"
    EXP04_ELEVATED_WATER_TEMP = "exp04_elevated_water_temp"
    EXP05_FLOATING_VS_GROUND = "exp05_floating_vs_ground"
    EXP06_PANEL_DEGRADATION = "exp06_panel_degradation"
    EXP07_INVERTER_EFFICIENCY_LOSS = "exp07_inverter_efficiency_loss"
    EXP08_COMMUNICATION_INTERRUPTION = "exp08_communication_interruption"
    EXP09_COMMUNICATION_RECOVERY = "exp09_communication_recovery"
    EXP10_COMBINED_ABNORMALITIES = "exp10_combined_abnormalities"


@dataclass
class ScenarioModifiers:
    cloud_factor: float = 0.0               # 0.0 to 1.0 (cloud shading)
    ambient_temp_offset_c: float = 0.0     # Ambient temperature offset (°C)
    water_temp_offset_c: float = 0.0       # Water temperature offset (°C)
    panel_degradation: float = 1.0          # Multiplier on PV DC capacity (e.g. 0.8 = 20% loss)
    inverter_degradation: float = 1.0       # Multiplier on inverter efficiency (e.g. 0.85 = 15% loss)
    cooling_mode: str = "floating"          # 'floating' or 'ground_reference'
    delta_t_water: float = 5.0              # Water thermal reduction offset
    drop_mqtt: bool = False                 # Whether to simulate MQTT network drop


class ScenarioManager:
    """Manages dynamic parameter injection based on simulation timeline and scenario type."""

    def __init__(self, scenario_type: ScenarioType = ScenarioType.EXP01_NORMAL_SUNNY):
        self.scenario_type = scenario_type

    def get_modifiers(self, elapsed_seconds: float, total_seconds: float) -> ScenarioModifiers:
        """
        Returns active modifiers at a given simulation timestamp.
        Allows temporal scheduling of faults (e.g., fault injected mid-day).
        """
        st = self.scenario_type

        if st == ScenarioType.EXP01_NORMAL_SUNNY:
            return ScenarioModifiers()

        elif st == ScenarioType.EXP02_CLOUDY_VARIABLE:
            # Dynamic cloud cover oscillating between 0.3 and 0.8 during daylight
            progress = (elapsed_seconds % 3600.0) / 3600.0
            import math
            cloud = 0.45 + 0.35 * math.sin(progress * 6.0 * math.pi)
            return ScenarioModifiers(cloud_factor=max(0.1, min(0.9, cloud)))

        elif st == ScenarioType.EXP03_HIGH_AMBIENT_TEMP:
            # Heatwave condition: +12°C ambient temperature
            return ScenarioModifiers(ambient_temp_offset_c=12.0)

        elif st == ScenarioType.EXP04_ELEVATED_WATER_TEMP:
            # Summer reservoir heating: +8°C water temperature, diminishing thermal heat-sink
            return ScenarioModifiers(water_temp_offset_c=8.0, delta_t_water=2.0)

        elif st == ScenarioType.EXP05_FLOATING_VS_GROUND:
            # Reference ground-mounted PV: no water cooling (delta_t_water = 0)
            return ScenarioModifiers(cooling_mode="ground_reference", delta_t_water=0.0)

        elif st == ScenarioType.EXP06_PANEL_DEGRADATION:
            # Soiling or string degradation: 25% power deficit
            return ScenarioModifiers(panel_degradation=0.75)

        elif st == ScenarioType.EXP07_INVERTER_EFFICIENCY_LOSS:
            # Inverter sub-component / bridge degradation: 15% efficiency drop
            return ScenarioModifiers(inverter_degradation=0.85)

        elif st == ScenarioType.EXP08_COMMUNICATION_INTERRUPTION:
            # Network drop active after 1/3 of the run duration
            drop = elapsed_seconds > (total_seconds * 0.33)
            return ScenarioModifiers(drop_mqtt=drop)

        elif st == ScenarioType.EXP09_COMMUNICATION_RECOVERY:
            # Network drops between 30% and 60% of timeline, then recovers
            drop = (total_seconds * 0.30) <= elapsed_seconds <= (total_seconds * 0.60)
            return ScenarioModifiers(drop_mqtt=drop)

        elif st == ScenarioType.EXP10_COMBINED_ABNORMALITIES:
            # Elevated temperature + soiling degradation + cloudy spells
            return ScenarioModifiers(
                cloud_factor=0.3,
                ambient_temp_offset_c=8.0,
                panel_degradation=0.80,
                inverter_degradation=0.92,
            )

        return ScenarioModifiers()
