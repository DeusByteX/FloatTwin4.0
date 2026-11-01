# FloatTwin 4.0 — Asset Health Monitoring & Scoring Model

## 1. Overview & Classification Schema

The FloatTwin 4.0 Asset Health Monitoring Engine computes continuous numerical health scores ($0.0 - 100.0$) for every component across the 100 kWp floating solar plant. Health scores translate directly into actionable operational classifications and explainable reasoning strings.

### Health Classification Schema:
| Numerical Score ($H$) | Classification | Status Representation | Operational Implication |
| :---: | :---: | :---: | :--- |
| **90.0 – 100.0** | **Excellent** | `NORMAL` (Green) | System operating at full nominal performance. |
| **75.0 – 89.9** | **Good** | `NORMAL` (Cyan) | Minor atmospheric or thermal derating; normal operation. |
| **50.0 – 74.9** | **Warning** | `WARNING` (Amber) | Degradation detected (partial shading, module failure, elevated temp). |
| **25.0 – 49.9** | **Poor** | `CRITICAL` (Orange) | Multiple component failures or communication loss. |
| **0.0 – 24.9** | **Critical** | `CRITICAL` (Red) | Inverter trip, open-circuit array disconnection, or major outage. |

> [!NOTE]
> These initial thresholds represent configurable engineering assumptions designed for floating PV plant operations and can be tuned based on site-specific operational data.

---

## 2. Asset-Specific Health Scoring Equations

### 2.1 Solar Panels ($PANEL\_001 \dots PANEL\_200$)
$$H_{\text{panel}} = \begin{cases} 
0.0 & \text{if } \text{is\_failed} == \text{True} \ (\text{Open-Circuit Failure}) \\
\max(20.0, 100.0 \cdot (1 - S)) & \text{if } S > 0 \ (\text{Partial Shading with factor } S) \\
100.0 & \text{otherwise (Nominal)}
\end{cases}$$

- **Failed Panel ($H = 0.0$)**: Generates reason: *"Open-circuit panel fault: 0 W power output."*
- **Shaded Panel ($H = 50.0$ for $S = 0.5$)**: Generates reason: *"Partial shading derating module output by 50%."*

### 2.2 Floating Platform Subarrays ($PLATFORM\_A \dots PLATFORM\_D$)
Platforms house 50 modules ($25\text{ kWp}$) each. Health drops in proportion to failed and shaded modules:
$$H_{\text{platform}} = \max\left(0.0, 100.0 - \left(\frac{N_{\text{failed}}}{50} \cdot 100.0\right) - \left(\frac{N_{\text{shaded}}}{50} \cdot 50.0\right)\right)$$

If platform protective status is tripped (`status == 'faulted'`), $H_{\text{platform}}$ is capped at $20.0$.

### 2.3 Central Inverter ($INV\_001$)
$$H_{\text{inverter}} = \begin{cases}
0.0 & \text{if } \text{is\_tripped} == \text{True} \\
50.0 & \text{if } \eta_{\text{inv}} < 0.88 \text{ and } P_{\text{DC}} > 15.0\text{ kW} \\
98.0 & \text{otherwise (Nominal)}
\end{cases}$$

### 2.4 Environmental Sensors ($ENV\_01$)
$$H_{\text{sensor}} = \begin{cases}
0.0 & \text{if telemetry is STALE} \\
20.0 & \text{if } G < 0 \text{ or } G > 1500\text{ W/m}^2 \\
100.0 & \text{otherwise (Nominal)}
\end{cases}$$

### 2.5 Communications Gateway ($COMM\_01$)
$$H_{\text{comm}} = \begin{cases}
0.0 & \text{if OFFLINE} \\
20.0 & \text{if STALE } (t_{\text{elapsed}} > 10\text{ s}) \\
100.0 & \text{if CONNECTED}
\end{cases}$$

---

## 3. Farm Composite Health Score

The overall floating farm health score $H_{\text{farm}}$ is calculated as a weighted composite:
$$H_{\text{farm}} = 0.35 \cdot \bar{H}_{\text{panels}} + 0.25 \cdot \bar{H}_{\text{platforms}} + 0.25 \cdot H_{\text{inverter}} + 0.15 \cdot \bar{H}_{\text{sensors \& comms}}$$

Where:
- $\bar{H}_{\text{panels}} = \frac{1}{200} \sum_{i=1}^{200} H_{\text{panel}, i}$
- $\bar{H}_{\text{platforms}} = \frac{1}{4} \sum_{p=1}^{4} H_{\text{platform}, p}$
- $\bar{H}_{\text{sensors \& comms}} = \frac{H_{\text{env}} + H_{\text{comm}}}{2}$

### Explainability Output
The composite calculation dynamically compiles human-readable justifications, such as:
- *"Inverter protective trip or severe conversion degradation active."*
- *"One or more floating platforms experiencing module failures or cloud shading."*
- *"5 open-circuit failed panel(s) derating array."*
- *"All floating PV subsystems operating at peak nominal capacity."*
