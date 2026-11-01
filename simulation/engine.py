"""
FloatTwin 4.0 - Real-Time Solar Farm Simulation Engine.
Manages continuous background ticking, physical telemetry generation, numerical energy integration,
fault injection derating, dynamic weather overrides, and WebSocket frame dispatching.
"""
import asyncio
import threading
import time
from collections import deque
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional, Set
from pydantic import BaseModel, Field

from config.loader import SimulationConfig, load_simulation_config
from simulation.environment import EnvironmentalModel, EnvironmentalState
from simulation.solar_model import SolarPVModel, PVOutputState
from simulation.inverter import InverterModel, InverterOutputState
from simulation.fault_injection import FaultInjectionManager
from utils.logger import setup_logger

logger = setup_logger("simulation_engine")


class WeatherOverride(BaseModel):
    solar_irradiance_w_m2: Optional[float] = Field(None, ge=0.0, le=1500.0)
    ambient_temperature_c: Optional[float] = Field(None, ge=-20.0, le=60.0)
    wind_speed_m_s: Optional[float] = Field(None, ge=0.0, le=50.0)
    relative_humidity_pct: Optional[float] = Field(None, ge=0.0, le=100.0)
    cloud_factor: Optional[float] = Field(None, ge=0.0, le=1.0)


class SimulationTelemetryModel(BaseModel):
    timestamp: str
    elapsed_seconds: float
    time_of_day_hours: float
    is_running: bool
    source_type: str = "simulated"
    # Environmental Sensors
    solar_irradiance_w_m2: float
    ambient_temperature_c: float
    water_temperature_c: float
    solar_panel_temperature_c: float
    cooling_offset_c: float
    wind_speed_m_s: float
    relative_humidity_pct: float
    # Electrical Subsystem
    dc_power_kw: float
    dc_voltage_v: float
    dc_current_a: float
    ac_power_kw: float
    inverter_efficiency_pct: float
    is_clipping: bool
    daily_energy_generation_kwh: float
    system_efficiency_pct: float
    # System Architecture
    installed_capacity_kw: float = 100.0
    total_panels: int = 200
    rated_panel_wp: float = 500.0
    # Faults & Platforms
    active_faults: Dict[str, Any]
    platform_sections: List[Dict[str, Any]]


