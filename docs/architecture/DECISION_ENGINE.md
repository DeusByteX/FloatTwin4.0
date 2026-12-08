# FloatTwin 4.0 — Real-Time Decision Engine Specification

## 1. Overview & Decision-Making Philosophy

The **FloatTwin 4.0 Real-Time Decision Engine** (`digital_twin/decision_engine.py`) continuously evaluates the synchronized state of the floating solar plant against physical, thermodynamic, and electrical boundaries. It generates explainable, actionable predictive maintenance recommendations to prevent equipment degradation, minimize generation losses, and ensure plant safety.

### Principles:
1. **100% Explainable**: Every decision references physical laws (e.g. single-diode PV model, Joule heating, bridge efficiency) and observable measurements. No black-box AI claims.
2. **Deterministic Confidence ($1.0$)**: Decisions derived from verified physical boundary violations have full deterministic certainty.
3. **Context-Aware Suppression**: Prevents false alarms during natural microclimatic events (e.g., zero power generation at night when $G < 50\text{ W/m}^2$ does not trigger equipment outage alarms).
4. **Actionable Guidance**: Every recommendation provides specific, practical remediation steps for solar field technicians.

---

## 2. The 7 Production Decision Scenarios

```text
Decision Scenarios
├── Scenario 1: Panel Failure Detection
├── Scenario 2: Partial Shading Detection
├── Scenario 3: Abnormally High Panel Temperature
├── Scenario 4: Inverter Protective Trip
├── Scenario 5: Reduced Power Generation (Unexplained Deficit)
├── Scenario 6: Telemetry Staleness / Communication Dropout
└── Scenario 7: Platform Generation Asymmetry
```

---

### Scenario 1: Panel Failure Detection
- **Trigger**: Panel marked `is_failed == True` (0 W output under daylight conditions).
- **Affected Asset**: Specific panel ID (e.g., `PANEL_005`).
- **Severity**: `CRITICAL`.
- **Detected Condition**: Open-circuit panel fault resulting in zero current contribution ($0.0\text{ W}$).
- **Supporting Measurements**: `panel_id`, `platform_id`, `operating_dc_power_w=0.0`, `rated_wp=500.0`.
- **Recommended Action**: *"Inspect or replace the affected panel ({panel_id}) on {platform_id}."*
- **Reason**: Internal bypass diode failure, localized interconnect fracture, or junction box open-circuit.

### Scenario 2: Partial Shading Detection
- **Trigger**: Panel or platform experiencing photon attenuation ($0.0 < \text{shade\_factor} \le 1.0$).
- **Affected Asset**: Platform ID (e.g., `PLATFORM_B`).
- **Severity**: `WARNING`.
- **Detected Condition**: Partial shading derating active generation across $N$ modules.
- **Supporting Measurements**: `platform_id`, `shaded_modules_count`, `affected_modules`, `platform_dc_power_kw`.
- **Recommended Action**: *"Investigate debris, shading or environmental obstruction on {platform_id}."*
- **Reason**: Bird soiling, algae/weed accumulation on pontoon edge, localized cloud cover, or floating debris.

### Scenario 3: Abnormally High Panel Temperature
- **Trigger**: Cell operating temperature $T_{\text{cell}} \ge 65.0^\circ\text{C}$ (Threshold: `cell_temp_warning_c`).
- **Affected Asset**: `ELEC_01`.
- **Severity**: `WARNING` ($65^\circ\text{C} \le T < 75^\circ\text{C}$) or `CRITICAL` ($T \ge 75^\circ\text{C}$).
- **Detected Condition**: Cell temperature exceeds safety threshold, degrading power output.
- **Supporting Measurements**: `cell_temperature_c`, `ambient_temperature_c`, `water_temperature_c`, `cooling_offset_c`.
- **Recommended Action**: *"Inspect thermal conditions and cooling performance; verify pontoon underside water contact and ventilation."*
- **Reason**: Insufficient water contact, obstructed air ventilation channels beneath pontoon structure, or extreme microclimatic heat.

### Scenario 4: Inverter Protective Trip
- **Trigger**: Central inverter reporting `is_tripped == True`.
- **Affected Asset**: `INV_001`.
- **Severity**: `CRITICAL`.
- **Detected Condition**: Inverter protective trip active; AC grid feed-in is completely isolated ($0.0\text{ kW}$).
- **Supporting Measurements**: `is_tripped=True`, `dc_input_power_kw`, `ac_output_power_kw=0.0`, `rated_capacity_kw=100.0`.
- **Recommended Action**: *"Investigate inverter protection and electrical conditions; inspect IGBT module, DC bus overvoltage, and AC grid disconnect breaker."*
- **Reason**: Over-temperature protection, DC ground fault, or grid synchronization frequency deviation.

### Scenario 5: Reduced Power Generation (Unexplained Deficit)
- **Trigger**: Observed DC power is $\ge 15.0\%$ below theoretical expected yield with unexplained residual $> 5.0\text{ kW}$ under daylight conditions ($G \ge 200\text{ W/m}^2$).
- **Affected Asset**: `FLOATTWIN_001`.
- **Severity**: `WARNING` ($15\% \le \text{deficit} < 25\%$) or `CRITICAL` ($\text{deficit} \ge 25\%$).
- **Detected Condition**: Actual DC output is significantly below theoretical yield.
- **Supporting Measurements**: `expected_dc_kw`, `actual_dc_kw`, `deficit_kw`, `deficit_pct`, `unexplained_residual_kw`.
- **Recommended Action**: *"Compare irradiance, temperature, shading and electrical losses; perform string testing and thermography."*
- **Reason**: Generation shortfall exceeds documented environmental and temperature losses, pointing to undetected electrical leakage or module degradation.

### Scenario 6: Communication Failure / Stale Telemetry
- **Trigger**: Staleness watchdog detects no new telemetry for $> 10.0\text{ s}$ (`stale_timeout_s`).
- **Affected Asset**: `COMM_01`.
- **Severity**: `WARNING`.
- **Detected Condition**: Telemetry stream interrupted or stale.
- **Supporting Measurements**: `twin_status="STALE_TELEMETRY"`, `stale_timeout_s=10.0`, `comm_status="STALE"`.
- **Recommended Action**: *"Inspect the relevant network or sensor connection; check MQTT broker status and telemetry gateway process."*
- **Reason**: Loss of MQTT connection, publisher daemon crash, or network interface failure.

### Scenario 7: Platform Generation Asymmetry
- **Trigger**: One floating platform generation is $\ge 25\%$ lower than peer platform average under daylight ($G \ge 200\text{ W/m}^2$).
- **Affected Asset**: Platform ID (e.g., `PLATFORM_B`).
- **Severity**: `WARNING`.
- **Detected Condition**: Subarray generation is asymmetrical compared to other 3 identical platforms.
- **Supporting Measurements**: `platform_id`, `platform_power_kw`, `peer_average_kw`, `deviation_pct`, `all_platforms_kw`.
- **Recommended Action**: *"Investigate the affected platform ({platform_id}) and compare its performance with the other platforms."*
- **Reason**: Structural tilting, mooring line loosening, string disconnect, or localized bird soiling.
