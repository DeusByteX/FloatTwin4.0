# Identified Research Gaps and Research Questions

## 1. Identified Research Gaps

### Gap 1: Absence of Integrated Cyber-Physical Digital Twin Architecture for FPV
Existing literature either investigates thermodynamic cooling via small-scale physical pilots or analyzes industrial IoT telemetry architectures in isolation. There is an absence of an end-to-end reproducible software framework that mathematically couples diurnal solar modeling, water-cooling thermodynamics, asynchronous MQTT message brokering, telemetry orchestration, and stateful virtual entity synchronization.

### Gap 2: Lack of Stale Telemetry and Out-of-Order Rejection Guards
Most renewable energy SCADA systems naively overwrite virtual state variables with whatever packet arrives last over the network, leading to out-of-order replay artifacts during network reconnections. A formalized high-water mark timestamp guard and telemetry freshness watchdog has not been rigorously benchmarked in FPV operational monitoring.

### Gap 3: False-Alarm Susceptibility in Solar Anomaly Detection
Rule-based and machine-learning anomaly detectors frequently generate false alarms during low-irradiance transitions (dawn, dusk, dense cloud cover) because zero or minimal generation mimics string fault conditions. An explainable decision-making engine that suppresses low-irradiance false positives while isolating equipment degradation is lacking.

---

## 2. Research Questions (RQ)
- **RQ1**: How can a Cyber-Physical Digital Twin mathematically decouple and synchronize physical floating PV farm dynamics with virtual twin state representations over an asynchronous MQTT messaging bus?
- **RQ2**: What quantitative electrical and thermal advantages does an evaporative cooling model ($\Delta T_{water}$) provide across varying reservoir ambient conditions compared to ground-mounted reference installations?
- **RQ3**: How effectively can an explainable rule engine and unsupervised Isolation Forest detect and classify equipment faults (panel degradation, inverter efficiency loss) while avoiding false-positive alarms under low solar irradiance?
