# FloatTwin 4.0 - Mathematical Simulation Model Specification

**Document Version:** 1.1 (Step 2 - Core Simulation Engine)  
**Applicable Standard:** IEC 61724-1 (Photovoltaic System Performance Monitoring)  
**System Classification:** Cyber-Physical Digital Twin for Floating Photovoltaic (FPV) Installations  

---

## 1. System Overview & Platform Topology

The simulated floating solar installation is configured with a nameplate DC rating of **100 kWp** deployed on an inland freshwater reservoir.

### 1.1 Structural & Electrical Specifications

| Parameter | Value | Engineering Description |
| :--- | :--- | :--- |
| **Installed Capacity ($P_{STC}$)** | $100.0\text{ kWp}$ ($100,000\text{ W}$) | Total DC array peak capacity under Standard Test Conditions |
| **Total Solar Modules** | $200$ modules | Monocrystalline high-efficiency silicon PV modules |
| **Module Rated Capacity** | $500\text{ Wp}$ | Nameplate peak rating per individual panel |
| **Floating Platforms** | $4$ platform sections | Sections A, B, C, D (50 modules / 25 kWp per section) |
| **Array Topology** | $20$ strings $\times 10$ modules | 5 strings per floating platform section |
| **STC Module $V_{mp}$** | $42.5\text{ V}$ | Maximum power voltage at STC per module |
| **STC Module $I_{mp}$** | $11.76\text{ A}$ | Maximum power current at STC per module |
| **STC Array $V_{mp}$** | $425.0\text{ V}$ | String maximum power voltage ($10 \times 42.5\text{ V}$) |
| **STC Array $I_{mp}$** | $235.2\text{ A}$ | Total array maximum power current ($20 \times 11.76\text{ A}$) |
| **Array Total Area ($A_{array}$)** | $488.0\text{ m}^2$ | Estimated surface footprint ($200 \times 2.44\text{ m}^2$) |
| **Inverter Max Capacity** | $100.0\text{ kW}$ | Central grid-tied MPPT inverter with capacity clipping |
| **Inverter Nominal Efficiency** | $96.0\%$ ($0.96$) | European/CEC weighted efficiency baseline |

---

## 2. Photovoltaic Mathematical Model

### 2.1 DC Power Generation Formulation (IEC 61724-1)

Under normal incident solar irradiance $G$ and effective cell temperature $T_{cell}$, DC output is governed by:

$$P_{DC\_expected} = P_{STC} \times \left( \frac{G}{G_{STC}} \right) \times \left[ 1 + \gamma \times (T_{cell} - T_{STC}) \right]$$

Where:
- $P_{STC} = 100,000\text{ W}$ ($100.0\text{ kWp}$)
- $G = \text{Incident solar irradiance in }\text{W/m}^2$ (range: $0$ to $1200\text{ W/m}^2$)
- $G_{STC} = 1000.0\text{ W/m}^2$ (Standard Test Condition irradiance)
- $\gamma = -0.0038\text{ /}^\circ\text{C}$ (Temperature power coefficient, $-0.38\%/^\circ\text{C}$)
- $T_{cell} = \text{Effective solar cell operating temperature in }^\circ\text{C}$
- $T_{STC} = 25.0^\circ\text{C}$ (Standard cell temperature)

### 2.2 Cell Temperature Estimation (NOCT Approximation)

In ambient open air without active water heat transfer, cell temperature follows the standard Nominal Operating Cell Temperature (NOCT) formulation:

$$T_{cell\_ref} = T_{amb} + \left( \frac{NOCT - 20}{800} \right) \times G$$

Where:
- $T_{amb} = \text{Ambient air dry-bulb temperature in }^\circ\text{C}$
- $NOCT = 45.0^\circ\text{C}$
- For $G = 800\text{ W/m}^2$ and $T_{amb} = 30^\circ\text{C}$:
  $$T_{cell\_ref} = 30 + \left(\frac{45 - 20}{800}\right) \times 800 = 55.0^\circ\text{C}$$

### 2.3 Floating Photovoltaic Thermal Model

Floating solar PV benefits from reservoir evaporative heat-sink dynamics and convective microclimatic cooling:

$$T_{cell\_floating} = \max\left( T_{amb},\; T_{cell\_ref} - \Delta T_{water} - k_{wind} \times \max(0,\; v_{wind} - 1.0) \right)$$

