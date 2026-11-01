# Literature Review: Floating Photovoltaic Systems and Cyber-Physical Digital Twins

## 1. Evolution of Floating Photovoltaic (FPV) Systems
Floating solar photovoltaic (FPV) technology has emerged as an attractive alternative to conventional land-intensive ground-mounted solar installations, particularly in regions facing land scarcity or high acquisition costs (Trapani & Millar, 2014; Sahu et al., 2016). FPV plants installed on inland freshwater reservoirs, hydroelectric dams, and irrigation ponds benefit from the natural thermal evaporative cooling provided by the underlying water body (Cazzaniga et al., 2018).

Empirical field trials documented by Liu et al. (2017) and Kam-Thong et al. (2022) demonstrate that solar cell operating temperatures in floating configurations can decrease by 3°C to 10°C relative to adjacent overland installations. Because standard monocrystalline silicon PV cells exhibit a negative power temperature coefficient ($\gamma \approx -0.35\%/^\circ\text{C}$ to $-0.45\%/^\circ\text{C}$), this cooling mechanism leads to measurable electrical yield gains ranging from 2% to 6%. However, FPV assets face hostile operational stressors, including relative humidity near 100%, mooring wave mechanics, bio-fouling, and inaccessible offshore maintenance routes.

---

## 2. Cyber-Physical Systems and Digital Twins in Renewable Energy
The concept of the Digital Twin (DT), formalized by Grieves and Vickers (2017) and standardized under ISO 23247 (2021), represents an integrated virtual representation that mirrors a physical system across its lifecycle through continuous bi-directional synchronization. In renewable energy infrastructure, DT frameworks transcend static supervisory control and data acquisition (SCADA) dashboards by coupling continuous telemetry ingestion with thermodynamic physics models and predictive machine learning (Tao et al., 2019).

Despite growing interest, existing FPV research remains predominantly fragmented: literature either focuses narrowly on empirical thermal fluid dynamics or on high-level IoT dashboard mockups. A comprehensive, open-source Cyber-Physical Digital Twin architecture integrating real-time telemetry streaming, thermodynamic validation, telemetry freshness enforcement, explainable diagnostic decision-making, and unsupervised anomaly detection has remained an unaddressed engineering need.
