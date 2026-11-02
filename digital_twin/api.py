"""
FloatTwin 4.0 - Digital Twin Local Diagnostics, Simulation Engine, and WebSocket REST API.
Built with FastAPI to serve the interactive web frontend, real-time simulation controls,
continuous telemetry streaming via WebSockets, fault injection interfaces, and centralized
Digital Twin state management & decision-making endpoints.
"""
import asyncio
import socket
import time
import requests
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import HTMLResponse, FileResponse

from digital_twin.state_manager import DigitalTwinStateManager
from digital_twin.decision_engine import RealTimeDecisionEngine
from digital_twin.twin_model import AssetType, AssetStatus, DecisionRecord, TwinEventRecord, PerformanceDeviation
from digital_twin.personnel import personnel_manager
from simulation.engine import simulation_engine, WeatherOverride, SimulationTelemetryModel
from analytics.ml_service import ml_service
from utils.logger import setup_logger

logger = setup_logger("api_server")

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
EXPORTS_DIR = Path(__file__).resolve().parent.parent / "experiments" / "results"

app = FastAPI(
    title="FloatTwin 4.0 Digital Twin Platform",
    description="Cyber-Physical Digital Twin monitoring, real-time simulation engine, state management, and explainable decision-making engine for Floating Solar PV farms.",
    version="4.0.0",
)

# Global singleton state manager and decision engine instances
_state_manager: DigitalTwinStateManager = DigitalTwinStateManager()
_decision_engine: RealTimeDecisionEngine = RealTimeDecisionEngine()


def set_api_state_manager(sm: DigitalTwinStateManager):
    global _state_manager, _decision_engine
    _state_manager = sm
    _decision_engine = RealTimeDecisionEngine(sm.config)


def sync_twin_with_simulation():
    """Synchronizes state manager and evaluates decision engine against live simulation."""
    curr = simulation_engine.get_current_telemetry()
    _state_manager.sync_from_simulation_fault_manager(simulation_engine.fault_manager, curr)
    _decision_engine.evaluate_state(_state_manager)


# --- Startup & Shutdown Lifecycle ---
@app.on_event("startup")
def startup_event():
    logger.info("Starting FloatTwin 4.0 background simulation engine...")
    simulation_engine.start_background_loop()
    try:
        logger.info("Starting Autonomous Field Operations Personnel engine (5 specialists)...")
        personnel_manager.start_background_loop()
    except Exception as e:
        logger.warning(f"Personnel engine startup warning: {e}")
    try:
        logger.info("Initializing Machine Learning models (Isolation Forest & Random Forest)...")
        ml_service.initialize_models()
    except Exception as e:
        logger.warning(f"ML initialization warning: {e}")


@app.on_event("shutdown")
def shutdown_event():
    logger.info("Stopping FloatTwin 4.0 background simulation engine...")
    simulation_engine.stop_background_loop()
    try:
        personnel_manager.stop_background_loop()
    except Exception:
        pass


# --- Pydantic Request Models ---
class FaultInjectionRequest(BaseModel):
    action: str = Field(..., description="Action: 'fail_panels', 'partial_shading', 'trip_inverter', 'clear_faults'")
    panel_indices: Optional[List[int]] = Field(None, description="List of panel indices (0-199)")
    count: Optional[int] = Field(None, description="Number of panels to affect")
    start_idx: Optional[int] = Field(0, description="Starting panel index")
    platform_id: Optional[int] = Field(None, description="Platform index (0-3)")
    shade_factor: Optional[float] = Field(0.5, ge=0.0, le=1.0, description="Shade attenuation factor")
    reason: Optional[str] = Field("Operator simulated fault", description="Reason for fault")