Where:
- $\Delta T_{water} = 5.0^\circ\text{C}$ (Configurable thermal cooling offset)
- $k_{wind} = 0.05\text{ }^\circ\text{C}/(\text{m/s})$ (Convective cooling coefficient)
- $v_{wind} = \text{Local wind speed in }\text{m/s}$
- Resulting cooling offset:
  $$\Delta T_{cooling} = T_{cell\_ref} - T_{cell\_floating}$$

### 2.4 System Losses & Balance-of-System Derating

Total actual DC output power $P_{DC\_actual}$ accounts for system losses and active cyber-physical fault injections:

$$P_{DC\_actual} = \min\left( P_{STC},\; P_{DC\_expected} \times \eta_{degrade} \times \eta_{cap} \times \eta_{irr} \times (1 - L_{BOS}) \right)$$

Where:
- $\eta_{degrade} = \text{Overall module aging / degradation factor}$ (default: $1.0$)
- $\eta_{cap} = \text{Effective capacity ratio}$ from module failures: $\frac{N_{working}}{N_{total}}$
- $\eta_{irr} = \text{Effective irradiance ratio}$ across working modules from partial shading: $\frac{1}{N_{working}} \sum \frac{G_{eff,i}}{G}$
- $L_{BOS} = 0.03$ ($3.0\%$ standard DC wiring, mismatch, and dust loss)
- **Rated Capacity Bound Check:** $P_{DC\_actual} \le 100.0\text{ kW}$ under all conditions.

---

## 3. Inverter Power Conversion & Efficiency Curve

### 3.1 Dynamic Inverter Efficiency Curve

The central inverter models dynamic European/CEC efficiency characteristics as a function of the DC loading ratio:

$$\text{Load Ratio } = \frac{P_{DC}}{P_{inv\_rated}} = \frac{P_{DC}}{100.0\text{ kW}}$$

$$\eta_{inv} = \begin{cases} 
0.0, & P_{DC} < 0.5\text{ kW (Cut-in threshold)} \\
0.96 \times (0.88 + 1.2 \times \text{Load Ratio}), & \text{Load Ratio} < 0.10 \\
0.96, & \text{Load Ratio} \ge 0.10
\end{cases}$$

### 3.2 Inverter Tripping & Power Clipping

$$P_{AC} = \begin{cases}
0.0\text{ kW}, & \text{if Inverter is Tripped (Fault)} \\
\min\left( 100.0\text{ kW},\; P_{DC} \times \eta_{inv} \right), & \text{Normal Operating State}
\end{cases}$$

---

## 4. Daily Energy Accumulation & System Efficiency

### 4.1 Numerical Integration of Energy Generation

Energy generated is integrated using discrete time-steps $\Delta t = 5\text{ s}$ ($dt_{hours} = \frac{5}{3600}\text{ h}$):

$$E_{daily}(t) = \int_0^t P_{AC}(\tau) d\tau = \sum_{k=1}^N P_{AC}[k] \times \left( \frac{\Delta t}{3600} \right)\text{ [kWh]}$$

### 4.2 System Efficiency

Overall conversion efficiency is the ratio of AC output power to total solar power incident on the entire array surface:

$$P_{solar\_in} = \frac{G \times A_{array}}{1000.0}\text{ [kW]}$$

$$\eta_{system} = \begin{cases}
\left( \frac{P_{AC}}{P_{solar\_in}} \right) \times 100.0\%, & P_{solar\_in} > 0.1\text{ kW} \\
0.0\%, & \text{Nighttime / Dark}
\end{cases}$$

---

## 5. Fault Injection Subsystem

| Fault Mechanism | Physical Implementation | Electrical Telemetry Impact |
| :--- | :--- | :--- |
| **Panel Failure** | Discrete failure of $N$ modules ($0$ to $200$) | Capacity factor $\eta_{cap} = \frac{200 - N}{200}$. Failed modules produce $0\text{ W}$. Array DC current and power drop proportionally. Platform section reflects count. |
| **Partial Shading** | Specific modules or platform section shaded by factor $S \in [0, 1]$ | Working modules in shaded section receive $G \times (1 - S)$. Effective irradiance $\eta_{irr}$ drops, derating array DC power. |
| **Inverter Trip** | Simulated IGBT over-temperature or grid trip | Forces $P_{AC} = 0.0\text{ kW}$ and inverter efficiency $= 0.0\%$, while DC voltage remains on bus. |
| **Sensor Malfunction** | Offset biases injected into sensor measurements | Injects measurement drift ($\Delta G, \Delta T_{amb}, \Delta T_{cell}, \Delta v_{wind}$). |
