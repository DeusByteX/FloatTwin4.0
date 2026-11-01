# FloatTwin 4.0 — Fault Demonstration & Verification Guide

This guide describes how to trigger, observe, and verify the 5 primary cyber-physical fault scenarios supported by **FloatTwin 4.0**.

---

## Fault Scenario 1: Solar Panel Failures

### 1.1 Description
Simulates open-circuit faults or bypass diode failures affecting individual modules. Failed panels drop to $0\text{ W}$, reducing the total DC array power proportionately.

### 1.2 Execution Methods
- **Web UI**: Navigate to the **Fault Injection** tab and click **Fail 10 Panels** or **Fail 50 (Plat A)**.
- **REST API**:
  ```bash
  curl -X POST http://127.0.0.1:8000/api/simulation/faults \
       -H "Content-Type: application/json" \
       -d '{"action": "fail_panels", "count": 10, "start_idx": 0}'
  ```

### 1.3 Expected System Response
1. **Physical Power Derating**: DC power drops by $5.0\%$ ($10 / 200$), and AC generation drops accordingly.
2. **3D Visual Update**: The first 10 panels turn **crimson red** in the 3D scene and the spatial matrix grid.
3. **Asset Inspector**: Clicking any failed panel shows status `FAILED (0 W)` and health score $0.0\%$.
4. **AI Decision Engine**: Emits an alert: `"10 open-circuit failed panel(s) derating array. Dispatch field technician."`
5. **Machine Learning**: Anomaly score rises above baseline, and the Random Forest classifier categorizes the event as `PANEL_FAILURE`.

---

## Fault Scenario 2: Platform Partial Shading

### 1.1 Description
Simulates localized cloud cover or floating surface soiling attenuating solar irradiance across an entire platform section.

### 1.2 Execution Methods
- **Web UI**: Navigate to **Fault Injection** and click **50% Shade Platform B**.
- **REST API**:
  ```bash
  curl -X POST http://127.0.0.1:8000/api/simulation/faults \
       -H "Content-Type: application/json" \
       -d '{"action": "partial_shading", "platform_id": 1, "shade_factor": 0.5}'
  ```

### 1.3 Expected System Response
1. **Platform B Derating**: Platform B power drops from $25.0\text{ kW}$ to $12.5\text{ kW}$.
2. **3D Visual Update**: All 50 panels on Platform B turn **amber yellow** in the 3D lake scene.
3. **State Manager**: Platform B health score drops to $65.0\%$.
4. **Machine Learning**: Random Forest classifier detects `PARTIAL_SHADING`.

---

## Fault Scenario 3: Central Inverter Protective Trip

### 1.1 Description
Simulates an IGBT bridge over-temperature or AC grid synchronization fault causing an emergency plant trip.

### 1.2 Execution Methods
- **Web UI**: Navigate to **Fault Injection** and click **Trip Inverter**.
- **REST API**:
  ```bash
  curl -X POST http://127.0.0.1:8000/api/simulation/faults \
       -H "Content-Type: application/json" \
       -d '{"action": "trip_inverter", "reason": "IGBT Over-Temperature Trip"}'
  ```

### 1.3 Expected System Response
1. **Immediate AC Cutoff**: AC power output immediately drops to **$0.0\text{ kW}$**.
2. **Health Degradation**: Plant composite health derates sharply from $100\%$ to below $60\%$.
3. **AI Decision Engine**: Emits a **CRITICAL** severity directive: `"Central inverter protective trip: IGBT Over-Temperature Trip. Verify cooling pumps."`
4. **Random Forest Diagnosis**: Predicted fault class transitions to `INVERTER_TRIP` with $> 95\%$ probability.

---

## Fault Scenario 4: Environmental Thermal Stress

### 1.1 Description
Simulates extreme summer conditions with ambient air temperatures reaching $42^\circ\text{C}$ and elevated solar irradiance.

### 1.2 Execution Methods
- **Web UI**: Navigate to **Fault Injection**, adjust the ambient temperature slider to $40^\circ\text{C}$, and click **Apply Environmental Override**.
- **REST API**:
  ```bash
  curl -X POST http://127.0.0.1:8000/api/simulation/weather \
       -H "Content-Type: application/json" \
       -d '{"ambient_temperature_c": 40.0, "solar_irradiance_w_m2": 1100.0}'
  ```

### 1.3 Expected System Response
1. Panel cell temperatures rise above $65^\circ\text{C}$.
2. Thermal warning threshold triggers on `ELEC_01`.
3. Evaporative cooling offset visibly mitigates temperature rise by $5.2^\circ\text{C}$ compared to the ground-mounted equivalent.

---

## Fault Scenario 5: Fault Clearance & Restoration

### 1.1 Description
Restores all 200 panels, inverters, and platform sections back to nominal STC operating conditions.

### 1.2 Execution Methods
- **Web UI**: Click **Clear All Active Faults** in the top bar or Fault Injection tab.
- **REST API**:
  ```bash
  curl -X POST http://127.0.0.1:8000/api/simulation/faults \
       -H "Content-Type: application/json" \
       -d '{"action": "clear_faults"}'
  ```

### 1.3 Expected System Response
1. All 200 panel meshes restore to **sapphire blue**.
2. AC power generation returns to rated diurnal output ($100\text{ kWp}$ capacity).
3. Plant health index recovers to **$100.0\%$ (Excellent)**.
4. Active decisions resolve and clear.
