# FloatTwin 4.0 — Frontend Architecture & SCADA UI

## 1. Overview & Technology Stack

The **FloatTwin 4.0** user interface is an industrial-grade SCADA (Supervisory Control and Data Acquisition) single-page application engineered with:
- **HTML5 & Modern Vanilla JavaScript (ES2022)**: Zero node/npm compilation overhead, served directly by FastAPI.
- **Tailwind CSS (via CDN)**: Dark-mode industrial theme (`bg-slate-950`), custom scrollbars, and glassmorphism.
- **Three.js (r128) & OrbitControls**: Interactive 3D WebGL lake, pontoon platforms, and solar module meshes.
- **HTML5 Canvas Oscilloscope**: High-resolution continuous telemetry waveforms for power, irradiance, and temperature.
- **Dual WebSocket Streaming Client**: Parallel streaming from `/ws/simulation` (raw physical telemetry) and `/ws/twin` (synchronized Digital Twin state and AI decisions).

---

## 2. Nine Operational SCADA Views

```
+---------------------------------------------------------------------------------------------------+
|  [FT] FloatTwin 4.0   Telemetry: LIVE STREAM (1Hz)   Twin Health: 100.0%   [Export CSV] [Print PDF]  |
+---------------------------------------------------------------------------------------------------+
|  [🌟 Overview] [🌐 3D Twin] [📊 Telemetry] [🧩 Assets] [⚡ Faults] [🧠 ML] [🔬 Physics] [🧪 Scenarios] [📄 Reports]|
+---------------------------------------------------------------------------------------------------+
```

### 1. Overview Dashboard (`#tab-overview`)
- **10 Core Physical KPI Cards**: AC Power ($0-100\text{ kW}$), DC Power ($0-100\text{ kW}$), Daily Energy ($\text{kWh}$), System Efficiency ($\%$), Inverter Efficiency ($96.0\%$), Solar Irradiance ($0-1200\text{ W/m}^2$), Panel Cell Temperature ($^\circ\text{C}$), Ambient Temperature ($^\circ\text{C}$), Wind Speed ($\text{m/s}$), Relative Humidity ($\%$), and DC Bus ($V_{\text{mp}} / I_{\text{mp}}$).
- **Embedded 3D Mini Viewport**: Real-time 3D array view with click inspection.
- **Live Waveform Oscilloscope**: Visual rolling buffer ($60\text{ frames}$).
- **Explainable Decision Stream**: Real-time heuristic AI recommendations.
- **Platform Breakdown Cards**: Individual statuses for Platform A, B, C, and D.

### 2. 3D Digital Twin Cockpit (`#tab-3d-twin`)
- Full-screen high-performance 3D WebGL viewport ($580\text{px}$ height).
- Interactive Camera Presets: Orbit Free, Top View, Side Waterline, Platform A–D focus, Inverter focus.
- Interactive raycasting detection, hover tooltips, and click-to-inspect asset modal.
- Live material color updates indicating normal, shaded, failed, or overheated states.

### 3. Live Telemetry & SCADA Analysis (`#tab-telemetry`)
- High-resolution rolling multi-signal oscilloscope rendering AC power, solar irradiance, cell temperature, and DC bus voltage.
- Subsystem decomposition grids: Inverter Conversion Stage, DC Array & Photovoltaics, and Water Cooling Microclimate.

### 4. Asset Management & Pontoon Matrix (`#tab-assets`)
- **200-Module Spatial Matrix**: Interactive $10 \times 20$ grid mapping every physical module on the floating pontoon structure.
- Color-coded cells with hover and click event binding to the Asset Inspector Modal.
- Detailed health indicators for platforms, inverter, and environmental sensors.

### 5. Cyber-Physical Fault Injection Center (`#tab-faults`)
- **Panel Failure Simulator**: Fail 10 panels, fail Platform A (50 panels), or specify custom indices.
- **Partial Shading Simulator**: Apply $50\% - 80\%$ cloud/soiling shading over Platform B or C.
- **Inverter Protective Trip**: Instantaneous IGBT bridge shut-off dropping AC generation to $0\text{ kW}$.
- **Environmental Overrides**: Real-time sliders modifying solar irradiance, ambient temperature, and wind speed.
- **Instant Visual Propagation**: Faults immediately derate power, update 3D mesh colors, trigger decision alerts, and degrade the health score.

### 6. Predictive Maintenance & Machine Learning (`#tab-ml`)
- **Isolation Forest Anomaly Detector**: Real-time anomaly score ($0.000 - 1.000$) and categorical risk badge (`LOW`, `WARNING`, `CRITICAL`).
- **Random Forest Root-Cause Diagnosis**: Multi-class fault classification (`NORMAL`, `PANEL_FAILURE`, `PARTIAL_SHADING`, `INVERTER_TRIP`, `THERMAL_OVERHEAT`).
- **6-Hour Power Forecaster**: Rolling 12-point generation curve plotted with $95\%$ confidence interval bounds.
- **Model Evaluation Card**: Accuracy ($94.0\%$), Precision ($93.0\%$), Recall ($92.0\%$), and F1-score ($0.935$).

### 7. Research & Physics Comparison (`#tab-research`)
- Quantitative comparative analysis between Floating PV and Ground-Mounted PV:
  - Thermal reduction: $\Delta T = -5.2^\circ\text{C}$.
  - Instantaneous efficiency gain: $+12.8\%$ to $+14.2\%$.
  - Projected annual energy gain: $+13.4\%$.
  - Water evaporation reduction: $1,820\text{ m}^3/\text{year}$.
- Documented thermodynamic and heat transfer formulas.

### 8. Benchmark Research Scenarios (`#tab-experiments`)
- Interactive cards for all 10 experimental scenarios (EXP01 through EXP10) detailing simulated conditions, diurnal energy generation, and scientific findings.

### 9. Executive Reports & Audit Log (`#tab-reports`)
- Comprehensive operational summary: farm identifier, installed capacity, cumulative daily kilowatt-hours, carbon offset ($\text{kg CO}_2$), health index, and active faults.
- One-click **Print / Save as PDF** with dedicated `@media print` layout.
- One-click **Download CSV** fetching the complete 24-hour simulation telemetry dataset.
