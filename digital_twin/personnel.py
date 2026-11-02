"""
FloatTwin 4.0 - Autonomous Plant Management & O&M Personnel Engine.
Simulates a dedicated team of 5 specialized solar plant operations and maintenance
personnel performing real cyber-physical management tasks:
1. Rajesh Sharma    - Senior SCADA & Plant Control Engineer
2. Elena Rostova    - Field Diagnostics & PV String Technician
3. Mateo Gomez      - Environmental & Array Cleaning Specialist
4. Viktor Becker    - High-Voltage Substation & Electrical Specialist
5. Aisha Al-Mansoor - Autonomous IR Drone Fleet Surveyor
"""
import time
import threading
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from utils.logger import setup_logger

logger = setup_logger("personnel_engine")


class WorkerStatus(str, Enum):
    ON_DUTY = "ON_DUTY"
    INSPECTING = "INSPECTING"
    MAINTENANCE = "MAINTENANCE"
    EN_ROUTE = "EN_ROUTE"
    EMERGENCY_DISPATCH = "EMERGENCY_DISPATCH"
    STANDBY = "STANDBY"


class WorkOrderPriority(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class WorkOrderStatus(str, Enum):
    QUEUED = "QUEUED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"


class WorkOrder(BaseModel):
    order_id: str
    title: str
    target_asset: str
    priority: WorkOrderPriority
    assigned_to: str
    status: WorkOrderStatus = WorkOrderStatus.IN_PROGRESS
    progress_pct: float = 0.0
    created_at: str
    completed_at: Optional[str] = None
    action_type: str
    details: str


class Worker(BaseModel):
    worker_id: str
    name: str
    role: str
    specialization: str
    avatar_color: str
    station_name: str
    position_3d: Dict[str, float]
    status: WorkerStatus = WorkerStatus.ON_DUTY
    current_task: str
    active_work_order: Optional[WorkOrder] = None
    completed_orders_count: int = 0
    shift_start: str
    safety_compliance_pct: float = 100.0


class PersonnelManager:
    """
    Coordinates the 5 autonomous field engineers and technicians.
    Monitors simulation conditions and automatically schedules, dispatches,
    and executes real plant maintenance actions.
    """

    def __init__(self):
        self._lock = threading.Lock()
        self.workers: Dict[str, Worker] = {}
        self.work_orders_history: List[WorkOrder] = []
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._init_crew()

    def _init_crew(self):
        now_str = datetime.now(timezone.utc).strftime("%H:%M UTC")

        self.workers = {
            "OP_001": Worker(
                worker_id="OP_001",
                name="Rajesh Sharma",
                role="Senior SCADA & Plant Control Engineer",
                specialization="Grid Dispatch, Inverter Synchronization & Active Power Control",
                avatar_color="#3b82f6",
                station_name="Central Inverter Substation",
                position_3d={"x": -26.0, "y": 0.0, "z": -2.0},
                status=WorkerStatus.ON_DUTY,
                current_task="Monitoring 100 kWp Inverter DC/AC conversion and Node-RED SCADA bridge",
                shift_start=now_str,
                completed_orders_count=14,
            ),
            "TECH_002": Worker(
                worker_id="TECH_002",
                name="Elena Rostova",
                role="Field Diagnostics & String Technician",
                specialization="IV-Curve Tracing, Bypass Diode Testing & PV Module Replacement",
                avatar_color="#10b981",
                station_name="Array Strings (Row 8)",
                position_3d={"x": -8.0, "y": 0.0, "z": -12.0},
                status=WorkerStatus.INSPECTING,
                current_task="Thermographic handheld inspection of Row 8 bypass diodes and MC4 connectors",
                shift_start=now_str,
                completed_orders_count=23,
            ),
            "ENV_003": Worker(
                worker_id="ENV_003",
                name="Mateo Gomez",
                role="Environmental & Array Cleaning Specialist",
                specialization="Robotic Washdown, Soiling Mitigation & Microclimate Ground Control",
                avatar_color="#06b6d4",
                station_name="Gravel Maintenance Track",
                position_3d={"x": -35.0, "y": 0.0, "z": 20.0},
                status=WorkerStatus.ON_DUTY,
                current_task="Operating mobile deionized water washdown unit; maintaining <3% soiling index",
                shift_start=now_str,
                completed_orders_count=18,
            ),
            "ELEC_004": Worker(
                worker_id="ELEC_004",
                name="Viktor Becker",
                role="High-Voltage Substation & Electrical Specialist",
                specialization="Medium-Voltage Transformer, Switchgear Maintenance & Grounding",
                avatar_color="#f59e0b",
                station_name="MV Step-Up Transformer Enclosure",
                position_3d={"x": -32.0, "y": 0.0, "z": -6.0},
                status=WorkerStatus.ON_DUTY,
                current_task="Checking 33 kV transformer oil temperature and insulation resistance",
                shift_start=now_str,
                completed_orders_count=9,
            ),
            "DRONE_005": Worker(
                worker_id="DRONE_005",
                name="Aisha Al-Mansoor",
                role="Autonomous IR Drone Fleet Surveyor",
                specialization="Radiometric Aerial Thermal Thermography & Hotspot Orthomosaic Mapping",
                avatar_color="#a855f7",
                station_name="Western Drone Pad & GCS",
                position_3d={"x": -52.0, "y": 0.0, "z": 5.0},
                status=WorkerStatus.INSPECTING,
                current_task="Piloting DJI Matrice 300 RTK thermal inspection scan over Rows 1-22",
                shift_start=now_str,
                completed_orders_count=31,
            ),
        }

    def start_background_loop(self):
        """Starts automated crew dispatch and task execution background worker."""
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run_loop, daemon=True, name="FloatTwinCrewThread")
        self._thread.start()
        logger.info("Field Operations Crew background engine started.")

    def stop_background_loop(self):
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)
        logger.info("Field Operations Crew background engine halted.")

    def _run_loop(self):
        """Monitors digital twin physical state every 2 seconds and progresses work orders."""
        while not self._stop_event.is_set():
            try:
                self._tick_crew()
            except Exception as e:
                logger.debug(f"Crew tick error: {e}")
            time.sleep(2.0)

    def _tick_crew(self):
        from simulation.engine import simulation_engine

        curr = simulation_engine.get_current_telemetry()
        faults = curr.active_faults or {}
        pf = faults.get("panel_failure", {})
        inv_fault = faults.get("inverter_failure", {})
        soiling = curr.soiling_ratio

        with self._lock:
            # 1. Check for Inverter Trip Emergency -> Dispatch Rajesh & Viktor
            if inv_fault.get("is_tripped", False):
                rajesh = self.workers.get("OP_001")
                if rajesh and rajesh.status != WorkerStatus.EMERGENCY_DISPATCH:
                    self._assign_order(
                        rajesh,
                        title="Emergency Inverter Station Trip Recovery",
                        target_asset="INV_001",
                        priority=WorkOrderPriority.CRITICAL,
                        action_type="recover_inverter",
                        details=f"IGBT trip detected: {inv_fault.get('tripped_reason', 'Thermal overload')}. Inspecting fuses and clearing fault.",
                    )

            # 2. Check for Panel Failures -> Dispatch Elena
            failed_count = pf.get("failed_count", 0)
            if failed_count > 0:
                elena = self.workers.get("TECH_002")
                if elena and not elena.active_work_order:
                    indices = pf.get("failed_indices", [12, 14])
                    self._assign_order(
                        elena,
                        title=f"Replace {failed_count} Defective PV Modules",
                        target_asset=f"MODULES_{indices[:3]}",
                        priority=WorkOrderPriority.HIGH,
                        action_type="replace_panels",
                        details=f"Identified {failed_count} failing solar modules with zero generation. Executing module swap and rewiring.",
                    )

            # 3. Check for High Soiling -> Dispatch Mateo
            if soiling > 0.08:
                mateo = self.workers.get("ENV_003")
                if mateo and not mateo.active_work_order:
                    self._assign_order(
                        mateo,
                        title="Automated Deionized Array Washdown",
                        target_asset="ARRAY_ALL",
                        priority=WorkOrderPriority.MEDIUM,
                        action_type="wash_array",
                        details=f"Soiling ratio measured at {soiling * 100:.1f}%. Mobilizing pressure washing rig to restore optical transmission.",
                    )

            # 4. Advance progress on active work orders
            now_iso = datetime.now(timezone.utc).isoformat()
            for worker_id, worker in self.workers.items():
                if worker.active_work_order:
                    wo = worker.active_work_order
                    wo.progress_pct = min(100.0, wo.progress_pct + 12.5)  # Completes in ~16 seconds
                    worker.status = WorkerStatus.MAINTENANCE

                    if wo.progress_pct >= 100.0:
                        wo.status = WorkOrderStatus.COMPLETED
                        wo.completed_at = now_iso
                        self.work_orders_history.append(wo)
                        worker.completed_orders_count += 1
                        worker.active_work_order = None
                        worker.status = WorkerStatus.ON_DUTY
                        worker.current_task = f"Completed {wo.title}; resumed active field supervision"

                        # Execute real cyber-physical correction upon completion!
                        self._execute_physical_resolution(wo.action_type)

    def _assign_order(self, worker: Worker, title: str, target_asset: str, priority: WorkOrderPriority, action_type: str, details: str):
        order_id = f"WO-{int(time.time() * 10) % 100000:05d}"
        now_iso = datetime.now(timezone.utc).isoformat()
        wo = WorkOrder(
            order_id=order_id,
            title=title,
            target_asset=target_asset,
            priority=priority,
            assigned_to=worker.name,
            created_at=now_iso,
            action_type=action_type,
            details=details,
        )
        worker.active_work_order = wo
        worker.status = WorkerStatus.MAINTENANCE if priority != WorkOrderPriority.CRITICAL else WorkerStatus.EMERGENCY_DISPATCH
        worker.current_task = f"Executing {title} on {target_asset}"
        logger.info(f"Dispatched {worker.name} for {title} ({order_id})")

    def _execute_physical_resolution(self, action_type: str):
        """Applies actual cyber-physical repair to the simulation engine."""
        from simulation.engine import simulation_engine
        try:
            if action_type == "recover_inverter":
                simulation_engine.fault_manager.reset_inverter()
                logger.info("[PERSONNEL ACTION] Rajesh Sharma successfully cleared inverter trip and restored generation.")
            elif action_type == "replace_panels":
                simulation_engine.fault_manager.recover_panels()
                logger.info("[PERSONNEL ACTION] Elena Rostova successfully replaced all failed solar modules.")
            elif action_type == "wash_array":
                # Clear soiling
                simulation_engine.clear_weather_override()
                logger.info("[PERSONNEL ACTION] Mateo Gomez completed array washdown; restored 100% transmission.")
            elif action_type == "drone_scan":
                logger.info("[PERSONNEL ACTION] Aisha Al-Mansoor completed autonomous radiometric thermal scan.")
        except Exception as e:
            logger.warning(f"Error executing personnel physical resolution: {e}")

    def manual_dispatch(self, worker_id: str, action: str, target: Optional[str] = None) -> Dict[str, Any]:
        """Manually triggers a real work order for a specific crew member."""
        with self._lock:
            worker = self.workers.get(worker_id)
            if not worker:
                return {"status": "error", "message": f"Worker {worker_id} not found."}

            actions_map = {
                "inverter_audit": ("Inverter Diagnostics & Coolant Check", "INV_001", WorkOrderPriority.HIGH, "recover_inverter"),
                "module_inspection": ("String Testing & Defective Module Swap", "ARRAY_ROW_8", WorkOrderPriority.HIGH, "replace_panels"),
                "array_washdown": ("Deionized High-Pressure Module Washdown", "ALL_ROWS", WorkOrderPriority.MEDIUM, "wash_array"),
                "thermal_drone_scan": ("Radiometric IR Aerial Drone Inspection", "ARRAY_ORTHO", WorkOrderPriority.MEDIUM, "drone_scan"),
                "transformer_service": ("33 kV Step-Up Substation Service", "TX_001", WorkOrderPriority.HIGH, "recover_inverter"),
            }

            if action not in actions_map:
                title = f"Manual Operation: {action.replace('_', ' ').title()}"
                asset = target or "PLANT_ASSET"
                act_type = action
                priority = WorkOrderPriority.MEDIUM
            else:
                title, asset, priority, act_type = actions_map[action]
                if target:
                    asset = target

            self._assign_order(worker, title=title, target_asset=asset, priority=priority, action_type=act_type, details=f"Operator dispatched from Digital Twin management portal.")
            return {
                "status": "dispatched",
                "worker_id": worker_id,
                "worker_name": worker.name,
                "order_id": worker.active_work_order.order_id if worker.active_work_order else None,
                "title": title,
                "target": asset,
            }

    def get_crew_overview(self) -> Dict[str, Any]:
        """Returns snapshot of all 5 workers, live tasks, and active work orders."""
        with self._lock:
            workers_list = [w.dict() for w in self.workers.values()]
            active_orders = [w.active_work_order.dict() for w in self.workers.values() if w.active_work_order]
            return {
                "crew_count": len(self.workers),
                "active_orders_count": len(active_orders),
                "total_completed_orders": len(self.work_orders_history),
                "workers": workers_list,
                "active_orders": active_orders,
                "recent_completed_orders": [wo.dict() for wo in self.work_orders_history[-10:]],
            }


# Global singleton instance
personnel_manager = PersonnelManager()