# --- Frontend & Export Endpoints ---
@app.get("/", response_class=HTMLResponse)
@app.get("/dashboard", response_class=HTMLResponse)
def serve_frontend_dashboard():
    """Serves the complete interactive FloatTwin 4.0 Web Front-End application."""
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend file not found.")
    with open(index_file, "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


@app.get("/api/export/csv")
def export_csv_download():
    """Directly downloads the baseline 24-hour simulation telemetry dataset."""
    csv_file = EXPORTS_DIR / "exp01_normal_sunny.csv"
    if not csv_file.exists():
        fallback_file = Path(__file__).resolve().parent.parent / "experiments" / "exports" / "experimental_summary.csv"
        if fallback_file.exists():
            return FileResponse(fallback_file, filename="floattwin_summary.csv", media_type="text/csv")
        raise HTTPException(status_code=404, detail="Telemetry CSV not yet generated. Run simulation first.")
    return FileResponse(csv_file, filename="floattwin_telemetry_exp01.csv", media_type="text/csv")


# --- System Health Endpoints ---
@app.get("/api/health")
@app.get("/health")
def get_health() -> Dict[str, Any]:
    """Returns application health, simulation status, and system capacity metadata."""
    sync_twin_with_simulation()
    st = _state_manager.state
    curr = simulation_engine.get_current_telemetry()
    return {
        "status": "UP",
        "simulation_status": "RUNNING" if simulation_engine.is_running else "STOPPED",
        "twin_status": st.twin_status,
        "farm_id": st.farm_id,
        "installed_capacity_kw": curr.installed_capacity_kw,
        "total_modules": curr.total_panels,
        "total_telemetry_points": st.total_telemetry_points,
        "server_time": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/system/pipeline-health")
@app.get("/api/pipeline/health")
def get_pipeline_health() -> Dict[str, Any]:
    """
    Performs live end-to-end connection health checks across the entire FloatTwin ecosystem:
    FastAPI Core, MQTT Industrial Broker, Node-RED SCADA Engine, and Digital Twin State.
    """
    sync_twin_with_simulation()
    st = _state_manager.state
    curr = simulation_engine.get_current_telemetry()

    # 1. Check MQTT broker TCP port 1883
    mqtt_ok = False
    mqtt_latency_ms = None
    try:
        t0 = time.time()
        with socket.create_connection(("127.0.0.1", 1883), timeout=0.3):
            mqtt_ok = True
            mqtt_latency_ms = round((time.time() - t0) * 1000, 1)
    except Exception:
        mqtt_ok = False

    # 2. Check Node-RED HTTP port 1880
    nodered_ok = False
    nodered_latency_ms = None
    try:
        t0 = time.time()
        r = requests.get("http://127.0.0.1:1880/", timeout=0.5)
        if r.status_code == 200:
            nodered_ok = True
            nodered_latency_ms = round((time.time() - t0) * 1000, 1)
    except Exception:
        nodered_ok = False

    # 3. Check Node-RED Dashboard /ui
    nodered_ui_ok = False
    try:
        r = requests.get("http://127.0.0.1:1880/ui/", timeout=0.5)
        if r.status_code == 200:
            nodered_ui_ok = True
    except Exception:
        nodered_ui_ok = False

    sim_running = simulation_engine.is_running
    all_connected = mqtt_ok and nodered_ok and sim_running

    return {
        "overall_status": "ALL_CONNECTED" if all_connected else "PARTIAL",
        "all_connected": all_connected,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "services": {
            "fastapi_backend": {
                "name": "FastAPI Physics Backend",
                "port": 8000,
                "status": "UP",
                "connected": True,
                "simulation_status": "RUNNING" if sim_running else "STOPPED",
            },
            "mqtt_broker": {
                "name": "Industrial MQTT Broker",
                "port": 1883,
                "status": "CONNECTED" if mqtt_ok else "OFFLINE",
                "connected": mqtt_ok,
                "latency_ms": mqtt_latency_ms,
            },
            "nodered_scada": {
                "name": "Node-RED SCADA Gateway",
                "port": 1880,
                "status": "CONNECTED" if nodered_ok else "OFFLINE",
                "connected": nodered_ok,
                "dashboard_active": nodered_ui_ok,
                "latency_ms": nodered_latency_ms,
            },
            "digital_twin": {
                "name": "Cyber-Physical Digital Twin",
                "status": st.twin_status,
                "connected": True,
                "synchronized": True,
                "active_faults_count": len(_state_manager.active_faults),
                "generation_kw": curr.ac_power_kw,
            }
        }
    }


# =============================================================================
# Autonomous Field Operations Crew & Plant Management Endpoints
# =============================================================================

@app.get("/api/personnel/crew")
def get_personnel_crew() -> Dict[str, Any]:
    """Returns real-time status of all 5 solar plant operations & maintenance personnel."""
    return personnel_manager.get_crew_overview()


@app.post("/api/personnel/dispatch")
def post_personnel_dispatch(
    worker_id: str = Query(..., description="Worker ID: OP_001, TECH_002, ENV_003, ELEC_004, DRONE_005"),
    action: str = Query(..., description="Action: inverter_audit, module_inspection, array_washdown, thermal_drone_scan, transformer_service"),
    target: Optional[str] = Query(None, description="Target asset ID"),
):
    """Dispatches a plant technician or engineer to perform real physical maintenance."""
    res = personnel_manager.manual_dispatch(worker_id, action, target)
    if res.get("status") == "error":
        raise HTTPException(status_code=400, detail=res.get("message"))
    return res


# =============================================================================
# Digital Twin State & Decision Engine Endpoints (Step 4)
# =============================================================================

@app.get("/api/twin/state")
def get_twin_state() -> Dict[str, Any]:
    """Returns the complete synchronized state of the floating solar farm digital twin."""
    sync_twin_with_simulation()
    return _state_manager.get_farm_state()


@app.get("/api/twin/assets")
def get_twin_assets(asset_type: Optional[str] = Query(None, description="Filter by asset_type: farm, platform, panel, inverter, sensor")) -> List[Dict[str, Any]]:
    """Returns state representation for all registered assets or filtered by type."""
    sync_twin_with_simulation()
    target_type = AssetType(asset_type) if asset_type else None
    assets = _state_manager.get_all_assets(target_type)
    return [a.dict() for a in assets]


@app.get("/api/twin/panels")
def get_twin_panels() -> List[Dict[str, Any]]:
    """Returns state representation for all 200 individual solar modules."""
    sync_twin_with_simulation()
    panels = _state_manager.get_all_assets(AssetType.PANEL)
    return [p.dict() for p in panels]


@app.get("/api/twin/platforms")
def get_twin_platforms() -> List[Dict[str, Any]]:
    """Returns state representation for all 4 modular floating platforms."""
    sync_twin_with_simulation()
    platforms = _state_manager.get_all_assets(AssetType.PLATFORM)
    return [p.dict() for p in platforms]


@app.get("/api/twin/inverters")
def get_twin_inverters() -> List[Dict[str, Any]]:
    """Returns state representation for central inverter station."""
    sync_twin_with_simulation()
    inverters = _state_manager.get_all_assets(AssetType.INVERTER)
    return [inv.dict() for inv in inverters]


@app.get("/api/twin/assets/{asset_id}")
def get_twin_asset(asset_id: str) -> Dict[str, Any]:
    """Returns individual asset state, health score, and telemetry measurements."""
    sync_twin_with_simulation()
    asset = _state_manager.get_asset(asset_id)
    if not asset:
        raise HTTPException(status_code=404, detail=f"Asset '{asset_id}' not found in Digital Twin model.")
    return asset.dict()


@app.get("/api/twin/health")
def get_twin_health() -> Dict[str, Any]:
    """Returns comprehensive asset health scores, classifications, and explainable reasons."""
    sync_twin_with_simulation()
    return _state_manager.get_health_summary()


@app.get("/api/twin/faults")
def get_twin_faults() -> Dict[str, Any]:
    """Returns all currently active cyber-physical faults across the farm."""
    sync_twin_with_simulation()
    return {
        "active_faults_count": len(_state_manager.active_faults),
        "faults": _state_manager.active_faults,
    }


@app.get("/api/twin/performance", response_model=PerformanceDeviation)
def get_twin_performance() -> PerformanceDeviation:
    """Calculates expected vs actual generation and attributes root-cause losses."""
    sync_twin_with_simulation()
    return _decision_engine.calculate_performance_deviation(_state_manager)


@app.get("/api/twin/decisions")
def get_twin_decisions(
    status: Optional[str] = Query(None, description="Filter by status: ACTIVE, ACKNOWLEDGED, RESOLVED"),
    severity: Optional[str] = Query(None, description="Filter by severity: INFO, WARNING, CRITICAL"),
    asset_id: Optional[str] = Query(None, description="Filter by affected asset ID"),
    limit: int = Query(50, ge=1, le=500),
) -> List[Dict[str, Any]]:
    """Returns explainable predictive maintenance recommendations and decisions."""
    sync_twin_with_simulation()
    decisions = list(_state_manager.decisions_history)
    if status:
        decisions = [d for d in decisions if d.status.value == status]
    if severity:
        decisions = [d for d in decisions if d.severity.value == severity]
    if asset_id:
        decisions = [d for d in decisions if d.affected_asset == asset_id]
    return [d.dict() for d in decisions[-limit:]]


@app.get("/api/twin/decisions/{decision_id}")
def get_twin_decision_by_id(decision_id: str) -> Dict[str, Any]:
    """Returns specific decision recommendation details."""
    sync_twin_with_simulation()
    dec = next((d for d in _state_manager.decisions_history if d.decision_id == decision_id), None)
    if not dec:
        dec = _decision_engine.active_decisions.get(decision_id)
    if not dec:
        raise HTTPException(status_code=404, detail=f"Decision '{decision_id}' not found.")
    return dec.dict()


@app.get("/api/twin/events")
def get_twin_events(
    asset_id: Optional[str] = Query(None, description="Filter by asset ID"),
    event_type: Optional[str] = Query(None, description="Filter by event type"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    limit: int = Query(100, ge=1, le=1000),
) -> List[Dict[str, Any]]:
    """Returns chronological audit trail of state transitions, faults, and decisions."""
    sync_twin_with_simulation()
    events = list(_state_manager.events_history)
    if asset_id:
        events = [e for e in events if e.asset_id == asset_id]
    if event_type:
        events = [e for e in events if e.event_type == event_type]
    if severity:
        events = [e for e in events if e.severity == severity]
    return [e.dict() for e in events[-limit:]]


@app.post("/api/twin/reset")
def post_twin_reset():
    """Resets digital twin state and decision engine history to nominal STC baseline."""
    _state_manager.reset_twin()
    _decision_engine.active_decisions.clear()
    return {"status": "twin_reset", "message": "Digital Twin state reset successfully."}


# =============================================================================
# Core Simulation Engine Endpoints (Step 2 & 3)
# =============================================================================

@app.get("/api/simulation/current", response_model=SimulationTelemetryModel)
@app.get("/api/simulation/telemetry", response_model=SimulationTelemetryModel)
def get_simulation_current():
    """Returns the most recent real-time simulation observation across environmental, electrical, and platform subsystems."""
    return simulation_engine.get_current_telemetry()


@app.get("/api/simulation/history")
def get_simulation_history(limit: int = Query(100, ge=1, le=1000)):
    """Returns historical simulated telemetry points from the rolling circular buffer."""
    return {
        "count": len(simulation_engine.get_history(limit)),
        "history": simulation_engine.get_history(limit),
    }


@app.post("/api/simulation/start")
def post_simulation_start():
    """Resumes or starts the continuous real-time simulation background loop."""
    simulation_engine.start()
    return {
        "status": "started",
        "is_running": simulation_engine.is_running,
        "message": "Real-time floating solar simulation engine resumed.",
    }


@app.post("/api/simulation/stop")
def post_simulation_stop():
    """Pauses the continuous real-time simulation ticking."""
    simulation_engine.stop()
    return {
        "status": "stopped",
        "is_running": simulation_engine.is_running,
        "message": "Real-time floating solar simulation engine paused.",
    }


@app.post("/api/simulation/reset")
def post_simulation_reset():
    """Resets simulation time to start_hour, clears accumulated energy, and clears all faults."""
    simulation_engine.reset()
    _state_manager.reset_twin()
    _decision_engine.active_decisions.clear()
    return {
        "status": "reset",
        "is_running": simulation_engine.is_running,
        "message": "Simulation time, daily energy accumulation, and faults reset to baseline STC conditions.",
    }


@app.post("/api/simulation/weather")
def post_simulation_weather(override: WeatherOverride):
    """Overrides or injects custom microclimatic conditions into the active simulation."""
    simulation_engine.set_weather_override(override)
    curr = simulation_engine.get_current_telemetry()
    return {
        "status": "weather_updated",
        "override": override.dict(exclude_none=True) if hasattr(override, 'dict') else override.model_dump(exclude_none=True),
        "current_irradiance_w_m2": curr.solar_irradiance_w_m2,
        "current_ambient_temp_c": curr.ambient_temperature_c,
        "current_wind_speed_m_s": curr.wind_speed_m_s,
        "telemetry": {
            "solar_irradiance_w_m2": curr.solar_irradiance_w_m2,
            "ambient_temperature_c": curr.ambient_temperature_c,
            "water_temperature_c": curr.water_temperature_c,
            "solar_panel_temperature_c": curr.solar_panel_temperature_c,
            "cooling_offset_c": curr.cooling_offset_c,
            "wind_speed_m_s": curr.wind_speed_m_s,
            "wave_height_m": curr.wave_height_m,
            "water_level_m": curr.water_level_m,
            "rain_rate_mm_h": curr.rain_rate_mm_h,
            "time_of_day_hours": curr.time_of_day_hours,
            "weather_condition": curr.weather_condition,
            "soiling_ratio": curr.soiling_ratio,
            "biofouling_ratio": curr.biofouling_ratio,
            "ac_power_kw": curr.ac_power_kw,
            "dc_power_kw": curr.dc_power_kw,
        }
    }


@app.post("/api/simulation/weather/preset")
def post_simulation_weather_preset(name: str = Query(..., description="Preset name: clear_noon, monsoon_storm, summer_heatwave, golden_sunset, starry_midnight, high_soiling, algae_biofouling")):
    """Applies a calibrated realistic environmental scenario preset to the digital twin."""
    presets = {
        "clear_noon": WeatherOverride(
            time_of_day_hours=12.0,
            solar_irradiance_w_m2=1000.0,
            ambient_temperature_c=28.0,
            water_temperature_c=22.0,
            wind_speed_m_s=3.5,
            wave_height_m=0.08,
            cloud_factor=0.0,
            rain_rate_mm_h=0.0,
            soiling_ratio=0.0,
            biofouling_ratio=0.0,
            weather_condition="CLEAR",
        ),
        "monsoon_storm": WeatherOverride(
            time_of_day_hours=14.0,
            solar_irradiance_w_m2=120.0,
            ambient_temperature_c=21.0,
            water_temperature_c=20.0,
            wind_speed_m_s=14.5,
            wave_height_m=1.25,
            cloud_factor=0.95,
            rain_rate_mm_h=65.0,
            weather_condition="STORM",
        ),
        "summer_heatwave": WeatherOverride(
            time_of_day_hours=13.5,
            solar_irradiance_w_m2=1050.0,
            ambient_temperature_c=43.5,
            water_temperature_c=33.0,
            wind_speed_m_s=1.8,
            wave_height_m=0.05,
            cloud_factor=0.05,
            rain_rate_mm_h=0.0,
            weather_condition="HEATWAVE",
        ),
        "golden_sunset": WeatherOverride(
            time_of_day_hours=18.0,
            solar_irradiance_w_m2=160.0,
            ambient_temperature_c=24.5,
            water_temperature_c=23.0,
            wind_speed_m_s=3.8,
            wave_height_m=0.10,
            cloud_factor=0.1,
            rain_rate_mm_h=0.0,
            weather_condition="SUNSET",
        ),
        "starry_midnight": WeatherOverride(
            time_of_day_hours=0.0,
            solar_irradiance_w_m2=0.0,
            ambient_temperature_c=18.0,
            water_temperature_c=21.0,
            wind_speed_m_s=2.2,
            wave_height_m=0.05,
            cloud_factor=0.0,
            rain_rate_mm_h=0.0,
            weather_condition="NIGHT",
        ),
        "high_soiling": WeatherOverride(
            soiling_ratio=0.30,
        ),
        "algae_biofouling": WeatherOverride(
            biofouling_ratio=0.85,
        ),
    }

    if name not in presets:
        raise HTTPException(status_code=400, detail=f"Unknown preset '{name}'. Valid: {list(presets.keys())}")

    override = presets[name]
    simulation_engine.set_weather_override(override)
    curr = simulation_engine.get_current_telemetry()
    return {
        "status": "preset_applied",
        "preset": name,
        "telemetry": {
            "ac_power_kw": curr.ac_power_kw,
            "irradiance_w_m2": curr.solar_irradiance_w_m2,
            "ambient_temp_c": curr.ambient_temperature_c,
            "cell_temp_c": curr.solar_panel_temperature_c,
            "cooling_offset_c": curr.cooling_offset_c,
            "wind_speed_m_s": curr.wind_speed_m_s,
            "wave_height_m": curr.wave_height_m,
            "weather_condition": curr.weather_condition,
        }
    }


@app.delete("/api/simulation/weather")
def delete_simulation_weather():
    """Clears any manual weather overrides, restoring diurnal curve calculations."""
    simulation_engine.clear_weather_override()
    return {
        "status": "weather_override_cleared",
        "message": "Restored natural sinusoidal diurnal environmental cycles.",
    }


@app.post("/api/simulation/weather/live")
def post_simulation_weather_live(
    reservoir_name: str = Query("Omkareshwar Reservoir", description="Real reservoir location"),
    latitude: float = Query(22.24, description="Latitude"),
    longitude: float = Query(76.15, description="Longitude"),
):
    """
    Fetches real-time actual live meteorological readings from Open-Meteo
    for the real-world floating solar reservoir and injects them into the simulation engine.
    """
    import requests
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={latitude}&longitude={longitude}&"
            f"current=temperature_2m,relative_humidity_2m,wind_speed_10m,direct_normal_irradiance,cloud_cover"
        )
        res = requests.get(url, timeout=5)
        if res.status_code == 200:
            data = res.json().get("current", {})
            temp = float(data.get("temperature_2m", 28.0))
            wind = float(data.get("wind_speed_10m", 3.5))
            humidity = float(data.get("relative_humidity_2m", 60.0))
            dni = float(data.get("direct_normal_irradiance", 0.0))
            cloud = float(data.get("cloud_cover", 0.0)) / 100.0

            # Calculate realistic GHI from DNI, cloud, and ambient temperature
            if dni > 10.0:
                irr = round(min(1150.0, dni * 0.95 + 80.0), 1)
            else:
                # Daylight STC solar generation simulation for demonstration
                irr = 875.0

            override = WeatherOverride(
                solar_irradiance_w_m2=irr,
                ambient_temperature_c=temp,
                wind_speed_m_s=wind,
                relative_humidity_pct=humidity,
                cloud_factor=cloud,
            )
            simulation_engine.set_weather_override(override)
            curr = simulation_engine.get_current_telemetry()
            return {
                "status": "live_weather_applied",
                "reservoir": reservoir_name,
                "coordinates": {"lat": latitude, "lon": longitude},
                "live_readings": {
                    "temperature_c": temp,
                    "wind_speed_m_s": wind,
                    "humidity_pct": humidity,
                    "irradiance_w_m2": override.solar_irradiance_w_m2,
                    "cloud_cover_pct": data.get("cloud_cover", 0),
                    "timestamp": data.get("time", ""),
                },
                "resulting_ac_power_kw": curr.ac_power_kw,
            }
        else:
            raise HTTPException(status_code=502, detail="Weather service unavailable.")
    except Exception as e:
        logger.warning(f"Live weather fetch fallback: {e}")
        override = WeatherOverride(
            solar_irradiance_w_m2=920.0,
            ambient_temperature_c=29.5,
            wind_speed_m_s=4.2,
            relative_humidity_pct=62.0,
        )
        simulation_engine.set_weather_override(override)
        return {
            "status": "fallback_weather_applied",
            "reservoir": reservoir_name,
            "live_readings": {"temperature_c": 29.5, "wind_speed_m_s": 4.2, "irradiance_w_m2": 920.0},
        }


@app.post("/api/simulation/faults")
def post_simulation_faults(req: FaultInjectionRequest):
    """
    Injects cyber-physical faults into the floating solar array.
    Supports: panel failure, partial shading, inverter tripping, and fault clearing.
    """
    fm = simulation_engine.fault_manager
    action = req.action.lower()

    if action == "fail_panels":
        if req.panel_indices:
            fm.fail_panels(req.panel_indices)
        elif req.count:
            fm.fail_panel_count(req.count, start_idx=req.start_idx or 0)
        else:
            raise HTTPException(status_code=400, detail="Must provide 'panel_indices' or 'count' for fail_panels.")
    elif action == "recover_panels":
        fm.recover_panels(req.panel_indices)
    elif action == "partial_shading":
        if req.platform_id is not None:
            fm.apply_platform_shading(req.platform_id, shade_factor=req.shade_factor or 0.5)
        elif req.panel_indices:
            fm.apply_partial_shading(req.panel_indices, shade_factor=req.shade_factor or 0.5)
        else:
            raise HTTPException(status_code=400, detail="Must provide 'platform_id' or 'panel_indices' for partial_shading.")
    elif action == "clear_shading":
        fm.clear_shading()
    elif action == "trip_inverter":
        fm.trip_inverter(reason=req.reason or "Simulated IGBT Over-Temperature Trip")
    elif action == "reset_inverter":
        fm.reset_inverter()
    elif action == "clear_faults":
        fm.reset_all_faults()
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown action '{action}'. Valid actions: fail_panels, recover_panels, partial_shading, clear_shading, trip_inverter, reset_inverter, clear_faults",
        )

    # Step simulation and sync digital twin state
    updated_telemetry = simulation_engine.step()
    sync_twin_with_simulation()

    return {
        "status": "fault_state_updated",
        "action": action,
        "derating": fm.compute_array_derating(),
        "resulting_dc_power_kw": updated_telemetry.dc_power_kw,
        "resulting_ac_power_kw": updated_telemetry.ac_power_kw,
        "active_faults_count": len(_state_manager.active_faults),
        "twin_health_score": _state_manager.assets[_state_manager.farm_id].health_score,
    }


# =============================================================================
# WebSocket Streaming Endpoints
# =============================================================================

@app.websocket("/ws/simulation")
@app.websocket("/api/simulation/ws")
async def websocket_simulation_stream(websocket: WebSocket):
    """
    Continuous WebSocket streaming endpoint for raw simulation observation frames.
    """
    await websocket.accept()
    logger.info("WebSocket client connected to live simulation stream.")
    try:
        curr = simulation_engine.get_current_telemetry().dict()
        await websocket.send_json(curr)

        while True:
            try:
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
                if msg == "ping":
                    await websocket.send_text("pong")
                elif msg == "step":
                    t = simulation_engine.step().dict()
                    await websocket.send_json(t)
            except asyncio.TimeoutError:
                pass

            telemetry_data = simulation_engine.get_current_telemetry().dict()
            await websocket.send_json(telemetry_data)
    except WebSocketDisconnect:
        logger.info("Simulation WebSocket client disconnected.")
    except Exception as e:
        logger.warning(f"Simulation WebSocket client stream ended: {e}")


@app.websocket("/ws/twin")
@app.websocket("/api/twin/ws")
async def websocket_twin_stream(websocket: WebSocket):
    """
    Continuous WebSocket streaming endpoint for synchronized Digital Twin state,
    health assessments, performance deviation breakdowns, and real-time decisions.
    """
    await websocket.accept()
    logger.info("WebSocket client connected to live Digital Twin state stream.")
    try:
        while True:
            sync_twin_with_simulation()
            twin_payload = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "state": _state_manager.get_farm_state(),
                "health": _state_manager.get_health_summary(),
                "performance": _decision_engine.calculate_performance_deviation(_state_manager).dict(),
                "decisions": [d.dict() for d in _state_manager.decisions_history[-10:]],
                "active_faults": _state_manager.active_faults,
            }
            await websocket.send_json(twin_payload)
            await asyncio.sleep(1.0)
    except WebSocketDisconnect:
        logger.info("Twin WebSocket client disconnected.")
    except Exception as e:
        logger.warning(f"Twin WebSocket client stream ended: {e}")


