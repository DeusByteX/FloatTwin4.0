# FloatTwin 4.0 — 3D Digital Twin Design & Visualization

## 1. Architectural Overview

The 3D visualization layer of **FloatTwin 4.0** is an interactive, browser-native WebGL application built with **Three.js (r128)** and **OrbitControls**. It renders a physically synchronized virtual twin of the 100 kWp floating solar farm floating on a freshwater reservoir.

```
       +-------------------------------------------------------+
       |               Three.js Scene Graph                    |
       |                                                       |
       |   +-----------------------------------------------+   |
       |   | PerspectiveCamera (45° FOV) & OrbitControls   |   |
       |   +-----------------------------------------------+   |
       |   | Directional Sunlight (0xffedd5) & Ambient     |   |
       |   +-----------------------------------------------+   |
       |   | Shimmering Water Plane (160x160 MeshPhong)    |   |
       |   +-----------------------------------------------+   |
       |   | 4x Modular Pontoon Bases (Platform A, B, C, D)|   |
       |   +-----------------------------------------------+   |
       |   | 200x Solar PV Module Meshes (12° South Tilt)  |   |
       |   +-----------------------------------------------+   |
       |   | Central Inverter Station (INV_001) & Weather  |   |
       |   +-----------------------------------------------+   |
       +-------------------------------------------------------+
```

---

## 2. Geometric Modeling & Coordinate System

### 2.1 Reservoir Water Surface
- **Geometry**: `PlaneGeometry(160, 160, 32, 32)` positioned at $Y = -0.2$.
- **Material**: `MeshPhongMaterial` with deep cyan diffuse reflection (`0x0369a1`), emissive shading (`0x082f49`), high specular highlights (`0x38bdf8`, shininess: 90), and $88\%$ opacity.
- **Wave Motion**: Subtle sinusoidal vertical undulation simulated in the render loop:
  $$Y(t) = -0.2 + 0.05 \cdot \sin(1.5 \cdot t)$$

### 2.2 Floating Pontoon Platforms
- **Layout**: 4 modular floating pontoon platforms positioned in a $2 \times 2$ grid:
  - **Platform A**: Center $(X = -22, Z = -15)$
  - **Platform B**: Center $(X = 22, Z = -15)$
  - **Platform C**: Center $(X = -22, Z = 15)$
  - **Platform D**: Center $(X = 22, Z = 15)$
- **Dimensions**: Base pontoon footprint of $32\text{ m} \times 0.4\text{ m} \times 18\text{ m}$ constructed with high-density polyethylene (HDPE) dark grey material (`0x334155`).

### 2.3 200 Solar Photovoltaic Modules
- **Array Arrangement per Platform**: 5 rows of 10 panels = 50 panels per platform $\times 4 = 200$ panels total.
- **Dimensions per Module**: Length $2.6\text{ m}$, thickness $0.1\text{ m}$, width $1.6\text{ m}$.
- **Tilt Angle**: All panels are fixed at a **$12^\circ$ tilt angle facing South** ($0.21\text{ radians}$ around X-axis), optimizing solar capture while minimizing aerodynamic wind drag over water.
- **Spacing**: $2.9\text{ m}$ pitch along X-axis, $2.4\text{ m}$ row-to-row spacing along Z-axis.
- **Mesh Identification**: Every panel mesh stores metadata in `userData`:
  ```javascript
  pMesh.userData = {
    assetId: "PANEL_001",
    index: 0,
    platform: "A",
    type: "PANEL",
    status: "NORMAL"
  };
  ```

### 2.4 Central Inverter & Weather Station
- **Central Inverter (`INV_001`)**: Enclosure mesh ($4\text{ m} \times 2.5\text{ m} \times 3\text{ m}$) situated centrally between the 4 platforms at $(0, 1.25, 0)$.
- **Weather Mast (`ENV_01`)**: Stainless-steel mast structure ($6\text{ m}$ height) equipped with pyranometer, anemometer, and ambient temperature sensors.

---

## 3. Dynamic State & Color Synchronization

The virtual 3D meshes continuously synchronize with the live telemetry and Digital Twin state manager. Panel material colors update automatically:

| Operational State | Hex Color | Visual Appearance | Physical Meaning |
|---|---|---|---|
| **NORMAL** | `0x0284c7` | Sapphire Blue Sheen | Panel operating at rated $500\text{ Wp}$ capacity |
| **SHADED** | `0xf59e0b` | Amber Yellow | Irradiance derated ($50\% - 80\%$) due to cloud/soiling |
| **FAILED** | `0xef4444` | Crimson Red | Open-circuit or bypass diode failure ($0\text{ W}$) |
| **WARNING** | `0xf97316` | Vivid Orange | Elevated operating cell temperature ($> 65^\circ\text{C}$) |
| **OFFLINE** | `0x64748b` | Slate Grey | Telemetry link disconnected or inverter tripped |

---

## 4. Raycasting & Interactive Asset Inspector

A mouse raycaster (`THREE.Raycaster`) continuously tracks user cursor movements over the 3D canvas:
1. **Hover Highlighting & Tooltip**: When hovering over any component, the cursor transitions to pointer mode and renders a floating tooltip identifying the asset ID (e.g., `PANEL_042 (Platform A)`).
2. **Click Inspection**: Clicking on any panel, platform, or inverter opens the modal **Asset Inspector**, showing:
   - Asset ID and hierarchy (`Platform A &bull; String 3`)
   - Real-time power output (e.g., $482.3\text{ W}$)
   - Voltage ($V_{\text{mp}} = 41.5\text{ V}$) and current ($I_{\text{mp}} = 11.6\text{ A}$)
   - Cell operating temperature ($36.8^\circ\text{C}$)
   - Health score ($100.0\%$) and explainable diagnostic reasons
   - Direct operator action button: **Simulate Panel Failure** on the selected module.

---

## 5. Camera Perspective Presets

The interface provides 8 pre-programmed camera views:
1. **Orbit Free**: Default perspective $(0, 45, 70)$ with free $360^\circ$ rotation, panning, and zooming.
2. **Top View**: Orthogonal zenith perspective $(0, 85, 0.01)$ giving a complete 2D map of all 200 panels.
3. **Side Waterline**: Low elevation waterline perspective $(0, 3, 65)$ showcasing pontoon buoyancy and wave clearance.
4. **Platform A Focus**: Targeted zoom on $(X = -22, Z = -15)$.
5. **Platform B Focus**: Targeted zoom on $(X = 22, Z = -15)$.
6. **Platform C Focus**: Targeted zoom on $(X = -22, Z = 15)$.
7. **Platform D Focus**: Targeted zoom on $(X = 22, Z = 15)$.
8. **Inverter Station Focus**: Close-up inspection of central inverter cabinet $(0, 1.25, 0)$.