class RealTimeSimulationEngine:
    """
    Continuous real-time simulation manager for 100 kWp floating solar PV farm.
    Runs asynchronously or in a background worker thread.
    """

    def __init__(self, config: Optional[SimulationConfig] = None, start_hour: float = 6.0):
        self.config = config or load_simulation_config()
        self.start_hour = start_hour

        # Physical Submodels
        self.env_model = EnvironmentalModel(self.config.environmental, random_seed=self.config.simulation.random_seed)
        self.pv_model = SolarPVModel(self.config.photovoltaic, self.config.thermal_model)
        self.inv_model = InverterModel(self.config.inverter)
        self.fault_manager = FaultInjectionManager()

        # Operational State
        self.is_running: bool = True
        self.step_index: int = 0
        self.elapsed_sim_seconds: float = 0.0
        self.base_time = datetime(2026, 6, 21, int(start_hour), int((start_hour % 1) * 60), 0, tzinfo=timezone.utc)
        self.sim_dt_seconds: float = float(self.config.simulation.time_step_seconds)  # e.g. 5.0 seconds
        self.tick_interval_real_seconds: float = 1.0  # 1 real second per tick
        self.daily_energy_kwh: float = 0.0

        # Dynamic Weather Overrides
        self.weather_override: Optional[WeatherOverride] = None

        # Telemetry History Buffer (last 1000 observations)
        self.history: deque = deque(maxlen=1000)
        self._lock = threading.Lock()

        # WebSocket Broadcast Subscribers
        self._websocket_subscribers: Set[Any] = set()

        # Background Thread Control
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()

        # Pre-seed initial state
        self._current_telemetry: Optional[SimulationTelemetryModel] = None
        self.step()

    def start(self):
        """Starts or resumes continuous background simulation ticking."""
        with self._lock:
            self.is_running = True
        logger.info("Simulation engine started.")

    def stop(self):
        """Pauses continuous simulation ticking."""
        with self._lock:
            self.is_running = False
        logger.info("Simulation engine stopped.")

    def reset(self):
        """Resets simulation time to start_hour, clears accumulated energy and faults."""
        with self._lock:
            self.elapsed_sim_seconds = 0.0
            self.step_index = 0
            self.daily_energy_kwh = 0.0
            self.weather_override = None
            self.fault_manager.reset_all_faults()
            self.history.clear()
        # Compute fresh state without advancing time
        self.step(advance_time=False)
        logger.info("Simulation engine reset to initial conditions.")

    def set_weather_override(self, override: WeatherOverride):
        """Applies dynamic weather override parameters."""
        with self._lock:
            self.weather_override = override
        logger.info(f"Weather override applied: {override.dict(exclude_none=True)}")
        # Step once without advancing time to immediately reflect change
        self.step(advance_time=False)

    def clear_weather_override(self):
        """Clears manual weather override, reverting to diurnal curve."""
        with self._lock:
            self.weather_override = None
        logger.info("Weather override cleared; reverting to natural diurnal curve.")
        self.step(advance_time=False)

    def step(self, advance_time: bool = True) -> SimulationTelemetryModel:
        """
        Calculates a single simulation time-step.
        Updates physical parameters, deratings, inverter conversion, and energy accumulation.
        """
        with self._lock:
            current_dt = self.base_time + timedelta(seconds=self.elapsed_sim_seconds)
            timestamp_str = current_dt.isoformat()
            time_of_day_hours = (self.start_hour + (self.elapsed_sim_seconds / 3600.0)) % 24.0

            # 1. Environmental Simulation
            effective_time_s = (time_of_day_hours * 3600.0)
            cloud_factor = 0.0
            if self.weather_override and self.weather_override.cloud_factor is not None:
                cloud_factor = self.weather_override.cloud_factor

            env_state: EnvironmentalState = self.env_model.calculate_conditions(
                time_seconds=effective_time_s,
                cloud_factor=cloud_factor,
            )

            # Apply Weather Overrides if configured
            irradiance = env_state.solar_irradiance_w_m2
            ambient_temp = env_state.ambient_temperature_c
            wind_speed = env_state.wind_speed_m_s
            humidity = env_state.relative_humidity_pct
            water_temp = env_state.water_temperature_c

            if self.weather_override:
                if self.weather_override.solar_irradiance_w_m2 is not None:
                    irradiance = self.weather_override.solar_irradiance_w_m2
                if self.weather_override.ambient_temperature_c is not None:
                    ambient_temp = self.weather_override.ambient_temperature_c
                if self.weather_override.wind_speed_m_s is not None:
                    wind_speed = self.weather_override.wind_speed_m_s
                if self.weather_override.relative_humidity_pct is not None:
                    humidity = self.weather_override.relative_humidity_pct

            # Apply Sensor Malfunction Biases (if any)
            sensor_faults = self.fault_manager.sensor_malfunction
            irradiance_meas = max(0.0, irradiance + sensor_faults.irradiance_bias_w_m2)
            ambient_temp_meas = ambient_temp + sensor_faults.ambient_temp_bias_c
            wind_speed_meas = max(0.0, wind_speed + sensor_faults.wind_speed_bias_m_s)

            # 2. Fault Analysis & Array Deratings
            derating_info = self.fault_manager.compute_array_derating()
            cap_ratio = derating_info["effective_capacity_ratio"]
            irr_ratio = derating_info["effective_irradiance_ratio"]
            is_inv_tripped = derating_info["inverter_tripped"]

            # 3. PV Array Output Calculation
            pv_state: PVOutputState = self.pv_model.calculate_dc_output(
                g_irradiance=irradiance_meas,
                t_ambient=ambient_temp_meas,
                wind_speed_m_s=wind_speed_meas,
                degradation_factor=1.0,
                effective_capacity_ratio=cap_ratio,
                effective_irradiance_ratio=irr_ratio,
                system_loss_factor=0.03,  # 3% standard balance-of-system losses
                platform_statuses=derating_info["platform_statuses"],
            )

            # Panel temp sensor bias
            panel_temp_meas = round(pv_state.cell_temperature_c + sensor_faults.panel_temp_bias_c, 2)

            # 4. Inverter Conversion & AC Generation
            inv_state: InverterOutputState = self.inv_model.convert_dc_to_ac(
                dc_power_kw=pv_state.dc_power_kw,
                efficiency_degradation=1.0,
                is_tripped=is_inv_tripped,
            )

            # 5. Daily Energy Accumulation (Section 6.5)
            # Energy_kWh = Power_kW * (dt_seconds / 3600.0)
            if self.is_running and advance_time:
                dt_hours = self.sim_dt_seconds / 3600.0
                self.daily_energy_kwh += inv_state.ac_output_power_kw * dt_hours
                self.elapsed_sim_seconds += self.sim_dt_seconds
                self.step_index += 1

            # 6. Overall System Efficiency (%)
            # Ratio of AC Power to Total Solar Power Incident on Array Area
            solar_input_kw = (irradiance_meas * self.pv_model.array_area_m2) / 1000.0
            system_eff_pct = round((inv_state.ac_output_power_kw / solar_input_kw * 100.0), 2) if solar_input_kw > 0.1 else 0.0

            telemetry = SimulationTelemetryModel(
                timestamp=timestamp_str,
                elapsed_seconds=round(self.elapsed_sim_seconds, 1),
                time_of_day_hours=round(time_of_day_hours, 2),
                is_running=self.is_running,
                source_type="simulated",
                solar_irradiance_w_m2=round(irradiance_meas, 2),
                ambient_temperature_c=round(ambient_temp_meas, 2),
                water_temperature_c=round(water_temp, 2),
                solar_panel_temperature_c=panel_temp_meas,
                cooling_offset_c=pv_state.cooling_offset_c,
                wind_speed_m_s=round(wind_speed_meas, 2),
                relative_humidity_pct=round(humidity, 1),
                dc_power_kw=pv_state.dc_power_kw,
                dc_voltage_v=pv_state.dc_voltage_v,
                dc_current_a=pv_state.dc_current_a,
                ac_power_kw=inv_state.ac_output_power_kw,
                inverter_efficiency_pct=round(inv_state.efficiency * 100.0, 2),
                is_clipping=inv_state.is_clipping,
                daily_energy_generation_kwh=round(self.daily_energy_kwh, 3),
                system_efficiency_pct=system_eff_pct,
                installed_capacity_kw=self.config.photovoltaic.installed_dc_capacity_kw,
                total_panels=self.pv_model.TOTAL_MODULES,
                rated_panel_wp=self.config.photovoltaic.module_rating_wp,
                active_faults=self.fault_manager.to_dict(),
                platform_sections=pv_state.platform_sections,
            )

            self._current_telemetry = telemetry
            self.history.append(telemetry.dict())
            return telemetry

    def get_current_telemetry(self) -> SimulationTelemetryModel:
        """Returns the most recent simulation telemetry snapshot."""
        with self._lock:
            if self._current_telemetry is None:
                self.step()
            return self._current_telemetry

    def get_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Returns the most recent historical telemetry records."""
        with self._lock:
            items = list(self.history)
            return items[-limit:] if limit > 0 else items

    # --- Background Execution Loop ---
    def start_background_loop(self):
        """Starts continuous ticking in a dedicated daemon thread."""
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="FloatTwinSimThread")
        self._thread.start()
        logger.info("Simulation background thread spawned.")

    def stop_background_loop(self):
        """Gracefully halts background ticking."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        logger.info("Simulation background thread stopped.")

    def _run_loop(self):
        """Worker loop executing every tick_interval_real_seconds."""
        while not self._stop_event.is_set():
            if self.is_running:
                telemetry = self.step()
                # Broadcast to WebSockets
                self._broadcast_websocket(telemetry.dict())
            time.sleep(self.tick_interval_real_seconds)

    # --- WebSocket Broadcast Mechanism ---
    def register_websocket(self, ws: Any):
        """Registers a connected WebSocket client for live telemetry streaming."""
        self._websocket_subscribers.add(ws)
        logger.info(f"WebSocket client connected. Total clients: {len(self._websocket_subscribers)}")

    def unregister_websocket(self, ws: Any):
        """Removes a disconnected WebSocket client."""
        self._websocket_subscribers.discard(ws)
        logger.info(f"WebSocket client disconnected. Total clients: {len(self._websocket_subscribers)}")

    def _broadcast_websocket(self, data: Dict[str, Any]):
        """Dispatches data asynchronously to all active WebSocket clients."""
        if not self._websocket_subscribers:
            return
        dead = []
        for ws in list(self._websocket_subscribers):
            try:
                # If running inside asyncio event loop, schedule coroutine
                asyncio.run_coroutine_threadsafe(ws.send_json(data), ws.app.state.event_loop)
            except Exception:
                try:
                    # Alternative direct send
                    coro = ws.send_json(data)
                    asyncio.create_task(coro)
                except Exception:
                    dead.append(ws)
        for d in dead:
            self._websocket_subscribers.discard(d)


# Global singleton instance
simulation_engine = RealTimeSimulationEngine()