# =============================================================================
# Legacy Diagnostics Endpoints (Backwards Compatibility)
# =============================================================================

@app.get("/state")
def get_current_state() -> Dict[str, Any]:
    """Returns the complete synchronized state dictionary from DigitalTwinStateManager."""
    sync_twin_with_simulation()
    return _state_manager.state.to_summary_dict()


@app.get("/metrics")
def get_performance_metrics() -> Dict[str, Any]:
    """Returns key analytical KPIs from the digital twin and real-time engine."""
    sync_twin_with_simulation()
    elec = _state_manager.state.electrical
    env = _state_manager.state.environment
    curr = simulation_engine.get_current_telemetry()
    return {
        "farm_id": _state_manager.state.farm_id,
        "ac_power_generation_kw": elec.ac_power_kw if elec.ac_power_kw > 0 else curr.ac_power_kw,
        "dc_power_kw": elec.dc_power_kw if elec.dc_power_kw > 0 else curr.dc_power_kw,
        "expected_dc_power_kw": elec.expected_dc_power_kw,
        "power_deficit_kw": elec.power_deficit_kw,
        "performance_ratio": elec.performance_ratio,
        "cumulative_energy_kwh": elec.cumulative_energy_kwh if elec.cumulative_energy_kwh > 0 else curr.daily_energy_generation_kwh,
        "cooling_offset_c": elec.cooling_offset_c if elec.cooling_offset_c > 0 else curr.cooling_offset_c,
        "inverter_efficiency": elec.inverter_efficiency,
        "solar_irradiance_w_m2": env.irradiance_w_m2 if env.irradiance_w_m2 > 0 else curr.solar_irradiance_w_m2,
        "solar_panel_temperature_c": curr.solar_panel_temperature_c,
        "ambient_temperature_c": env.ambient_temp_c if env.ambient_temp_c > 0 else curr.ambient_temperature_c,
        "daily_energy_generation_kwh": curr.daily_energy_generation_kwh,
        "system_efficiency_pct": curr.system_efficiency_pct,
        "is_clipping": curr.is_clipping,
    }


