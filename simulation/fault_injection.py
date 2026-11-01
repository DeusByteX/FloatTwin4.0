"""
FloatTwin 4.0 - Fault Injection Subsystem.
Simulates cyber-physical faults in floating solar PV arrays, including panel failures,
partial shading patterns, inverter trips, and sensor malfunctions.
Faults directly derate physical electrical output and affect telemetry.
"""
from dataclasses import dataclass, field
from enum import Enum
from typing import List, Set, Dict, Any, Optional
from utils.logger import setup_logger

logger = setup_logger("fault_injection")


class FaultType(str, Enum):
    PANEL_FAILURE = "panel_failure"
    PARTIAL_SHADING = "partial_shading"
    INVERTER_FAILURE = "inverter_failure"
    SENSOR_MALFUNCTION = "sensor_malfunction"
    COMMUNICATION_FAILURE = "communication_failure"


@dataclass
class PanelFailureConfig:
    """Configures open-circuit or bypass failure for specific panels."""
    failed_panel_indices: Set[int] = field(default_factory=set)

    @property
    def failed_count(self) -> int:
        return len(self.failed_panel_indices)


@dataclass
class PartialShadingConfig:
    """Configures partial shading on specific panels or floating sections."""
    shaded_panel_indices: Set[int] = field(default_factory=set)
    shade_factor: float = 0.5  # 0.0 = no shading, 1.0 = 100% opaque shading (0 irradiance)


@dataclass
class InverterFailureConfig:
    """Configures inverter trip or total power conversion outage."""
    is_tripped: bool = False
    tripped_reason: str = ""


@dataclass
class SensorMalfunctionConfig:
    """Configures sensor measurement drift or bias."""
    irradiance_bias_w_m2: float = 0.0
    ambient_temp_bias_c: float = 0.0
    panel_temp_bias_c: float = 0.0
    wind_speed_bias_m_s: float = 0.0


@dataclass
class CommunicationFailureConfig:
    """Configures telemetry network drops or packet losses."""
    is_offline: bool = False
    packet_loss_rate: float = 0.0  # 0.0 to 1.0


