# FloatTwin 4.0 - Experimental Results and Comparative Analysis

## 1. Experimental Overview
Ten reproducible 24-hour simulation experiments (17,280 five-second steps per scenario, 172,800 data points total) were conducted using the deterministic FloatTwin 4.0 Cyber-Physical simulation framework.

---

## 2. Quantitative Benchmark Results

| Scenario ID | Scenario Description | Daily AC Energy ($kWh$) | Reference Yield ($kWh$) | Performance Ratio ($PR$) | Peak AC Power ($kW$) | Peak Cell Temp ($^\circ C$) | Avg Cooling Offset ($^\circ C$) |
|---|---|---|---|---|---|---|---|
| **EXP01** | Normal Sunny Baseline | 653.28 | 763.78 | 0.8553 | 85.10 | 63.80 | 2.45 |
| **EXP02** | Cloudy Weather (Variable $G$) | 416.21 | 471.61 | 0.8825 | 78.81 | 60.80 | 2.33 |
| **EXP03** | High Ambient Temp (+12°C Heatwave) | 619.84 | 763.78 | 0.8115 | 80.57 | 75.80 | 2.45 |
| **EXP04** | Elevated Water Temp (+8°C Reservoir) | 644.98 | 763.78 | 0.8445 | 83.96 | 66.80 | 1.06 |
| **EXP05** | Ground-Mounted Reference | 638.92 | 763.78 | 0.8365 | 83.13 | 69.06 | 0.00 |
| **EXP06** | Simulated Panel Degradation (-25%) | 489.86 | 763.78 | 0.6414 | 63.83 | 63.80 | 2.45 |
| **EXP07** | Inverter Efficiency Loss (-15%) | 555.29 | 763.78 | 0.7270 | 72.34 | 63.80 | 2.45 |
| **EXP08** | Communication Interruption (Drop) | 653.28 | 763.78 | 0.8553 | 85.10 | 63.80 | 2.45 |
| **EXP09** | Communication Loss & Recovery | 653.28 | 763.78 | 0.8553 | 85.10 | 63.80 | 2.45 |
| **EXP10** | Combined Severe Abnormalities | 355.33 | 568.99 | 0.6245 | 47.23 | 64.12 | 2.40 |

---

## 3. Scientific Insights

### 3.1 Thermodynamic Comparison: Floating vs Ground PV (EXP01 vs EXP05)
- Under identical solar irradiance (peak 1000 $W/m^2$) and identical ambient conditions, the floating PV system exhibited a peak operating cell temperature of **$63.80^\circ C$** compared to **$69.06^\circ C$** for the ground-mounted reference installation.
- The resulting cooling advantage of **$5.26^\circ C$** reduced the thermal derating losses ($\gamma = -0.38\%/^\circ C$).
- Over a 24-hour diurnal cycle, the floating system delivered **$653.28\ kWh$** versus **$638.92\ kWh$** for ground-mounted PV—a net yield gain of **$+14.36\ kWh$ (+2.25%)**.

### 3.2 Impact of Reservoir Thermal Dynamics (EXP04)
- When reservoir water temperature elevated by $+8^\circ C$, the evaporative heat-sink capacity was curtailed, reducing average cooling offset from $2.45^\circ C$ to $1.06^\circ C$. Consequently, generation decreased by $8.30\ kWh$.

### 3.3 Diagnostic Triage Under Fault Conditions (EXP06 & EXP07)
- In EXP06 (panel soiling/degradation), the decision engine identified a continuous power deficit $\Delta P \approx 25\%$, triggering **`DEC_PERF_0001: CRITICAL_POWER_DEFICIT`** with the recommendation to dispatch drone thermography.
- In EXP07 (inverter bridge loss), conversion efficiency dropped below $88\%$, triggering **`DEC_INV_0001: INVERTER_EFFICIENCY_DEGRADATION`** recommendating cooling filter and IGBT inspection.
- The rule engine successfully isolated both equipment faults without false positives during early morning and late evening low-irradiance periods ($G < 50\ W/m^2$).

### 3.4 Telemetry Freshness & Communication Resilience (EXP08 & EXP09)
- In EXP09, network telemetry was interrupted between 30% and 60% of timeline. The state manager successfully flagged the state as **`STALE_TELEMETRY`** after 15 seconds of inactivity and restored **`ONLINE`** status without data corruption upon reconnect.
