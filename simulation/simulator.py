"""
FloatTwin 4.0 - Master Floating Solar Farm Simulation Engine.
Coordinates environmental generation, PV thermodynamic modelling, inverter power
conversion, numerical energy integration, performance ratios, and scenario injections.
"""
from dataclasses import dataclass, asdict
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Generator, List, Optional, Callable
import pandas as pd

from config.loader import SimulationConfig, load_simulation_config
from simulation.environment import EnvironmentalModel, EnvironmentalState
from simulation.solar_model import SolarPVModel, PVOutputState
from simulation.inverter import InverterModel, InverterOutputState
from simulation.scenarios import ScenarioManager, ScenarioType, ScenarioModifiers
from utils.logger import setup_logger

logger = setup_logger("simulation_engine")


@dataclass
class SimulationTelemetryPoint:
    farm_id: str
    run_id: str
    step_index: int
    timestamp: str
    elapsed_seconds: float
    source_type: str  # Always "simulated"
    # Environmental
    solar_irradiance_w_m2: float
    ambient_temperature_c: float
    water_temperature_c: float
    relative_humidity_pct: float
    wind_speed_m_s: float
    # Thermal
    cell_temperature_c: float
    reference_cell_temp_c: float
    cooling_offset_c: float
    cooling_mode: str
    # Electrical
    dc_power_kw: float
    dc_voltage_v: float
    dc_current_a: float
    ac_output_power_kw: float
    inverter_efficiency: float
    is_clipping: bool
    is_operational: bool
    # Benchmark & Performance
    expected_dc_power_kw: float
    power_deficit_kw: float
    cumulative_energy_kwh: float
    reference_yield_kwh: float
    performance_ratio: float
    # Network status (for scenario 8 & 9)
    mqtt_active: bool