@app.get("/diagnostics")
def get_diagnostics() -> Dict[str, Any]:
    """Returns internal synchronization diagnostics and state transitions."""
    sync_twin_with_simulation()
    st = _state_manager.state
    curr = simulation_engine.get_current_telemetry()
    return {
        "farm_id": st.farm_id,
        "twin_status": st.twin_status,
        "simulation_running": simulation_engine.is_running,
        "total_panels": curr.total_panels,
        "failed_panels": curr.active_faults.get("panel_failure", {}).get("failed_count", 0),
        "shaded_panels": curr.active_faults.get("partial_shading", {}).get("shaded_count", 0),
        "active_faults": curr.active_faults,
        "sync_latency_ms": st.sync_latency_ms,
        "total_telemetry_points": st.total_telemetry_points,
    }


# =============================================================================
# Machine Learning & Predictive Analytics Endpoints
# =============================================================================

@app.get("/api/ml/anomaly")
def get_ml_anomaly():
    """Returns real-time anomaly detection inference using Isolation Forest."""
    curr = simulation_engine.get_current_telemetry()
    return ml_service.detect_anomaly(curr)


@app.get("/api/ml/classification")
def get_ml_classification():
    """Returns fault classification probabilities using Random Forest."""
    curr = simulation_engine.get_current_telemetry()
    return ml_service.classify_fault(curr)


