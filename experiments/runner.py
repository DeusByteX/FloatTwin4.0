"""
FloatTwin 4.0 - Master Experimental Validation and Research Benchmark Runner.
Executes all 10 experimental scenarios, persists raw telemetry to CSV, computes
scientific performance metrics, and plots publication-quality figures for the IEEE manuscript.
"""
from datetime import datetime, timezone
from pathlib import Path
import sys
from typing import Dict, Any, List

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
import matplotlib
matplotlib.use("Agg")  # Headless backend for automated plot rendering
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from config.loader import load_simulation_config
from simulation.simulator import FloatTwinSimulator, SimulationTelemetryPoint
from simulation.scenarios import ScenarioType
from analytics.anomaly_detection import IsolationForestAnomalyDetector, generate_ml_benchmark_datasets
from analytics.metrics import calculate_confusion_matrix
from utils.logger import setup_logger

logger = setup_logger("experiment_runner")

RESULTS_DIR = Path("experiments/results")
EXPORTS_DIR = Path("experiments/exports")
FIGURES_DIR = Path("research/figures")

RESULTS_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
FIGURES_DIR.mkdir(parents=True, exist_ok=True)


class ExperimentRunner:
    """Executes the 10 benchmark experimental scenarios and produces research artifacts."""

    def __init__(self, duration_hours: float = 24.0, random_seed: int = 42):
        self.duration_hours = duration_hours
        self.random_seed = random_seed
        self.config = load_simulation_config()

    def run_all_experiments(self) -> pd.DataFrame:
        """Executes all 10 scenarios sequentially and returns comparison table."""
        summary_rows: List[Dict[str, Any]] = []

        scenarios = [
            ScenarioType.EXP01_NORMAL_SUNNY,
            ScenarioType.EXP02_CLOUDY_VARIABLE,
            ScenarioType.EXP03_HIGH_AMBIENT_TEMP,
            ScenarioType.EXP04_ELEVATED_WATER_TEMP,
            ScenarioType.EXP05_FLOATING_VS_GROUND,
            ScenarioType.EXP06_PANEL_DEGRADATION,
            ScenarioType.EXP07_INVERTER_EFFICIENCY_LOSS,
            ScenarioType.EXP08_COMMUNICATION_INTERRUPTION,
            ScenarioType.EXP09_COMMUNICATION_RECOVERY,
            ScenarioType.EXP10_COMBINED_ABNORMALITIES,
        ]

        logger.info(f"Starting execution of all {len(scenarios)} experimental scenarios...")

        for sc in scenarios:
            run_id = f"EXP_{sc.value.upper()}"
            sim = FloatTwinSimulator(
                config=self.config,
                scenario_type=sc,
                run_id=run_id,
                start_hour=6.0,  # 06:00 sunrise start
            )
            sim.reset(new_seed=self.random_seed)

            records = sim.run_simulation(duration_hours=self.duration_hours)
            csv_path = RESULTS_DIR / f"{sc.value}.csv"
            sim.export_to_csv(records, csv_path)

            df = pd.DataFrame([pt.__dict__ for pt in records])

            # Calculate statistical summary
            total_energy_kwh = df["cumulative_energy_kwh"].iloc[-1]
            ref_yield_kwh = df["reference_yield_kwh"].iloc[-1]
            final_pr = df["performance_ratio"].iloc[-1]
            max_ac_kw = df["ac_output_power_kw"].max()
            max_cell_temp = df["cell_temperature_c"].max()
            avg_cooling_offset = df["cooling_offset_c"].mean()
            clipping_hours = (df["is_clipping"].sum() * self.config.simulation.time_step_seconds) / 3600.0

            summary_rows.append({
                "scenario_id": sc.value,
                "run_id": run_id,
                "total_energy_kwh": round(total_energy_kwh, 2),
                "ref_yield_kwh": round(ref_yield_kwh, 2),
                "performance_ratio": round(final_pr, 4),
                "peak_ac_kw": round(max_ac_kw, 2),
                "max_cell_temp_c": round(max_cell_temp, 2),
                "avg_cooling_offset_c": round(avg_cooling_offset, 2),
                "inverter_clipping_hours": round(clipping_hours, 3),
            })

        summary_df = pd.DataFrame(summary_rows)
        summary_csv = EXPORTS_DIR / "experimental_summary.csv"
        summary_df.to_csv(summary_csv, index=False)
        logger.info(f"Saved experimental benchmark comparison summary to {summary_csv}")
        return summary_df

    def generate_research_figures(self):
        """Generates all 5 IEEE publication-quality figures."""
        logger.info("Generating publication figures in research/figures/...")

        plt.rcParams.update({
            "font.family": "serif",
            "font.size": 10,
            "axes.labelsize": 11,
            "axes.titlesize": 11,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.fontsize": 9,
            "figure.titlesize": 12,
        })

        # Load datasets
        df_normal = pd.read_csv(RESULTS_DIR / "exp01_normal_sunny.csv")
        df_ground = pd.read_csv(RESULTS_DIR / "exp05_floating_vs_ground.csv")
        df_degraded = pd.read_csv(RESULTS_DIR / "exp06_panel_degradation.csv")
        df_cloudy = pd.read_csv(RESULTS_DIR / "exp02_cloudy_variable.csv")
        df_comm = pd.read_csv(RESULTS_DIR / "exp09_communication_recovery.csv")

        hours = df_normal["elapsed_seconds"] / 3600.0 + 6.0  # hour of day

        # -------------------------------------------------------------
        # Figure 1: Floating vs. Ground-Mounted PV Thermal Advantage
        # -------------------------------------------------------------
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(7, 5), sharex=True)

        ax1.plot(hours, df_ground["cell_temperature_c"], "r--", label="Ground Reference $T_{cell}$ (°C)", linewidth=1.5)
        ax1.plot(hours, df_normal["cell_temperature_c"], "b-", label="Floating PV $T_{cell}$ (°C)", linewidth=1.5)
        ax1.plot(hours, df_normal["ambient_temperature_c"], "g:", label="Ambient Temp (°C)", linewidth=1.2)
        ax1.set_ylabel("Temperature (°C)")
        ax1.set_title("(a) Photovoltaic Cell Thermal Profile: Floating vs. Ground Reference")
        ax1.grid(True, linestyle="--", alpha=0.6)
        ax1.legend(loc="upper left")

        ax2.plot(hours, df_ground["ac_output_power_kw"], "r--", label="Ground Reference AC Power (kW)", linewidth=1.5)
        ax2.plot(hours, df_normal["ac_output_power_kw"], "b-", label="Floating PV AC Power (kW)", linewidth=1.5)
        ax2.set_xlabel("Local Solar Time (Hours)")
        ax2.set_ylabel("AC Power (kW)")
        ax2.set_title("(b) Consequential Generation Gain from Evaporative Cooling")
        ax2.grid(True, linestyle="--", alpha=0.6)
        ax2.legend(loc="upper left")

        plt.tight_layout()
        fig1_path = FIGURES_DIR / "fig1_floating_vs_ground_thermal.png"
        plt.savefig(fig1_path, dpi=300)
        plt.close()
        logger.info(f"Generated Figure 1: {fig1_path}")

        # -------------------------------------------------------------
        # Figure 2: Diurnal Solar Irradiance, Generation & Inverter Curves
        # -------------------------------------------------------------
        fig, ax1 = plt.subplots(figsize=(7, 3.8))
        color = "tab:orange"
        ax1.set_xlabel("Local Solar Time (Hours)")
        ax1.set_ylabel("Solar Irradiance ($W/m^2$)", color=color)
        line1 = ax1.plot(hours, df_normal["solar_irradiance_w_m2"], color=color, label="Solar Irradiance ($W/m^2$)", linewidth=1.5)
        ax1.tick_params(axis="y", labelcolor=color)
        ax1.grid(True, linestyle="--", alpha=0.5)

        ax2 = ax1.twinx()
        color = "tab:blue"
        ax2.set_ylabel("Electrical Power (kW)", color=color)
        line2 = ax2.plot(hours, df_normal["dc_power_kw"], color="tab:green", linestyle="--", label="Array DC Power (kW)", linewidth=1.5)
        line3 = ax2.plot(hours, df_normal["ac_output_power_kw"], color=color, label="Inverter AC Output (kW)", linewidth=1.5)
        ax2.tick_params(axis="y", labelcolor=color)

        lines = line1 + line2 + line3
        labels = [l.get_label() for l in lines]
        ax1.legend(lines, labels, loc="upper right")
        plt.title("Diurnal Irradiance, DC Generation, and AC Grid Export (100 kWp Plant)")
        plt.tight_layout()
        fig2_path = FIGURES_DIR / "fig2_diurnal_power_and_irradiance.png"
        plt.savefig(fig2_path, dpi=300)
        plt.close()
        logger.info(f"Generated Figure 2: {fig2_path}")

        # -------------------------------------------------------------
        # Figure 3: Fault Anomaly Detection - Panel Degradation & Deficit
        # -------------------------------------------------------------
        fig, ax = plt.subplots(figsize=(7, 3.8))
        ax.plot(hours, df_degraded["expected_dc_power_kw"], "k--", label="Expected Theoretical Power (kW)", linewidth=1.5)
        ax.plot(hours, df_degraded["dc_power_kw"], "r-", label="Degraded Actual Power (kW)", linewidth=1.5)
        ax.fill_between(
            hours,
            df_degraded["dc_power_kw"],
            df_degraded["expected_dc_power_kw"],
            color="red",
            alpha=0.25,
            label="Quantified Power Deficit ($\Delta P$)",
        )
        ax.set_xlabel("Local Solar Time (Hours)")
        ax.set_ylabel("DC Power (kW)")
        ax.set_title("Quantified Performance Deficit During Injected Panel Degradation (EXP06)")
        ax.grid(True, linestyle="--", alpha=0.6)
        ax.legend(loc="upper right")
        plt.tight_layout()
        fig3_path = FIGURES_DIR / "fig3_anomaly_degradation_deficit.png"
        plt.savefig(fig3_path, dpi=300)
        plt.close()
        logger.info(f"Generated Figure 3: {fig3_path}")

        # -------------------------------------------------------------
        # Figure 4: Digital Twin Synchronization & Comm Interruption Recovery
        # -------------------------------------------------------------
        fig, ax = plt.subplots(figsize=(7, 3.8))
        ax.plot(hours, df_comm["mqtt_active"].astype(int), "b-", label="Network Link (1=Online, 0=Dropped)", linewidth=1.5)
        ax.plot(hours, df_comm["performance_ratio"], "g--", label="Performance Ratio ($PR$)", linewidth=1.5)
        ax.axvspan(hours.iloc[int(len(hours)*0.30)], hours.iloc[int(len(hours)*0.60)], color="red", alpha=0.15, label="Interruption Window")
        ax.set_xlabel("Local Solar Time (Hours)")
        ax.set_ylabel("Status / Performance Ratio")
        ax.set_title("Digital Twin Communication Loss & Automatic State Recovery (EXP09)")
        ax.grid(True, linestyle="--", alpha=0.6)
        ax.legend(loc="lower right")
        plt.tight_layout()
        fig4_path = FIGURES_DIR / "fig4_twin_synchronization_latency.png"
        plt.savefig(fig4_path, dpi=300)
        plt.close()
        logger.info(f"Generated Figure 4: {fig4_path}")

        # -------------------------------------------------------------
        # Figure 5: Machine Learning Confusion Matrix (Isolation Forest)
        # -------------------------------------------------------------
        train_df, test_df, ground_truth = generate_ml_benchmark_datasets()
        detector = IsolationForestAnomalyDetector(contamination=0.20, random_state=42)
        detector.fit(train_df)
        preds = detector.predict(test_df)
        cm = calculate_confusion_matrix(ground_truth, preds.tolist())

        cm_matrix = np.array([[cm["TN"], cm["FP"]], [cm["FN"], cm["TP"]]])
        fig, ax = plt.subplots(figsize=(5, 4))
        cax = ax.matshow(cm_matrix, cmap="Blues", alpha=0.8)

        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{cm_matrix[i, j]}", ha="center", va="center", color="black", fontsize=12, weight="bold")

        fig.colorbar(cax)
        ax.set_xticks([0, 1])
        ax.set_yticks([0, 1])
        ax.set_xticklabels(["Nominal (0)", "Anomaly (1)"])
        ax.set_yticklabels(["Nominal (0)", "Anomaly (1)"])
        ax.set_xlabel("Model Prediction")
        ax.set_ylabel("Ground Truth")
        ax.set_title("Isolation Forest Confusion Matrix\n(Floating PV Cyber-Physical Faults)")
        plt.tight_layout()
        fig5_path = FIGURES_DIR / "fig5_ml_confusion_matrix.png"
        plt.savefig(fig5_path, dpi=300)
        plt.close()
        logger.info(f"Generated Figure 5: {fig5_path}")


def main():
    runner = ExperimentRunner(duration_hours=24.0, random_seed=42)
    summary_df = runner.run_all_experiments()
    print("\n--- Experimental Benchmark Summary ---")
    print(summary_df.to_string(index=False))
    runner.generate_research_figures()
    print("\nAll 10 experiments completed and 5 figures generated successfully.")


if __name__ == "__main__":
    main()
