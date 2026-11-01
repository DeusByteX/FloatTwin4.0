"""
FloatTwin 4.0 - Inverter Simulation Module.
Calculates AC electrical conversion, dynamic efficiency curves,
thermal derating, and power clipping at inverter capacity limits.
"""
from dataclasses import dataclass
from config.loader import InverterConfig


@dataclass
class InverterOutputState:
    inverter_id: str
    dc_input_power_kw: float
    ac_output_power_kw: float
    efficiency: float
    is_clipping: bool
    is_operating: bool
    clipped_power_kw: float


class InverterModel:
    """
    Simulates central/string solar inverter operations with MPPT clipping
    and load-dependent efficiency characteristics.
    """

    def __init__(self, config: InverterConfig):
        self.config = config

    def calculate_efficiency(self, dc_power_kw: float, efficiency_degradation: float = 1.0) -> float:
        """
        Calculates dynamic inverter conversion efficiency.
        Includes typical European/CEC efficiency curve characteristics:
        slight reduction at low loading ratios (< 10% of rated capacity).
        """
        if dc_power_kw <= 0.0:
            return 0.0

        load_ratio = min(dc_power_kw / self.config.rated_capacity_kw, 1.2)
        base_eff = self.config.nominal_efficiency

        # Typical low-load curve penalty
        if load_ratio < 0.10:
            # Low load penalty down to ~88-90%
            eff = base_eff * (0.88 + 1.2 * load_ratio)
        else:
            eff = base_eff

        # Apply any equipment health/degradation multiplier (e.g. 0.9 = 10% efficiency drop)
        final_eff = max(0.1, min(0.99, eff * efficiency_degradation))
        return round(final_eff, 4)

    def convert_dc_to_ac(
        self,
        dc_power_kw: float,
        efficiency_degradation: float = 1.0,
        is_tripped: bool = False,
    ) -> InverterOutputState:
        """
        Converts DC input power to AC grid power respecting minimum threshold,
        inverter trip states, and maximum capacity clipping.
        """
        if is_tripped:
            return InverterOutputState(
                inverter_id=self.config.inverter_id,
                dc_input_power_kw=round(dc_power_kw, 3),
                ac_output_power_kw=0.0,
                efficiency=0.0,
                is_clipping=False,
                is_operating=False,
                clipped_power_kw=0.0,
            )

        if dc_power_kw < self.config.min_operational_dc_kw:
            return InverterOutputState(
                inverter_id=self.config.inverter_id,
                dc_input_power_kw=round(dc_power_kw, 3),
                ac_output_power_kw=0.0,
                efficiency=0.0,
                is_clipping=False,
                is_operating=False,
                clipped_power_kw=0.0,
            )

        eff = self.calculate_efficiency(dc_power_kw, efficiency_degradation)
        raw_ac = dc_power_kw * eff

        # Section 6.4: Capacity limit & clipping check
        is_clipping = False
        clipped_amount = 0.0
        final_ac = raw_ac

        if self.config.clipping_enabled and raw_ac > self.config.rated_capacity_kw:
            is_clipping = True
            clipped_amount = raw_ac - self.config.rated_capacity_kw
            final_ac = self.config.rated_capacity_kw

        return InverterOutputState(
            inverter_id=self.config.inverter_id,
            dc_input_power_kw=round(dc_power_kw, 3),
            ac_output_power_kw=round(final_ac, 3),
            efficiency=eff,
            is_clipping=is_clipping,
            is_operating=True,
            clipped_power_kw=round(clipped_amount, 3),
        )