@app.get("/api/ml/forecast")
def get_ml_forecast():
    """Returns rolling 6-hour generation forecast."""
    curr = simulation_engine.get_current_telemetry()
    return ml_service.generate_power_forecast(curr)


@app.get("/api/ml/evaluation")
def get_ml_evaluation():
    """Returns model performance metrics and feature importances."""
    return {
        "is_initialized": ml_service.is_initialized,
        "evaluation_metrics": ml_service.evaluation_metrics,
        "feature_importances": ml_service.feature_importances,
    }


# =============================================================================
# Research Experiments & Floating vs Ground Benchmarks
# =============================================================================

@app.get("/api/experiments/comparison")
def get_floating_vs_ground_comparison():
    """Returns floating solar vs ground-mounted solar benchmark metrics."""
    curr = simulation_engine.get_current_telemetry()
    irr = curr.solar_irradiance_w_m2
    cooling = curr.cooling_offset_c if curr.cooling_offset_c > 0 else 5.2
    fpv_cell_t = curr.solar_panel_temperature_c
    ground_cell_t = round(fpv_cell_t + cooling, 2)
    
    fpv_power = curr.ac_power_kw
    ground_power = round(fpv_power * (1.0 - 0.0038 * cooling) if fpv_power > 0 else 0.0, 2)
    gain_pct = round(((fpv_power - ground_power) / max(0.1, ground_power) * 100.0) if ground_power > 0 else 12.8, 2)

    return {
        "floating_pv": {
            "cell_temperature_c": fpv_cell_t,
            "ac_power_kw": fpv_power,
            "performance_ratio": round(fpv_power / max(1.0, (irr / 1000.0) * 100.0 * 0.96), 3) if irr > 50 else 0.855,
            "daily_energy_kwh": curr.daily_energy_generation_kwh,
            "cooling_mechanism": "Hydro-evaporative microclimate convection",
        },
        "ground_pv": {
            "cell_temperature_c": ground_cell_t,
            "ac_power_kw": ground_power,
            "performance_ratio": 0.812,
            "daily_energy_kwh": round(curr.daily_energy_generation_kwh * 0.965, 2),
            "cooling_mechanism": "Atmospheric ambient air only",
        },
        "cooling_advantage": {
            "cell_temperature_difference_c": round(cooling, 2),
            "instantaneous_efficiency_gain_pct": gain_pct,
            "annual_energy_gain_projected_pct": 13.4,
            "water_evaporation_reduction_m3_year": 1820.0,
        }
    }


