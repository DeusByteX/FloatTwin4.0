"""
FloatTwin 4.0 - Photovoltaic Mathematical Model.
Implements PV DC generation, cell temperature estimation via NOCT,
water-cooling thermal mechanics for floating PV, electrical parameter calculations,
system losses, and fault derating for 200 solar modules across 4 floating platforms.
"""
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from config.loader import PVConfig, ThermalConfig


@dataclass
class PlatformSectionState:
    platform_id: str
    total_modules: int
    working_modules: int
    failed_modules: int
    shaded_modules: int
    dc_power_kw: float
    status: str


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
    # Step 2 Enhancements
    effective_capacity_ratio: float = 1.0
    effective_irradiance_ratio: float = 1.0
    system_loss_factor: float = 0.0
    system_efficiency_pct: float = 0.0
    platform_sections: List[Dict[str, Any]] = field(default_factory=list)


class SolarPVModel:
    """
    Transparent physical model for 100 kWp Floating Photovoltaic Array.
    Follows IEC standard formulations for PV cell temperature, system losses,
    and power derating across 200 modules and 4 floating platform sections.
    """

    TOTAL_MODULES = 200
    MODULES_PER_PLATFORM = 50
    PLATFORM_COUNT = 4

    def __init__(self, pv_config: PVConfig, thermal_config: ThermalConfig):
        self.pv_config = pv_config
        self.thermal_config = thermal_config

        # Installed DC capacity in Watts (100 kWp = 100,000 W)
        self.p_stc_w = self.pv_config.installed_dc_capacity_kw * 1000.0

        # String electrical ratings
        self.v_mp_array_stc = self.pv_config.v_mp_stc_v * self.pv_config.modules_per_string
        self.i_mp_array_stc = self.pv_config.i_mp_stc_a * self.pv_config.strings_in_parallel

        # Total surface area approximation (200 modules * ~2.44 m² each = 488 m²)
        self.array_area_m2 = self.TOTAL_MODULES * 2.44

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

        # Standard NOCT Approximation: T_cell_ref = T_ambient + [(NOCT - 20) / 800] * G
        noct_term = (self.pv_config.noct_c - 20.0) / 800.0
        t_cell_ref = t_ambient + (noct_term * g_irradiance)

        # Floating Solar Thermal Model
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
        effective_capacity_ratio: float = 1.0,
        effective_irradiance_ratio: float = 1.0,
        system_loss_factor: float = 0.0,
        platform_statuses: Optional[List[Dict[str, Any]]] = None,
    ) -> PVOutputState:
        """
        Calculates instantaneous DC power, voltage, and current.
        
        :param g_irradiance: Solar irradiance (W/m²).
        :param t_ambient: Ambient temperature (°C).
        :param wind_speed_m_s: Local wind speed (m/s).
        :param degradation_factor: Panel health multiplier (1.0 = nominal, < 1.0 = degraded).
        :param override_cooling_mode: 'floating' or 'ground_reference'.
        :param override_delta_t: Explicit delta_T_water override.
        :param effective_capacity_ratio: Ratio of working panels (from panel failure).
        :param effective_irradiance_ratio: Mean effective irradiance ratio (from partial shading).
        :param system_loss_factor: Combined system losses (e.g. 0.02 to 0.05).
        :param platform_statuses: Optional list of individual platform health dicts.
        """
        # Bound checks
        g_clamped = max(0.0, g_irradiance)

        if g_clamped <= 0.0:
            t_cell, t_cell_ref, cooling_offset = self.calculate_cell_temperature(
                0.0, t_ambient, wind_speed_m_s, override_cooling_mode, override_delta_t
            )
            # Ensure platform_sections are still reported even during zero irradiance
            zero_platform_sections = []
            if platform_statuses:
                for p in platform_statuses:
                    tot = p.get("total_modules", 50)
                    failed = p.get("failed_modules", 0)
                    shaded = p.get("shaded_modules", 0)
                    zero_platform_sections.append({
                        "platform_id": p.get("platform_id", "PLATFORM"),
                        "total_modules": tot,
                        "working_modules": max(0, tot - failed),
                        "failed_modules": failed,
                        "shaded_modules": shaded,
                        "dc_power_kw": 0.0,
                        "status": p.get("status", "nominal"),
                    })
            else:
                for i in range(self.PLATFORM_COUNT):
                    zero_platform_sections.append({
                        "platform_id": f"PLATFORM_{chr(65 + i)}",
                        "total_modules": self.MODULES_PER_PLATFORM,
                        "working_modules": self.MODULES_PER_PLATFORM,
                        "failed_modules": 0,
                        "shaded_modules": 0,
                        "dc_power_kw": 0.0,
                        "status": "nominal",
                    })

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
                effective_capacity_ratio=effective_capacity_ratio,
                effective_irradiance_ratio=effective_irradiance_ratio,
                system_loss_factor=system_loss_factor,
                system_efficiency_pct=0.0,
                platform_sections=zero_platform_sections,
            )

        t_cell, t_cell_ref, cooling_offset = self.calculate_cell_temperature(
            g_clamped, t_ambient, wind_speed_m_s, override_cooling_mode, override_delta_t
        )

        # Solar DC power formulation: P_DC = P_STC * (G / 1000) * [1 + gamma * (T_cell - 25)]
        gamma = self.pv_config.temp_coefficient_gamma
        thermal_derating = 1.0 + gamma * (t_cell - self.pv_config.stc_cell_temp_c)
        thermal_derating = max(0.0, thermal_derating)

        # Theoretical expected un-degraded power
        p_dc_w_expected = self.p_stc_w * (g_clamped / self.pv_config.stc_irradiance_w_m2) * thermal_derating

        # Fault-induced capacity and shading derating
        cap_factor = max(0.0, min(1.0, effective_capacity_ratio))
        irr_factor = max(0.0, min(1.0, effective_irradiance_ratio))
        loss_multiplier = max(0.0, 1.0 - max(0.0, system_loss_factor))

        # Actual generated power subject to degradation, system losses, and fault injection
        p_dc_w_actual = (
            p_dc_w_expected
            * max(0.0, degradation_factor)
            * cap_factor
            * irr_factor
            * loss_multiplier
        )

        # Enforce that DC power never exceeds installed rated capacity under normal operating conditions
        p_dc_w_actual = min(self.p_stc_w, p_dc_w_actual)
        dc_power_kw = round(p_dc_w_actual / 1000.0, 3)

        # DC Voltage & Current estimation
        # Voltage derates with cell temperature (~ -0.3% / °C)
        v_thermal = 1.0 - 0.003 * (t_cell - self.pv_config.stc_cell_temp_c)
        
        # In open-circuit or panel failures, voltage or current drops
        v_dc = self.v_mp_array_stc * max(0.2, v_thermal)
        if cap_factor < 1.0 and cap_factor > 0.0:
            # When panels fail in series strings, array voltage reduces slightly or current drops
            v_dc *= (0.8 + 0.2 * cap_factor)
        
        # Current is proportional to power / voltage
        i_dc = (p_dc_w_actual / v_dc) if (v_dc > 0.0 and p_dc_w_actual > 0.0) else 0.0

        # Calculate platform sections breakdown
        platform_sections = []
        nominal_plat_power = (p_dc_w_expected / 1000.0) / self.PLATFORM_COUNT * loss_multiplier
        if platform_statuses:
            for p in platform_statuses:
                tot = p.get("total_modules", 50)
                failed = p.get("failed_modules", 0)
                shaded = p.get("shaded_modules", 0)
                s_factor = p.get("shade_factor", 0.0)
                working = max(0, tot - failed)
                # Effective modules generating in this platform
                eff_mod = (working - shaded) + shaded * max(0.0, 1.0 - s_factor)
                p_factor = (eff_mod / tot) if tot > 0 else 1.0
                p_dc = round(nominal_plat_power * p_factor, 2)
                platform_sections.append({
                    "platform_id": p.get("platform_id", "PLATFORM"),
                    "total_modules": tot,
                    "working_modules": working,
                    "failed_modules": failed,
                    "shaded_modules": shaded,
                    "dc_power_kw": p_dc,
                    "status": p.get("status", "nominal"),
                })
        else:
            # Default even distribution across 4 platforms
            for i in range(self.PLATFORM_COUNT):
                platform_sections.append({
                    "platform_id": f"PLATFORM_{chr(65 + i)}",
                    "total_modules": self.MODULES_PER_PLATFORM,
                    "working_modules": self.MODULES_PER_PLATFORM,
                    "failed_modules": 0,
                    "shaded_modules": 0,
                    "dc_power_kw": round(dc_power_kw / self.PLATFORM_COUNT, 2),
                    "status": "nominal",
                })

        # System efficiency: DC Power / Total Incident Solar Radiation on array area
        # G (W/m²) * Area (m²) = total incident solar watts
        solar_input_w = g_clamped * self.array_area_m2
        system_efficiency_pct = round((p_dc_w_actual / solar_input_w * 100.0), 2) if solar_input_w > 0 else 0.0

        return PVOutputState(
            solar_irradiance_w_m2=round(g_clamped, 2),
            ambient_temperature_c=round(t_ambient, 2),
            cell_temperature_c=round(t_cell, 2),
            reference_cell_temp_c=round(t_cell_ref, 2),
            cooling_offset_c=round(cooling_offset, 2),
            dc_power_kw=dc_power_kw,
            dc_voltage_v=round(v_dc, 2),
            dc_current_a=round(i_dc, 2),
            expected_power_kw=round(p_dc_w_expected / 1000.0, 3),
            degradation_factor=degradation_factor,
            is_operational=p_dc_w_actual > 10.0,
            effective_capacity_ratio=effective_capacity_ratio,
            effective_irradiance_ratio=effective_irradiance_ratio,
            system_loss_factor=system_loss_factor,
            system_efficiency_pct=system_efficiency_pct,
            platform_sections=platform_sections,
        )
