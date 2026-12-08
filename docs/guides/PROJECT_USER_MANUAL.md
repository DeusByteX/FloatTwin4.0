# FloatTwin 4.0 — Project User Manual & Operations Guide

## 1. Introduction

Welcome to **FloatTwin 4.0**, an advanced industrial Cyber-Physical Digital Twin application for floating solar photovoltaic farms. This user manual explains how to operate the interactive web interface, navigate the 3D scene, simulate faults, review predictive machine learning intelligence, and export executive reports.

---

## 2. Navigating the Interface

Upon navigating to `http://127.0.0.1:8000/`, you are greeted by the main SCADA dashboard:

```
+---------------------------------------------------------------------------------------------------+
|  [FT] FloatTwin 4.0   Telemetry: LIVE STREAM (1Hz)   Twin Health: 100.0%   [Export CSV] [Print PDF]  |
+---------------------------------------------------------------------------------------------------+
|  [🌟 Overview] [🌐 3D Twin] [📊 Telemetry] [🧩 Assets] [⚡ Faults] [🧠 ML] [🔬 Physics] [🧪 Scenarios] [📄 Reports]|
+---------------------------------------------------------------------------------------------------+
|  Engine Controls:  [▶ Start] [⏸ Pause] [⟲ Reset]    Time: 12:30 UTC  Irradiance: 1000 W/m²  Power: 92.5 kW|
+---------------------------------------------------------------------------------------------------+
```

### Top Bar Indicators
- **Telemetry Stream Pill**: Displays green `LIVE STREAM (1 Hz)` when WebSocket connection is active.
- **Twin Health Badge**: Displays plant composite health score (e.g. `100.0% (Excellent)`).
- **Engine Controls**:
  - `Start`: Resumes the continuous physical simulation engine.
  - `Pause`: Halts simulation time.
  - `Reset`: Clears all active faults, restores baseline STC conditions, and resets diurnal time to 06:00 UTC.

---

## 3. Working with the 3D Digital Twin

Navigate to the **3D Digital Twin** tab (`#tab-3d-twin`):
1. **Camera Controls**:
   - **Rotate / Orbit**: Hold down the **Left Mouse Button** and drag.
   - **Zoom**: Use the **Mouse Scroll Wheel** to zoom into any platform or module.
   - **Pan**: Hold down the **Right Mouse Button** and drag.
2. **Camera Presets**: Click any preset button to instantly focus:
   - `Orbit Free`: Restores full perspective view.
   - `Top View`: Switches to 2D bird's-eye map.
   - `Side Waterline`: Low-angle view of pontoon buoyancy and wave dynamics.
   - `Platform A - D`: Zooms in directly on a specific pontoon section.
   - `Inverter`: Zooms in directly on the central conversion inverter.
3. **Inspecting Components**:
   - Hover your mouse over any solar module or platform. The cursor changes to a pointer and a tooltip appears.
   - **Click** on the component to open the **Asset Inspector Modal**.
   - Review live physical power ($W$), voltage ($V$), current ($A$), operating temperature ($^\circ\text{C}$), and health status.

---

## 4. Injecting Cyber-Physical Faults

Navigate to the **Fault Injection** tab (`#tab-faults`):
1. **Simulate Open-Circuit Failures**: Click **Fail 10 Panels** or **Fail 50 (Plat A)**.
   - Watch the selected panels turn **crimson red** in the 3D scene.
   - Observe the AC power drop on the overview gauge.
   - Review the AI Decision alert instructing inspection of the affected string.
2. **Simulate Cloud Shading**: Click **50% Shade Platform B**.
   - Watch Platform B turn **amber yellow**.
   - Observe power output on Platform B reduce by half.
3. **Simulate Inverter Protective Trip**: Click **Trip Inverter**.
   - Watch AC power drop to **$0.0\text{ kW}$**.
   - Observe the health score drop from $100\%$ to below $60\%$.
4. **Clear All Faults**: Click **Clear All Active Faults** in the top bar to restore the plant to full nominal operation.

---

## 5. Predictive Maintenance & Machine Learning

Navigate to the **Predictive Maintenance & ML** tab (`#tab-ml`):
- **Anomaly Detection**: The Isolation Forest model continuously scores the incoming 8-dimensional telemetry snapshot. If a sudden mismatch between solar irradiance and electrical power occurs, the score jumps above $0.75$ and flags `CRITICAL ANOMALY`.
- **Fault Root-Cause Diagnosis**: The Random Forest classifier identifies the root cause among 5 discrete categories (`NORMAL`, `PANEL_FAILURE`, `PARTIAL_SHADING`, `INVERTER_TRIP`, `THERMAL_OVERHEAT`).
- **Short-Term Generation Forecast**: Review the 6-hour power forecast curve plotted with confidence bounds.

---

## 6. Exporting Data & Reports

- **CSV Export**: Click the **Export CSV** button in the top navigation bar to download the complete 24-hour simulation telemetry dataset (`floattwin_telemetry_exp01.csv`).
- **Executive PDF Report**: Click **Print PDF** in the top bar. The application automatically formats the executive report view into a clean document ready for printing or saving as a PDF.
