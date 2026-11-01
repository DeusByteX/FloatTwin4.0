# FloatTwin 4.0 — Performance Deviation Analysis & Loss Attribution

## 1. Overview & Theoretical Framework

The **FloatTwin 4.0 Performance Deviation Analysis Engine** isolates and quantifies why actual generation deviates from nominal installed capacity. Rather than treating all generation shortfalls as equipment failures, the engine rigorously distinguishes between natural environmental variations, thermodynamic temperature derating, localized cloud/debris shading, module outages, and electrical conversion losses.

---

## 2. Mathematical Formulations

### 2.1 Unshaded Theoretical Expected DC Power ($P_{\text{DC,exp}}$)
Based on standard photovoltaic thermodynamics:
$$P_{\text{DC,exp}} = P_{\text{STC}} \cdot \left(\frac{G_{\text{POA}}}{G_{\text{STC}}}\right) \cdot \left[1 + \gamma \cdot (T_{\text{cell}} - T_{\text{STC}})\right] \cdot \eta_{\text{loss}}$$

Where:
- $P_{\text{STC}} = 100.0\text{ kWp}$ (200 modules $\times 500\text{ Wp}$).
- $G_{\text{POA}}$: Plane-of-Array solar irradiance in $\text{W/m}^2$.
- $G_{\text{STC}} = 1000\text{ W/m}^2$.
- $\gamma = -0.0035\text{ /}^\circ\text{C}$ (Temperature coefficient of maximum power).
- $T_{\text{cell}}$: Measured PV cell temperature in $^\circ\text{C}$.
- $T_{\text{STC}} = 25.0^\circ\text{C}$.
- $\eta_{\text{loss}} = 0.97$ (Baseline DC wiring, mismatch, and soiling allowance).

### 2.2 Expected AC Power ($P_{\text{AC,exp}}$)
$$P_{\text{AC,exp}} = P_{\text{DC,exp}} \cdot \eta_{\text{inv,nom}}$$
Where $\eta_{\text{inv,nom}} = 0.96$ (Nominal central inverter conversion efficiency).

### 2.3 Plant Performance Ratio ($\text{PR}$)
$$\text{PR} = \frac{P_{\text{AC,actual}}}{P_{\text{STC}} \cdot \left(\frac{G_{\text{POA}}}{G_{\text{STC}}}\right)}$$

---

## 3. Root-Cause Loss Decomposition

The total power deficit $\Delta P = P_{\text{DC,exp}} - P_{\text{DC,actual}}$ is decomposed into distinct physical loss buckets:

$$\Delta P = \Delta P_{\text{failure}} + \Delta P_{\text{shading}} + \Delta P_{\text{residual}}$$

### 3.1 Module Failure Losses ($\Delta P_{\text{failure}}$)
When $N_{\text{failed}}$ modules suffer open-circuit or internal bypass failures:
$$\Delta P_{\text{failure}} = N_{\text{failed}} \cdot \left(\frac{P_{\text{DC,exp}}}{200}\right)$$

### 3.2 Shading Losses ($\Delta P_{\text{shading}}$)
For each partially shaded module $i$ with attenuation factor $S_i \in (0.0, 1.0]$:
$$\Delta P_{\text{shading}} = \sum_{i \in \text{shaded}} S_i \cdot \left(\frac{P_{\text{DC,exp}}}{200}\right)$$

### 3.3 Thermal Derating Losses ($\Delta P_{\text{thermal}}$)
The thermal power reduction relative to ideal STC ($25^\circ\text{C}$ cell temperature):
$$\Delta P_{\text{thermal}} = \max\left(0, P_{\text{STC}} \cdot \left(\frac{G_{\text{POA}}}{G_{\text{STC}}}\right) \cdot \eta_{\text{loss}} - P_{\text{DC,exp}}\right)$$

### 3.4 Inverter Losses ($\Delta P_{\text{inverter}}$)
Power dissipated as heat across the inverter semiconductor bridge:
$$\Delta P_{\text{inverter}} = \max(0, P_{\text{DC,actual}} - P_{\text{AC,actual}})$$

### 3.5 Unexplained Residual Deficit ($\Delta P_{\text{residual}}$)
$$\Delta P_{\text{residual}} = \max\left(0, \Delta P - (\Delta P_{\text{failure}} + \Delta P_{\text{shading}})\right)$$

> [!IMPORTANT]
> If $\Delta P_{\text{residual}} > 5.0\text{ kW}$ while irradiance $G \ge 200\text{ W/m}^2$, the Decision Engine automatically raises a **Reduced Power Generation** advisory recommending string IV-curve tracing and drone infrared thermography inspection.

---

## 4. Platform-Wise Generation Asymmetry

For each of the 4 platforms (A, B, C, D):
$$P_{\text{plat,exp}} = \frac{P_{\text{DC,exp}}}{4}$$
$$\Delta P_{\text{plat}} = \max(0, P_{\text{plat,exp}} - P_{\text{plat,actual}})$$
$$\text{Dev}_{\text{plat}, \%} = \frac{\Delta P_{\text{plat}}}{P_{\text{plat,exp}}} \cdot 100\%$$

If any platform's output deviates by $\ge 25\%$ from the peer platform average, Decision Scenario 7 flags platform asymmetry, alerting the operations team to inspect pontoon moorings, structural tilt, or localized algae fouling.