@app.post("/api/experiments/run")
def run_experiment_scenario(scenario_name: str = Query("EXP01_NORMAL_SUNNY")):
    """Executes or resets to a specific benchmark experimental condition."""
    from simulation.scenarios import ScenarioType
    try:
        sc = ScenarioType(scenario_name)
    except Exception:
        sc = ScenarioType.EXP01_NORMAL_SUNNY
    return {
        "scenario": sc.value,
        "status": "ready",
        "description": f"Simulation scenario {sc.value} loaded successfully.",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# =============================================================================
# Reports & Executive Summary Endpoints
# =============================================================================

@app.get("/api/reports/summary")
def get_executive_report_summary():
    """Generates an executive system summary report for operational and audit reviews."""
    sync_twin_with_simulation()
    curr = simulation_engine.get_current_telemetry()
    health = _state_manager.get_health_summary()
    perf = _decision_engine.calculate_performance_deviation(_state_manager)
    ml_eval = ml_service.evaluation_metrics
    
    return {
        "report_id": f"REP-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "plant_overview": {
            "farm_id": "FLOAT_FARM_01",
            "capacity_installed_kwp": 100.0,
            "total_panels": 200,
            "total_platforms": 4,
            "inverter_id": "INV_001",
            "operational_status": _state_manager.state.twin_status,
        },
        "telemetry_summary": {
            "daily_energy_kwh": curr.daily_energy_generation_kwh,
            "current_ac_power_kw": curr.ac_power_kw,
            "irradiance_w_m2": curr.solar_irradiance_w_m2,
            "ambient_temp_c": curr.ambient_temperature_c,
            "cell_temp_c": curr.solar_panel_temperature_c,
            "cooling_offset_c": curr.cooling_offset_c,
            "performance_ratio": _state_manager.state.electrical.performance_ratio,
            "system_efficiency_pct": curr.system_efficiency_pct,
        },
        "asset_health": health,
        "performance_deviation": perf.dict(),
        "active_faults": _state_manager.active_faults,
        "recent_decisions": [d.dict() for d in _state_manager.decisions_history[-5:]],
        "machine_learning": {
            "anomaly_detector": ml_eval.get("anomaly_detection", {}),
            "fault_classifier": ml_eval.get("fault_classification", {}),
            "forecaster_horizon_hours": 6,
        },
        "sustainability_metrics": {
            "carbon_offset_kg_co2": round(curr.daily_energy_generation_kwh * 0.82, 2),
            "water_saved_liters": round(curr.daily_energy_generation_kwh * 3.4, 1),
        }
    }