class FloatTwinSimulator:
    """
    Simulates operational dynamics of a 100 kWp floating solar farm.
    Supports deterministic reproducibility, energy accumulation, and telemetry streaming.
    """

    def __init__(
        self,
        config: Optional[SimulationConfig] = None,
        scenario_type: ScenarioType = ScenarioType.EXP01_NORMAL_SUNNY,
        run_id: Optional[str] = None,
        start_hour: float = 6.0,
    ):
        self.config = config or load_simulation_config()
        self.scenario_manager = ScenarioManager(scenario_type)
        self.run_id = run_id or f"RUN_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}"

        # Initialize physical sub-models
        self.env_model = EnvironmentalModel(
            self.config.environmental, random_seed=self.config.simulation.random_seed
        )
        self.pv_model = SolarPVModel(self.config.photovoltaic, self.config.thermal_model)
        self.inv_model = InverterModel(self.config.inverter)

        # Cumulative energy tracking
        self.cumulative_energy_kwh = 0.0
        self.cumulative_ref_yield_kwh = 0.0
        self.step_index = 0
        self.start_hour = start_hour
        hour_int = int(start_hour)
        minute_int = int((start_hour - hour_int) * 60)
        self.base_time = datetime(2026, 6, 21, hour_int, minute_int, 0, tzinfo=timezone.utc)

    def reset(self, new_seed: Optional[int] = None):
        """Resets the simulator state for a fresh execution run."""
        seed = new_seed if new_seed is not None else self.config.simulation.random_seed
        self.env_model = EnvironmentalModel(self.config.environmental, random_seed=seed)
        self.cumulative_energy_kwh = 0.0
        self.cumulative_ref_yield_kwh = 0.0
        self.step_index = 0

    def step(self, elapsed_seconds: float, dt_seconds: float, total_duration_s: float) -> SimulationTelemetryPoint:
        """Computes a single simulation time-step."""
        self.step_index += 1
        current_dt = self.base_time + timedelta(seconds=elapsed_seconds)
        timestamp_str = current_dt.isoformat()

        # Retrieve active scenario modifiers
        mod = self.scenario_manager.get_modifiers(elapsed_seconds, total_duration_s)

        # 1. Environmental Simulation
        effective_time = elapsed_seconds + (self.start_hour * 3600.0)
        env_state: EnvironmentalState = self.env_model.calculate_conditions(
            time_seconds=effective_time,
            cloud_factor=mod.cloud_factor,
            temp_anomaly_c=mod.ambient_temp_offset_c,
            water_temp_anomaly_c=mod.water_temp_offset_c,
        )

        # 2. PV Array Physics & Thermal Derating
        pv_state: PVOutputState = self.pv_model.calculate_dc_output(
            g_irradiance=env_state.solar_irradiance_w_m2,
            t_ambient=env_state.ambient_temperature_c,
            wind_speed_m_s=env_state.wind_speed_m_s,
            degradation_factor=mod.panel_degradation,
            override_cooling_mode=mod.cooling_mode,
            override_delta_t=mod.delta_t_water,
        )

        # 3. Inverter Power Conversion & Clipping
        inv_state: InverterOutputState = self.inv_model.convert_dc_to_ac(
            dc_power_kw=pv_state.dc_power_kw,
            efficiency_degradation=mod.inverter_degradation,
        )

        # 4. Energy Integration (Section 6.5)
        # Energy_kWh = Power_kW * (dt_seconds / 3600.0)
        hours_elapsed = dt_seconds / 3600.0
        self.cumulative_energy_kwh += inv_state.ac_output_power_kw * hours_elapsed

        # Reference Yield Energy: (G / 1000) * P_STC_kW * dt_hours
        p_stc_kw = self.config.photovoltaic.installed_dc_capacity_kw
        ref_step_kwh = (env_state.solar_irradiance_w_m2 / 1000.0) * p_stc_kw * hours_elapsed
        self.cumulative_ref_yield_kwh += ref_step_kwh

        # 5. Performance Ratio (Section 6.6)
        if self.cumulative_ref_yield_kwh > 0.1:
            pr = min(1.0, max(0.0, self.cumulative_energy_kwh / self.cumulative_ref_yield_kwh))
        else:
            pr = 0.0

        power_deficit = max(0.0, pv_state.expected_power_kw - pv_state.dc_power_kw)

        return SimulationTelemetryPoint(
            farm_id=self.config.farm.farm_id,
            run_id=self.run_id,
            step_index=self.step_index,
            timestamp=timestamp_str,
            elapsed_seconds=elapsed_seconds,
            source_type="simulated",
            solar_irradiance_w_m2=env_state.solar_irradiance_w_m2,
            ambient_temperature_c=env_state.ambient_temperature_c,
            water_temperature_c=env_state.water_temperature_c,
            relative_humidity_pct=env_state.relative_humidity_pct,
            wind_speed_m_s=env_state.wind_speed_m_s,
            cell_temperature_c=pv_state.cell_temperature_c,
            reference_cell_temp_c=pv_state.reference_cell_temp_c,
            cooling_offset_c=pv_state.cooling_offset_c,
            cooling_mode=mod.cooling_mode,
            dc_power_kw=pv_state.dc_power_kw,
            dc_voltage_v=pv_state.dc_voltage_v,
            dc_current_a=pv_state.dc_current_a,
            ac_output_power_kw=inv_state.ac_output_power_kw,
            inverter_efficiency=inv_state.efficiency,
            is_clipping=inv_state.is_clipping,
            is_operational=pv_state.is_operational,
            expected_dc_power_kw=pv_state.expected_power_kw,
            power_deficit_kw=round(power_deficit, 3),
            cumulative_energy_kwh=round(self.cumulative_energy_kwh, 4),
            reference_yield_kwh=round(self.cumulative_ref_yield_kwh, 4),
            performance_ratio=round(pr, 4),
            mqtt_active=not mod.drop_mqtt,
        )

    def run_simulation(
        self,
        duration_hours: Optional[float] = None,
        callback: Optional[Callable[[SimulationTelemetryPoint], None]] = None,
    ) -> List[SimulationTelemetryPoint]:
        """Runs the entire simulation and returns all recorded telemetry points."""
        dur_hours = duration_hours if duration_hours is not None else self.config.simulation.simulation_duration_hours
        dt = self.config.simulation.time_step_seconds
        total_seconds = dur_hours * 3600.0

        records: List[SimulationTelemetryPoint] = []
        elapsed = 0.0

        logger.info(
            f"Starting simulation run '{self.run_id}': duration={dur_hours}h, dt={dt}s, scenario={self.scenario_manager.scenario_type.value}"
        )

        while elapsed < total_seconds:
            point = self.step(elapsed, dt, total_seconds)
            records.append(point)
            if callback:
                callback(point)
            elapsed += dt

        logger.info(
            f"Completed simulation run '{self.run_id}'. Total steps={len(records)}, Final Energy={self.cumulative_energy_kwh:.2f} kWh"
        )
        return records

    def export_to_csv(self, records: List[SimulationTelemetryPoint], output_path: Path) -> Path:
        """Exports recorded telemetry points to a CSV dataset."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        data = [asdict(pt) for pt in records]
        df = pd.DataFrame(data)
        df.to_csv(output_path, index=False)
        logger.info(f"Exported {len(records)} simulation telemetry rows to {output_path}")
        return output_path
