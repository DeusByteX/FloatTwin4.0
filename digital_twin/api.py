"""
FloatTwin 4.0 - Digital Twin Local Diagnostics, Simulation Engine, and WebSocket REST API.
Built with FastAPI to serve the interactive web frontend, real-time simulation controls,
continuous telemetry streaming via WebSockets, and fault injection interfaces.
"""
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import HTMLResponse, FileResponse

from digital_twin.state_manager import DigitalTwinStateManager
from simulation.engine import simulation_engine, WeatherOverride, SimulationTelemetryModel
from utils.logger import setup_logger

logger = setup_logger("api_server")

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
EXPORTS_DIR = Path(__file__).resolve().parent.parent / "experiments" / "results"

app = FastAPI(
    title="FloatTwin 4.0 Digital Twin Platform",
    description="Cyber-Physical Digital Twin monitoring, real-time simulation engine, and WebSocket interface for Floating Solar PV farms.",
    version="4.0.0",
)

# Global singleton or injected state manager instance
_state_manager: DigitalTwinStateManager = DigitalTwinStateManager()


def set_api_state_manager(sm: DigitalTwinStateManager):
    global _state_manager
    _state_manager = sm


# --- Startup & Shutdown Lifecycle ---
@app.on_event("startup")
def startup_event():
    logger.info("Starting FloatTwin 4.0 background simulation engine...")
    simulation_engine.start_background_loop()


@app.on_event("shutdown")
def shutdown_event():
    logger.info("Stopping FloatTwin 4.0 background simulation engine...")
    simulation_engine.stop_background_loop()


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


# --- Core Simulation Engine Endpoints (Step 2) ---
@app.get("/api/simulation/current", response_model=SimulationTelemetryModel)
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
        "override": override.dict(exclude_none=True),
        "current_irradiance_w_m2": curr.solar_irradiance_w_m2,
        "current_ambient_temp_c": curr.ambient_temperature_c,
        "current_wind_speed_m_s": curr.wind_speed_m_s,
    }


@app.delete("/api/simulation/weather")
def delete_simulation_weather():
    """Clears any manual weather overrides, restoring diurnal curve calculations."""
    simulation_engine.clear_weather_override()
    return {
        "status": "weather_override_cleared",
        "message": "Restored natural sinusoidal diurnal environmental cycles.",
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

    # Immediately step to reflect fault injection
    updated_telemetry = simulation_engine.step()
    return {
        "status": "fault_state_updated",
        "action": action,
        "derating": fm.compute_array_derating(),
        "resulting_dc_power_kw": updated_telemetry.dc_power_kw,
        "resulting_ac_power_kw": updated_telemetry.ac_power_kw,
    }


# --- WebSocket Streaming Endpoint ---
@app.websocket("/ws/simulation")
@app.websocket("/api/simulation/ws")
async def websocket_simulation_stream(websocket: WebSocket):
    """
    Continuous WebSocket streaming endpoint.
    Broadcasts real-time simulation observations to connected web clients every tick.
    """
    await websocket.accept()
    logger.info("WebSocket client connected to live simulation stream.")
    try:
        # Send initial snapshot immediately upon connection
        curr = simulation_engine.get_current_telemetry().dict()
        await websocket.send_json(curr)

        while True:
            try:
                # Wait for optional incoming control message (e.g. ping/heartbeat) with 1s timeout
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
                if msg == "ping":
                    await websocket.send_text("pong")
                elif msg == "step":
                    t = simulation_engine.step().dict()
                    await websocket.send_json(t)
            except asyncio.TimeoutError:
                # Normal 1-second timeout: stream fresh simulation data
                pass

            # Stream current telemetry frame
            telemetry_data = simulation_engine.get_current_telemetry().dict()
            await websocket.send_json(telemetry_data)
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected normally.")
    except Exception as e:
        logger.warning(f"WebSocket client stream ended: {e}")


# --- Legacy Diagnostics Endpoints (Backwards Compatibility) ---
@app.get("/state")
def get_current_state() -> Dict[str, Any]:
    """Returns the complete synchronized state dictionary from DigitalTwinStateManager."""
    return _state_manager.state.to_summary_dict()


@app.get("/metrics")
def get_performance_metrics() -> Dict[str, Any]:
    """Returns key analytical KPIs from the digital twin and real-time engine."""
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
