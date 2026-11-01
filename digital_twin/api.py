"""
FloatTwin 4.0 - Digital Twin Local Diagnostics and Inspection REST API.
Built with FastAPI to expose read-only state endpoints for diagnostics and microservices.
"""
from datetime import datetime, timezone
from typing import Dict, Any
from fastapi import FastAPI
from digital_twin.state_manager import DigitalTwinStateManager

app = FastAPI(
    title="FloatTwin 4.0 Digital Twin Diagnostics API",
    description="Read-only diagnostic interface into the synchronized virtual state of the floating PV farm.",
    version="1.0.0",
)

# Global singleton or injected state manager instance
_state_manager: DigitalTwinStateManager = DigitalTwinStateManager()


def set_api_state_manager(sm: DigitalTwinStateManager):
    global _state_manager
    _state_manager = sm


@app.get("/health")
def get_health() -> Dict[str, Any]:
    """Returns application health and connectivity summary."""
    st = _state_manager.state
    return {
        "status": "UP",
        "twin_status": st.twin_status,
        "farm_id": st.farm_id,
        "total_telemetry_points": st.total_telemetry_points,
        "rejected_stale_count": st.rejected_stale_count,
        "server_time": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/state")
def get_current_state() -> Dict[str, Any]:
    """Returns the complete synchronized state dictionary."""
    return _state_manager.state.to_summary_dict()


@app.get("/metrics")
def get_performance_metrics() -> Dict[str, Any]:
    """Returns key analytical KPIs from the digital twin."""
    elec = _state_manager.state.electrical
    env = _state_manager.state.environment
    return {
        "farm_id": _state_manager.state.farm_id,
        "ac_power_generation_kw": elec.ac_power_kw,
        "dc_power_kw": elec.dc_power_kw,
        "expected_dc_power_kw": elec.expected_dc_power_kw,
        "power_deficit_kw": elec.power_deficit_kw,
        "performance_ratio": elec.performance_ratio,
        "cumulative_energy_kwh": elec.cumulative_energy_kwh,
        "cooling_offset_c": elec.cooling_offset_c,
        "inverter_efficiency": elec.inverter_efficiency,
        "solar_irradiance_w_m2": env.irradiance_w_m2,
    }


@app.get("/diagnostics")
def get_diagnostics() -> Dict[str, Any]:
    """Returns internal synchronization diagnostics and state transition audit trail."""
    st = _state_manager.state
    return {
        "farm_id": st.farm_id,
        "twin_status": st.twin_status,
        "sync_latency_ms": st.sync_latency_ms,
        "total_telemetry_points": st.total_telemetry_points,
        "rejected_stale_count": st.rejected_stale_count,
        "last_physical_timestamp": (
            st.last_physical_timestamp.isoformat() if st.last_physical_timestamp else None
        ),
        "recent_state_transitions": [
            {
                "timestamp": tr.timestamp,
                "previous_status": tr.previous_status,
                "new_status": tr.new_status,
                "reason": tr.reason,
            }
            for tr in st.state_transitions[-10:]
        ],
    }