class FaultInjectionManager:
    """
    Manages active faults across the 200 solar modules, 4 floating platforms,
    inverters, and environmental sensors.
    """

    TOTAL_MODULES = 200
    MODULES_PER_PLATFORM = 50
    TOTAL_PLATFORMS = 4

    def __init__(self):
        self.panel_failure = PanelFailureConfig()
        self.partial_shading = PartialShadingConfig()
        self.inverter_failure = InverterFailureConfig()
        self.sensor_malfunction = SensorMalfunctionConfig()
        self.communication_failure = CommunicationFailureConfig()

    def reset_all_faults(self):
        """Clears all active faults, restoring nominal farm operation."""
        self.panel_failure = PanelFailureConfig()
        self.partial_shading = PartialShadingConfig()
        self.inverter_failure = InverterFailureConfig()
        self.sensor_malfunction = SensorMalfunctionConfig()
        self.communication_failure = CommunicationFailureConfig()
        logger.info("All cyber-physical faults cleared. Farm restored to nominal state.")

    # --- Panel Failure Controls ---
    def fail_panels(self, panel_indices: List[int]):
        """Sets specified panel indices (0-199) to failed state."""
        valid_indices = {idx for idx in panel_indices if 0 <= idx < self.TOTAL_MODULES}
        self.panel_failure.failed_panel_indices.update(valid_indices)
        logger.warning(f"Injected panel failure on {len(valid_indices)} modules. Total failed: {self.panel_failure.failed_count}")

    def fail_panel_count(self, count: int, start_idx: int = 0):
        """Fails a specified number of consecutive panels."""
        clamped_count = max(0, min(count, self.TOTAL_MODULES - start_idx))
        indices = list(range(start_idx, start_idx + clamped_count))
        self.fail_panels(indices)

    def recover_panels(self, panel_indices: Optional[List[int]] = None):
        """Restores specified panels or all failed panels if None."""
        if panel_indices is None:
            self.panel_failure.failed_panel_indices.clear()
            logger.info("All failed panels restored to service.")
        else:
            self.panel_failure.failed_panel_indices.difference_update(panel_indices)
            logger.info(f"Restored panels {panel_indices}. Remaining failed: {self.panel_failure.failed_count}")

    # --- Partial Shading Controls ---
    def apply_partial_shading(self, panel_indices: List[int], shade_factor: float = 0.5):
        """Applies partial shading to specific panel indices with a shade factor (0.0 to 1.0)."""
        valid_indices = {idx for idx in panel_indices if 0 <= idx < self.TOTAL_MODULES}
        self.partial_shading.shaded_panel_indices.update(valid_indices)
        self.partial_shading.shade_factor = max(0.0, min(1.0, shade_factor))
        logger.warning(
            f"Applied partial shading (factor={self.partial_shading.shade_factor}) on {len(valid_indices)} modules."
        )

    def apply_platform_shading(self, platform_id: int, shade_factor: float = 0.5):
        """Shades an entire floating platform section (0 to 3)."""
        if not (0 <= platform_id < self.TOTAL_PLATFORMS):
            raise ValueError(f"Invalid platform ID {platform_id}. Must be between 0 and {self.TOTAL_PLATFORMS - 1}.")
        start_idx = platform_id * self.MODULES_PER_PLATFORM
        indices = list(range(start_idx, start_idx + self.MODULES_PER_PLATFORM))
        self.apply_partial_shading(indices, shade_factor)

    def clear_shading(self):
        """Removes all partial shading effects."""
        self.partial_shading.shaded_panel_indices.clear()
        self.partial_shading.shade_factor = 0.0
        logger.info("Partial shading cleared.")

    # --- Inverter Trip Controls ---
    def trip_inverter(self, reason: str = "Simulated IGBT Over-Temperature Trip"):
        """Forces the inverter into emergency tripped shutdown."""
        self.inverter_failure.is_tripped = True
        self.inverter_failure.tripped_reason = reason
        logger.error(f"Inverter tripped: {reason}")

    def reset_inverter(self):
        """Resets the inverter trip state."""
        self.inverter_failure.is_tripped = False
        self.inverter_failure.tripped_reason = ""
        logger.info("Inverter trip reset to normal operation.")

    # --- Sensor Malfunction Controls ---
    def set_sensor_biases(
        self,
        irradiance_bias: float = 0.0,
        ambient_temp_bias: float = 0.0,
        panel_temp_bias: float = 0.0,
        wind_bias: float = 0.0,
    ):
        """Applies measurement offsets to environmental and thermal sensors."""
        self.sensor_malfunction.irradiance_bias_w_m2 = irradiance_bias
        self.sensor_malfunction.ambient_temp_bias_c = ambient_temp_bias
        self.sensor_malfunction.panel_temp_bias_c = panel_temp_bias
        self.sensor_malfunction.wind_speed_bias_m_s = wind_bias
        logger.info(f"Sensor biases updated: irr={irradiance_bias}, amb_temp={ambient_temp_bias}")

    # --- Telemetry Derating Calculator ---
    def compute_array_derating(self) -> Dict[str, Any]:
        """
        Computes the aggregate effective fraction of array capacity and irradiance
        taking into account panel failures and partial shading.
        
        Returns:
            Dict containing:
            - effective_capacity_ratio: Fraction of nominal DC capacity operating (e.g. 0.95 for 10 failed panels).
            - effective_irradiance_ratio: Mean effective irradiance ratio across working panels.
            - failed_panels_count: Number of failed panels.
            - shaded_panels_count: Number of shaded panels.
            - failed_indices: List of failed panel indices.
            - shaded_indices: List of shaded panel indices.
            - platform_statuses: List of statuses for each of the 4 floating platforms.
        """
        failed_set = self.panel_failure.failed_panel_indices
        shaded_set = self.partial_shading.shaded_panel_indices
        shade_factor = self.partial_shading.shade_factor

        total_modules = self.TOTAL_MODULES
        working_count = 0
        total_effective_irradiance_sum = 0.0

        platform_statuses = []

        for p_idx in range(self.TOTAL_PLATFORMS):
            p_start = p_idx * self.MODULES_PER_PLATFORM
            p_end = p_start + self.MODULES_PER_PLATFORM
            p_failed = sum(1 for m in range(p_start, p_end) if m in failed_set)
            p_shaded = sum(1 for m in range(p_start, p_end) if m in shaded_set and m not in failed_set)
            
            p_status = "nominal"
            if p_failed > 0:
                p_status = "failed_panels"
            elif p_shaded > 0:
                p_status = "shaded"

            platform_statuses.append({
                "platform_id": f"PLATFORM_{chr(65 + p_idx)}",  # PLATFORM_A, B, C, D
                "platform_index": p_idx,
                "total_modules": self.MODULES_PER_PLATFORM,
                "failed_modules": p_failed,
                "shaded_modules": p_shaded,
                "shade_factor": shade_factor if p_shaded > 0 else 0.0,
                "status": p_status,
            })

        for m_idx in range(total_modules):
            if m_idx in failed_set:
                # Failed module generates 0 output
                continue
            working_count += 1
            if m_idx in shaded_set:
                # Shaded module generates (1 - shade_factor) of irradiance
                irr_ratio = max(0.0, 1.0 - shade_factor)
            else:
                irr_ratio = 1.0
            total_effective_irradiance_sum += irr_ratio

        if total_modules > 0 and working_count > 0:
            # Capacity ratio is fraction of non-failed panels
            effective_capacity_ratio = working_count / total_modules
            # Effective irradiance ratio across working panels (partial shading impact)
            effective_irradiance_ratio = total_effective_irradiance_sum / working_count
        elif total_modules > 0 and working_count == 0:
            effective_capacity_ratio = 0.0
            effective_irradiance_ratio = 0.0
        else:
            effective_capacity_ratio = 1.0
            effective_irradiance_ratio = 1.0

        return {
            "effective_capacity_ratio": round(effective_capacity_ratio, 4),
            "effective_irradiance_ratio": round(effective_irradiance_ratio, 4),
            "failed_panels_count": len(failed_set),
            "shaded_panels_count": len(shaded_set),
            "failed_indices": sorted(list(failed_set)),
            "shaded_indices": sorted(list(shaded_set)),
            "shade_factor": shade_factor,
            "inverter_tripped": self.inverter_failure.is_tripped,
            "inverter_tripped_reason": self.inverter_failure.tripped_reason,
            "platform_statuses": platform_statuses,
        }

    def to_dict(self) -> Dict[str, Any]:
        """Serializes current fault state for API responses."""
        return {
            "panel_failure": {
                "failed_count": self.panel_failure.failed_count,
                "failed_indices": sorted(list(self.panel_failure.failed_panel_indices)),
            },
            "partial_shading": {
                "shaded_count": len(self.partial_shading.shaded_panel_indices),
                "shaded_indices": sorted(list(self.partial_shading.shaded_panel_indices)),
                "shade_factor": self.partial_shading.shade_factor,
            },
            "inverter_failure": {
                "is_tripped": self.inverter_failure.is_tripped,
                "tripped_reason": self.inverter_failure.tripped_reason,
            },
            "sensor_malfunction": {
                "irradiance_bias_w_m2": self.sensor_malfunction.irradiance_bias_w_m2,
                "ambient_temp_bias_c": self.sensor_malfunction.ambient_temp_bias_c,
                "panel_temp_bias_c": self.sensor_malfunction.panel_temp_bias_c,
                "wind_speed_bias_m_s": self.sensor_malfunction.wind_speed_bias_m_s,
            },
            "communication_failure": {
                "is_offline": self.communication_failure.is_offline,
                "packet_loss_rate": self.communication_failure.packet_loss_rate,
            },
        }
