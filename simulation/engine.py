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
from mqtt.publisher import FloatTwinMQTTPublisher
from database.influx_client import FloatTwinDatabaseClient
from mqtt.schemas import (
    EnvironmentalTelemetryMessage,
    ElectricalTelemetryMessage,
    PanelTelemetryMessage,
    PlatformTelemetryMessage,
    InverterTelemetryMessage,
    FaultEventMessage,
    TwinStateMessage,
    SystemStatusMessage,
)
from utils.logger import setup_logger

logger = setup_logger("simulation_engine")


class WeatherOverride(BaseModel):
    solar_irradiance_w_m2: Optional[float] = Field(None, ge=0.0, le=1500.0)
    ambient_temperature_c: Optional[float] = Field(None, ge=-20.0, le=60.0)
    wind_speed_m_s: Optional[float] = Field(None, ge=0.0, le=50.0)
    relative_humidity_pct: Optional[float] = Field(None, ge=0.0, le=100.0)
    cloud_factor: Optional[float] = Field(None, ge=0.0, le=1.0)
    # Surroundings & Reservoir Controls
    time_of_day_hours: Optional[float] = Field(None, ge=0.0, le=24.0)
    water_temperature_c: Optional[float] = Field(None, ge=0.0, le=50.0)
    wave_height_m: Optional[float] = Field(None, ge=0.0, le=3.0)
    water_level_m: Optional[float] = Field(None, ge=180.0, le=220.0)
    rain_rate_mm_h: Optional[float] = Field(None, ge=0.0, le=150.0)
    weather_condition: Optional[str] = Field(None)
    # Physical Twin Modifiers
    soiling_ratio: Optional[float] = Field(None, ge=0.0, le=0.5)
    biofouling_ratio: Optional[float] = Field(None, ge=0.0, le=1.0)
    curtailment_limit_kw: Optional[float] = Field(None, ge=0.0, le=120.0)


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
    # Surroundings & Reservoir Dynamics
    wave_height_m: float = 0.10
    water_level_m: float = 196.5
    rain_rate_mm_h: float = 0.0
    weather_condition: str = "CLEAR"
    cloud_factor: float = 0.0
    soiling_ratio: float = 0.0
    biofouling_ratio: float = 0.0
    curtailment_limit_kw: Optional[float] = None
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

        # Step 3 IoT Infrastructure
        self.mqtt_publisher = FloatTwinMQTTPublisher()
        self.db_client = FloatTwinDatabaseClient()
        self._last_mqtt_reconnect_time: float = 0.0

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
        """Applies and merges dynamic weather and surroundings override parameters."""
        with self._lock:
            if self.weather_override is None:
                self.weather_override = override
            else:
                curr_data = self.weather_override.model_dump(exclude_none=True) if hasattr(self.weather_override, 'model_dump') else self.weather_override.dict(exclude_none=True)
                new_data = override.model_dump(exclude_none=True) if hasattr(override, 'model_dump') else override.dict(exclude_none=True)
                curr_data.update(new_data)
                self.weather_override = WeatherOverride(**curr_data)
        logger.info(f"Weather override applied: {self.weather_override}")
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

            # Override time of day if set
            if self.weather_override and self.weather_override.time_of_day_hours is not None:
                time_of_day_hours = self.weather_override.time_of_day_hours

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

            # Physical twin parameters
            soiling_ratio = 0.0
            biofouling_ratio = 0.0
            override_delta_t = None
            degradation_factor = 1.0

            if self.weather_override:
                if self.weather_override.solar_irradiance_w_m2 is not None:
                    irradiance = self.weather_override.solar_irradiance_w_m2
                if self.weather_override.ambient_temperature_c is not None:
                    ambient_temp = self.weather_override.ambient_temperature_c
                if self.weather_override.wind_speed_m_s is not None:
                    wind_speed = self.weather_override.wind_speed_m_s
                if self.weather_override.relative_humidity_pct is not None:
                    humidity = self.weather_override.relative_humidity_pct
                if self.weather_override.water_temperature_c is not None:
                    water_temp = self.weather_override.water_temperature_c
                if self.weather_override.soiling_ratio is not None:
                    soiling_ratio = max(0.0, min(0.5, self.weather_override.soiling_ratio))
                    degradation_factor = max(0.0, 1.0 - soiling_ratio)
                if self.weather_override.biofouling_ratio is not None:
                    biofouling_ratio = max(0.0, min(1.0, self.weather_override.biofouling_ratio))
                    override_delta_t = 5.2 * max(0.08, 1.0 - 0.85 * biofouling_ratio)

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
                degradation_factor=degradation_factor,
                override_delta_t=override_delta_t,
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

            # Curtailment limit
            is_clipping = inv_state.is_clipping
            ac_power_out = inv_state.ac_output_power_kw
            curtailment_limit = None
            if self.weather_override and self.weather_override.curtailment_limit_kw is not None:
                curtailment_limit = self.weather_override.curtailment_limit_kw
                if ac_power_out > curtailment_limit:
                    ac_power_out = curtailment_limit
                    is_clipping = True

            # Surroundings & Reservoir physical dynamics
            if self.weather_override and self.weather_override.wave_height_m is not None:
                wave_height_m = self.weather_override.wave_height_m
            else:
                wave_height_m = max(0.04, round(0.035 * (wind_speed_meas ** 1.15), 3))

            water_level_m = self.weather_override.water_level_m if (self.weather_override and self.weather_override.water_level_m is not None) else 196.5
            rain_rate_mm_h = self.weather_override.rain_rate_mm_h if (self.weather_override and self.weather_override.rain_rate_mm_h is not None) else 0.0

            if self.weather_override and self.weather_override.weather_condition is not None:
                weather_condition = self.weather_override.weather_condition
            else:
                if rain_rate_mm_h > 30.0:
                    weather_condition = "STORM"
                elif rain_rate_mm_h > 1.0:
                    weather_condition = "RAIN"
                elif cloud_factor > 0.65:
                    weather_condition = "OVERCAST"
                elif cloud_factor > 0.25:
                    weather_condition = "PARTLY_CLOUDY"
                elif time_of_day_hours < 5.5 or time_of_day_hours > 19.5:
                    weather_condition = "NIGHT"
                elif ambient_temp_meas >= 38.0:
                    weather_condition = "HEATWAVE"
                else:
                    weather_condition = "CLEAR"

            # 5. Daily Energy Accumulation (Section 6.5)
            # Energy_kWh = Power_kW * (dt_seconds / 3600.0)
            if self.is_running and advance_time:
                dt_hours = self.sim_dt_seconds / 3600.0
                self.daily_energy_kwh += ac_power_out * dt_hours
                self.elapsed_sim_seconds += self.sim_dt_seconds
                self.step_index += 1

            # 6. Overall System Efficiency (%)
            # Ratio of AC Power to Total Solar Power Incident on Array Area
            solar_input_kw = (irradiance_meas * self.pv_model.array_area_m2) / 1000.0
            system_eff_pct = round((ac_power_out / solar_input_kw * 100.0), 2) if solar_input_kw > 0.1 else 0.0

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
                wave_height_m=round(wave_height_m, 2),
                water_level_m=round(water_level_m, 2),
                rain_rate_mm_h=round(rain_rate_mm_h, 1),
                weather_condition=weather_condition,
                cloud_factor=round(cloud_factor, 2),
                soiling_ratio=round(soiling_ratio, 2),
                biofouling_ratio=round(biofouling_ratio, 2),
                curtailment_limit_kw=curtailment_limit,
                dc_power_kw=pv_state.dc_power_kw,
                dc_voltage_v=pv_state.dc_voltage_v,
                dc_current_a=pv_state.dc_current_a,
                ac_power_kw=ac_power_out,
                inverter_efficiency_pct=round(inv_state.efficiency * 100.0, 2),
                is_clipping=is_clipping,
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
        """Starts continuous ticking in a dedicated daemon thread and initiates MQTT."""
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        
        # Connect to MQTT non-blockingly
        try:
            self.mqtt_publisher.connect(timeout=1.0)
        except Exception as e:
            logger.debug(f"Initial MQTT broker connection skipped: {e}")

        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="FloatTwinSimThread")
        self._thread.start()
        logger.info("Simulation background thread spawned.")

    def stop_background_loop(self):
        """Gracefully halts background ticking and disconnects publisher."""
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        try:
            self.mqtt_publisher.disconnect()
        except Exception:
            pass
        logger.info("Simulation background thread stopped.")

    def _run_loop(self):
        """Worker loop executing every tick_interval_real_seconds."""
        while not self._stop_event.is_set():
            if self.is_running:
                telemetry = self.step()
                # 1. Broadcast to WebSockets
                self._broadcast_websocket(telemetry.dict())
                # 2. Publish to MQTT Topics (Non-blocking)
                self._publish_mqtt(telemetry)
                # 3. Write to InfluxDB & SQLite (Non-blocking)
                self._persist_telemetry(telemetry)
            time.sleep(self.tick_interval_real_seconds)

    def _publish_mqtt(self, telemetry: SimulationTelemetryModel):
        """Dispatches real-time simulation telemetry across MQTT topic namespace."""
        now = time.time()
        if not self.mqtt_publisher.is_connected:
            if now - self._last_mqtt_reconnect_time > 10.0:
                self._last_mqtt_reconnect_time = now
                try:
                    self.mqtt_publisher.connect(timeout=0.2)
                except Exception:
                    pass
            if not self.mqtt_publisher.is_connected:
                return

        try:
            # 1. Environment: floattwin/farm01/environment
            env_msg = EnvironmentalTelemetryMessage(
                farm_id="FLOATTWIN_001",
                asset_id="ENV_01",
                timestamp=telemetry.timestamp,
                solar_irradiance_w_m2=telemetry.solar_irradiance_w_m2,
                ambient_temperature_c=telemetry.ambient_temperature_c,
                water_temperature_c=telemetry.water_temperature_c,
                relative_humidity_pct=telemetry.relative_humidity_pct,
                wind_speed_m_s=telemetry.wind_speed_m_s,
            )
            self.mqtt_publisher.publish_environment(env_msg)

            # 2. Electrical: floattwin/farm01/electrical
            elec_msg = ElectricalTelemetryMessage(
                farm_id="FLOATTWIN_001",
                asset_id="ELEC_01",
                timestamp=telemetry.timestamp,
                cell_temperature_c=telemetry.solar_panel_temperature_c,
                cooling_offset_c=telemetry.cooling_offset_c,
                dc_power_kw=telemetry.dc_power_kw,
                dc_voltage_v=telemetry.dc_voltage_v,
                dc_current_a=telemetry.dc_current_a,
                ac_output_power_kw=telemetry.ac_power_kw,
                inverter_efficiency=telemetry.inverter_efficiency_pct / 100.0,
                is_clipping=telemetry.is_clipping,
                cumulative_energy_kwh=telemetry.daily_energy_generation_kwh,
                system_efficiency_pct=telemetry.system_efficiency_pct,
            )
            self.mqtt_publisher.publish_electrical(elec_msg)

            # 3. Panels: floattwin/farm01/panels
            faults = telemetry.active_faults or {}
            pf = faults.get("panel_failure", {})
            ps = faults.get("partial_shading", {})
            panel_msg = PanelTelemetryMessage(
                farm_id="FLOATTWIN_001",
                asset_id="PANELS_ALL",
                timestamp=telemetry.timestamp,
                total_panels=telemetry.total_panels,
                rated_panel_wp=telemetry.rated_panel_wp,
                working_panels_count=telemetry.total_panels - pf.get("failed_count", 0),
                failed_panels_count=pf.get("failed_count", 0),
                shaded_panels_count=ps.get("shaded_count", 0),
                failed_indices=pf.get("failed_indices", []),
                shaded_indices=ps.get("shaded_indices", []),
                effective_capacity_ratio=(telemetry.total_panels - pf.get("failed_count", 0)) / telemetry.total_panels,
            )
            self.mqtt_publisher.publish_panels(panel_msg)

            # 4. Platforms: floattwin/farm01/platforms
            for p in telemetry.platform_sections:
                plat_msg = PlatformTelemetryMessage(
                    farm_id="FLOATTWIN_001",
                    platform_id=p.get("platform_id", "PLATFORM_A"),
                    platform_index=ord(p.get("platform_id", "A")[-1]) - ord('A') if p.get("platform_id") else 0,
                    timestamp=telemetry.timestamp,
                    total_modules=p.get("total_modules", 50),
                    working_modules=p.get("working_modules", 50),
                    failed_modules=p.get("failed_modules", 0),
                    shaded_modules=p.get("shaded_modules", 0),
                    dc_power_kw=p.get("dc_power_kw", 0.0),
                    status=p.get("status", "nominal"),
                )
                self.mqtt_publisher.publish_platform(plat_msg)

            # 5. Inverters: floattwin/farm01/inverters
            inv_fault = faults.get("inverter_failure", {})
            inv_msg = InverterTelemetryMessage(
                farm_id="FLOATTWIN_001",
                inverter_id="INV_001",
                timestamp=telemetry.timestamp,
                rated_capacity_kw=100.0,
                dc_input_power_kw=telemetry.dc_power_kw,
                ac_output_power_kw=telemetry.ac_power_kw,
                efficiency=telemetry.inverter_efficiency_pct / 100.0,
                efficiency_pct=telemetry.inverter_efficiency_pct,
                is_clipping=telemetry.is_clipping,
                is_operating=telemetry.ac_power_kw > 0.0,
                is_tripped=inv_fault.get("is_tripped", False),
                tripped_reason=inv_fault.get("tripped_reason", ""),
            )
            self.mqtt_publisher.publish_inverter(inv_msg)

            # 6. Fault Events: floattwin/farm01/faults (QoS 1)
            total_faults = pf.get("failed_count", 0) + ps.get("shaded_count", 0) + (1 if inv_fault.get("is_tripped") else 0)
            if total_faults > 0:
                fault_event = FaultEventMessage(
                    farm_id="FLOATTWIN_001",
                    asset_id="FAULT_MONITOR",
                    timestamp=telemetry.timestamp,
                    event_id=f"FLT_{int(now * 1000) % 1000000}",
                    event_type="active_faults",
                    severity="CRITICAL" if inv_fault.get("is_tripped") or pf.get("failed_count", 0) > 20 else "WARNING",
                    affected_component="ARRAY",
                    details=faults,
                    is_active=True,
                )
                self.mqtt_publisher.publish_fault(fault_event)

            # 7. System Status: floattwin/farm01/system/status
            status_msg = SystemStatusMessage(
                farm_id="FLOATTWIN_001",
                asset_id="SYSTEM",
                timestamp=telemetry.timestamp,
                simulation_status="RUNNING" if telemetry.is_running else "STOPPED",
                installed_capacity_kw=telemetry.installed_capacity_kw,
                total_panels=telemetry.total_panels,
                elapsed_seconds=telemetry.elapsed_seconds,
                uptime_seconds=telemetry.elapsed_seconds,
                heartbeat_seq=self.step_index,
                active_faults_count=total_faults,
            )
            self.mqtt_publisher.publish_system_status(status_msg)

            # 8. Twin State: floattwin/farm01/twin/state
            twin_msg = TwinStateMessage(
                farm_id="FLOATTWIN_001",
                asset_id="TWIN_01",
                timestamp=telemetry.timestamp,
                twin_status="ONLINE" if telemetry.is_running else "STANDBY",
                generation_kw=telemetry.ac_power_kw,
                irradiance_w_m2=telemetry.solar_irradiance_w_m2,
                cell_temperature_c=telemetry.solar_panel_temperature_c,
                water_temperature_c=telemetry.water_temperature_c,
                active_alerts=total_faults,
                stale_duration_seconds=0.0,
                sync_latency_ms=1.5,
                last_physical_timestamp=telemetry.timestamp,
            )
            self.mqtt_publisher.publish_twin_state(twin_msg)

            # 9. Unified Live SCADA Telemetry: floattwin/farm01/telemetry
            scada_msg = {
                "farm_id": "FLOATTWIN_001",
                "timestamp": telemetry.timestamp,
                "generation_kw": round(telemetry.ac_power_kw, 2),
                "ac_power_kw": round(telemetry.ac_power_kw, 2),
                "dc_power_kw": round(telemetry.dc_power_kw, 2),
                "solar_irradiance_w_m2": round(telemetry.solar_irradiance_w_m2, 1),
                "irradiance_w_m2": round(telemetry.solar_irradiance_w_m2, 1),
                "solar_panel_temperature_c": round(telemetry.solar_panel_temperature_c, 1),
                "cell_temperature_c": round(telemetry.solar_panel_temperature_c, 1),
                "water_temperature_c": round(telemetry.water_temperature_c, 1),
                "ambient_temperature_c": round(telemetry.ambient_temperature_c, 1),
                "wind_speed_m_s": round(telemetry.wind_speed_m_s, 2),
                "cooling_offset_c": round(telemetry.cooling_offset_c, 2),
                "is_running": telemetry.is_running,
                "status": "HEALTHY" if total_faults == 0 else "FAULT",
                "active_faults_count": total_faults,
                "heartbeat_seq": self.step_index,
            }
            self.mqtt_publisher.publish_json("floattwin/farm01/telemetry", scada_msg, qos=0)

        except Exception as e:
            logger.debug(f"Error publishing simulation frame over MQTT: {e}")

    def _persist_telemetry(self, telemetry: SimulationTelemetryModel):
        """Writes real-time simulation observations into InfluxDB and local SQLite."""
        try:
            t_dict = telemetry.model_dump()
            faults = telemetry.active_faults or {}
            pf = faults.get("panel_failure", {})
            ps = faults.get("partial_shading", {})
            inv_fault = faults.get("inverter_failure", {})

            # 1. Environmental
            self.db_client.write_environmental(t_dict)
            # 2. Electrical
            self.db_client.write_electrical(t_dict)
            # 3. Panel Data
            self.db_client.write_panel_data({
                "farm_id": "FLOATTWIN_001",
                "timestamp": telemetry.timestamp,
                "total_panels": telemetry.total_panels,
                "working_panels_count": telemetry.total_panels - pf.get("failed_count", 0),
                "failed_panels_count": pf.get("failed_count", 0),
                "shaded_panels_count": ps.get("shaded_count", 0),
                "effective_capacity_ratio": (telemetry.total_panels - pf.get("failed_count", 0)) / telemetry.total_panels,
            })
            # 4. Platform Data
            for p in telemetry.platform_sections:
                p_dict = dict(p)
                p_dict["farm_id"] = "FLOATTWIN_001"
                p_dict["timestamp"] = telemetry.timestamp
                self.db_client.write_platform_data(p_dict)
            # 5. Inverter Data
            self.db_client.write_inverter_data({
                "farm_id": "FLOATTWIN_001",
                "inverter_id": "INV_001",
                "timestamp": telemetry.timestamp,
                "rated_capacity_kw": 100.0,
                "dc_input_power_kw": telemetry.dc_power_kw,
                "ac_output_power_kw": telemetry.ac_power_kw,
                "efficiency": telemetry.inverter_efficiency_pct / 100.0,
                "is_clipping": telemetry.is_clipping,
                "is_tripped": inv_fault.get("is_tripped", False),
            })
            # 6. Fault Events
            total_faults = pf.get("failed_count", 0) + ps.get("shaded_count", 0) + (1 if inv_fault.get("is_tripped") else 0)
            if total_faults > 0:
                self.db_client.write_fault_event({
                    "farm_id": "FLOATTWIN_001",
                    "event_id": f"FLT_{int(time.time() * 1000) % 1000000}",
                    "timestamp": telemetry.timestamp,
                    "event_type": "active_faults",
                    "severity": "CRITICAL" if inv_fault.get("is_tripped") or pf.get("failed_count", 0) > 20 else "WARNING",
                    "affected_component": "ARRAY",
                    "details": faults,
                    "is_active": True,
                })
            # 7. System Health
            self.db_client.write_system_health({
                "farm_id": "FLOATTWIN_001",
                "timestamp": telemetry.timestamp,
                "simulation_status": "RUNNING" if telemetry.is_running else "STOPPED",
                "installed_capacity_kw": telemetry.installed_capacity_kw,
                "total_panels": telemetry.total_panels,
                "uptime_seconds": telemetry.elapsed_seconds,
                "active_faults_count": total_faults,
            })
            # 8. Twin State
            self.db_client.write_twin_state({
                "farm_id": "FLOATTWIN_001",
                "timestamp": telemetry.timestamp,
                "twin_status": "ONLINE" if telemetry.is_running else "STANDBY",
                "generation_kw": telemetry.ac_power_kw,
                "irradiance": telemetry.solar_irradiance_w_m2,
                "cell_temp": telemetry.solar_panel_temperature_c,
                "water_temp": telemetry.water_temperature_c,
                "active_alerts": total_faults,
                "sync_latency_ms": 1.5,
            })
        except Exception as e:
            logger.debug(f"Error persisting simulation frame: {e}")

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
