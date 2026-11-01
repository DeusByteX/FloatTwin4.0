# Research Methodology: FloatTwin 4.0 Cyber-Physical Framework

## 1. Mathematical Modeling Methodology
The simulation engine models a 100 kWp floating solar photovoltaic array comprising 200 monocrystalline modules (500 Wp each) arranged in 10 parallel strings of 20 series modules.

### 1.1 Solar DC Power Derating
$$P_{DC} = P_{STC} \times \left(\frac{G}{G_{STC}}\right) \times [1 + \gamma (T_{cell} - T_{STC})]$$
where $P_{STC} = 100\text{ kW}$, $G_{STC} = 1000\text{ W/m}^2$, $T_{STC} = 25^\circ\text{C}$, and $\gamma = -0.0038/^\circ\text{C}$.

### 1.2 Thermal Heat Sink Modeling
Cell operating temperature is evaluated via the Nominal Operating Cell Temperature (NOCT) formulation:
$$T_{cell, ref} = T_{amb} + \left(\frac{\text{NOCT} - 20}{800}\right) G$$
For the floating asset, the effective operating temperature incorporates the reservoir evaporative cooling offset $\Delta T_{water}$:
$$T_{cell, floating} = T_{cell, ref} - [\Delta T_{water} + k_w \cdot \max(0, v_{wind} - 1)]$$

### 1.3 Inverter Power Conversion and Clipping
$$P_{AC} = \min\left(P_{rated}, P_{DC} \times \eta_{inv}\right)$$
where $P_{rated} = 100\text{ kW}$ and $\eta_{inv}$ is dynamically derated at low loading ratios.

---

## 2. Digital Twin Synchronization Methodology
The state machine implements a strict monotonicity constraint on incoming telemetry timestamps:
$$\tau_{incoming} > \tau_{HWM}$$
If an incoming packet exhibits $\tau_{incoming} \le \tau_{HWM}$, it is rejected as stale and logged. If no telemetry is ingested for $\Delta t > t_{stale}$ (15s), the twin automatically transitions to `STALE_TELEMETRY`.
