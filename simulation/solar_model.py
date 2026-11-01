"""
FloatTwin 4.0 - Photovoltaic Mathematical Model.
Implements PV DC generation, cell temperature estimation via NOCT,
water-cooling thermal mechanics for floating PV, and electrical parameter calculations.
"""
from dataclasses import dataclass
from typing import Optional
from config.loader import PVConfig, ThermalConfig


@dataclass
class PVOutputState:
    solar_irradiance_w_m2: float
    ambient_temperature_c: float
    cell_temperature_c: float
    reference_cell_temp_c: float
    cooling_offset_c: float
    dc_power_kw: float
    dc_voltage_v: float
    dc_current_a: float
    expected_power_kw: float
    degradation_factor: float
    is_operational: bool


class SolarPVModel:
    """
    Transparent physical model for 100 kWp Floating Photovoltaic Array.
    Follows IEC standard formulations for PV cell temperature and power derating.
    """

    def __init__(self, pv_config: PVConfig, thermal_config: ThermalConfig):
        self.pv_config = pv_config
        self.thermal_config = thermal_config

        # Installed DC capacity in Watts (100 kWp = 100,000 W)
        self.p_stc_w = self.pv_config.installed_dc_capacity_kw * 1000.0

        # String electrical ratings
        self.v_mp_array_stc = self.pv_config.v_mp_stc_v * self.pv_config.modules_per_string
        self.i_mp_array_stc = self.pv_config.i_mp_stc_a * self.pv_config.strings_in_parallel

    def calculate_cell_temperature(
        self,
        g_irradiance: float,
        t_ambient: float,
        wind_speed_m_s: float = 1.0,
        override_cooling_mode: Optional[str] = None,
        override_delta_t: Optional[float] = None,
    ) -> tuple[float, float, float]:
        """
        Calculates reference and floating cell temperature.
        Returns: (t_cell_final, t_cell_ref, cooling_offset)
        """
        if g_irradiance <= 0.0:
            return t_ambient, t_ambient, 0.0

        # Section 6.2: Standard NOCT Approximation
        # T_cell_ref = T_ambient + [(NOCT - 20) / 800] * G
        noct_term = (self.pv_config.noct_c - 20.0) / 800.0
        t_cell_ref = t_ambient + (noct_term * g_irradiance)

        # Section 6.3: Floating Solar Thermal Model
        cooling_mode = override_cooling_mode or self.thermal_config.cooling_mode
        delta_water = override_delta_t if override_delta_t is not None else self.thermal_config.delta_t_water

        if cooling_mode == "floating":
            # Convective evaporative heat-sink benefit
            wind_bonus = self.thermal_config.wind_cooling_coefficient * max(0.0, wind_speed_m_s - 1.0)
            total_cooling = delta_water + wind_bonus
            t_cell = max(t_ambient, t_cell_ref - total_cooling)
            cooling_offset = t_cell_ref - t_cell
        else:
            # Ground-mounted reference scenario: no water cooling
            t_cell = t_cell_ref
            cooling_offset = 0.0

        return t_cell, t_cell_ref, cooling_offset

    def calculate_dc_output(
        self,
        g_irradiance: float,
        t_ambient: float,
        wind_speed_m_s: float = 1.0,
        degradation_factor: float = 1.0,
        override_cooling_mode: Optional[str] = None,
        override_delta_t: Optional[float] = None,
    ) -> PVOutputState:
        """
        Calculates instantaneous DC power, voltage, and current.
        
        :param g_irradiance: Solar irradiance (W/m²).
        :param t_ambient: Ambient temperature (°C).
        :param wind_speed_m_s: Local wind speed (m/s).
        :param degradation_factor: Panel health multiplier (1.0 = nominal, < 1.0 = degraded).
        :param override_cooling_mode: 'floating' or 'ground_reference'.
        :param override_delta_t: Explicit delta_T_water override.
        """
        # Section 6.7: Bound checks
        g_clamped = max(0.0, g_irradiance)

        if g_clamped <= 0.0:
            t_cell, t_cell_ref, cooling_offset = self.calculate_cell_temperature(
                0.0, t_ambient, wind_speed_m_s, override_cooling_mode, override_delta_t
            )
            return PVOutputState(
                solar_irradiance_w_m2=0.0,
                ambient_temperature_c=round(t_ambient, 2),
                cell_temperature_c=round(t_cell, 2),
                reference_cell_temp_c=round(t_cell_ref, 2),
                cooling_offset_c=0.0,
                dc_power_kw=0.0,
                dc_voltage_v=0.0,
                dc_current_a=0.0,
                expected_power_kw=0.0,
                degradation_factor=degradation_factor,
                is_operational=False,
            )

        t_cell, t_cell_ref, cooling_offset = self.calculate_cell_temperature(
            g_clamped, t_ambient, wind_speed_m_s, override_cooling_mode, override_delta_t
        )

        # Section 6.1: Solar DC power
        # P_DC = P_STC * (G / 1000) * [1 + gamma * (T_cell - 25)]
        gamma = self.pv_config.temp_coefficient_gamma
        thermal_derating = 1.0 + gamma * (t_cell - self.pv_config.stc_cell_temp_c)
        thermal_derating = max(0.0, thermal_derating)

        # Theoretical expected un-degraded power
        p_dc_w_expected = self.p_stc_w * (g_clamped / self.pv_config.stc_irradiance_w_m2) * thermal_derating

        # Actual generated power subject to degradation factor
        p_dc_w_actual = p_dc_w_expected * max(0.0, degradation_factor)

        # DC Voltage & Current estimation
        # Voltage temperature coefficient is typically ~ -0.3% / °C
        v_thermal = 1.0 - 0.003 * (t_cell - self.pv_config.stc_cell_temp_c)
        v_dc = self.v_mp_array_stc * max(0.2, v_thermal)
        
        # Current is proportional to irradiance and degradation
        i_dc = (p_dc_w_actual / v_dc) if v_dc > 0.0 else 0.0

        return PVOutputState(
            solar_irradiance_w_m2=round(g_clamped, 2),
            ambient_temperature_c=round(t_ambient, 2),
            cell_temperature_c=round(t_cell, 2),
            reference_cell_temp_c=round(t_cell_ref, 2),
            cooling_offset_c=round(cooling_offset, 2),
            dc_power_kw=round(p_dc_w_actual / 1000.0, 3),
            dc_voltage_v=round(v_dc, 2),
            dc_current_a=round(i_dc, 2),
            expected_power_kw=round(p_dc_w_expected / 1000.0, 3),
            degradation_factor=degradation_factor,
            is_operational=p_dc_w_actual > 10.0,
        )
