"""
FloatTwin 4.0 - Unsupervised Machine Learning Anomaly Detection.
Implements Isolation Forest anomaly detection for floating PV farms
with strict train/test data separation, ground-truth benchmarking, and F1 evaluation.
"""
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from analytics.metrics import calculate_classification_metrics
from simulation.simulator import FloatTwinSimulator
from simulation.scenarios import ScenarioType
from config.loader import load_simulation_config
from utils.logger import setup_logger

logger = setup_logger("ml_anomaly_detection")

FEATURE_COLUMNS = [
    "solar_irradiance_w_m2",
    "cell_temperature_c",
    "water_temperature_c",
    "dc_power_kw",
    "ac_output_power_kw",
    "dc_voltage_v",
    "dc_current_a",
    "power_deficit_kw",
]


class IsolationForestAnomalyDetector:
    """
    Isolation Forest model for early cyber-physical fault detection
    in floating solar operations.
    """

    def __init__(self, contamination: float = 0.05, random_state: int = 42):
        self.contamination = contamination
        self.random_state = random_state
        self.model = IsolationForest(
            n_estimators=100,
            contamination=contamination,
            random_state=random_state,
            n_jobs=-1,
        )
        self.is_trained = False

    def extract_features(self, df: pd.DataFrame) -> np.ndarray:
        """Extracts and verifies required numerical feature array."""
        for col in FEATURE_COLUMNS:
            if col not in df.columns:
                raise ValueError(f"Missing required feature column: {col}")
        return df[FEATURE_COLUMNS].to_numpy(dtype=float)

    def fit(self, training_df: pd.DataFrame) -> "IsolationForestAnomalyDetector":
        """
        Fits Isolation Forest model on purely nominal, uncorrupted baseline telemetry.
        Guarantees no data leakage from test anomaly distributions.
        """
        # Filter daylight observations (G > 20 W/m²) for model stability
        clean_df = training_df[training_df["solar_irradiance_w_m2"] > 20.0].copy()
        X_train = self.extract_features(clean_df)
        self.model.fit(X_train)
        self.is_trained = True
        logger.info(f"Trained IsolationForest model on {len(X_train)} nominal samples.")
        return self

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        """
        Predicts binary anomaly labels (1 = anomaly, 0 = normal).
        IsolationForest outputs -1 for anomalies and 1 for inliers;
        we remap to 1=anomaly, 0=normal.
        Suppresses false positives during non-generating nighttime hours (G <= 20 W/m²).
        """
        if not self.is_trained:
            raise RuntimeError("Model must be trained with .fit() prior to prediction.")
        X = self.extract_features(df)
        raw_pred = self.model.predict(X)
        anomalies = np.where(raw_pred == -1, 1, 0)
        
        # Suppress nighttime hours from being flagged as equipment faults
        is_daylight = df["solar_irradiance_w_m2"].to_numpy() > 20.0
        return np.where(is_daylight, anomalies, 0)

    def evaluate(self, test_df: pd.DataFrame, ground_truth_labels: List[int]) -> Dict[str, Any]:
        """
        Evaluates detector performance against ground-truth labels.
        Returns Precision, Recall, F1-Score, and Confusion Matrix.
        """
        preds = self.predict(test_df)
        metrics = calculate_classification_metrics(ground_truth_labels, preds.tolist())
        logger.info(
            f"Evaluation results: Precision={metrics['precision']}, Recall={metrics['recall']}, F1={metrics['f1_score']}"
        )
        return metrics

    def save(self, filepath: Path) -> Path:
        """Serializes trained model to disk."""
        filepath.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.model, filepath)
        logger.info(f"Saved IsolationForest model to {filepath}")
        return filepath

    def load(self, filepath: Path) -> "IsolationForestAnomalyDetector":
        """Loads serialized model from disk."""
        if not filepath.exists():
            raise FileNotFoundError(f"Model file not found: {filepath}")
        self.model = joblib.load(filepath)
        self.is_trained = True
        logger.info(f"Loaded IsolationForest model from {filepath}")
        return self


def generate_ml_benchmark_datasets() -> Tuple[pd.DataFrame, pd.DataFrame, List[int]]:
    """
    Generates independent Training and Testing datasets using FloatTwin simulator.
    Training: 2 days of normal sunny and cloudy operations (seed 42).
    Testing: 1 day of combined normal + injected degradation/fault scenarios with ground-truth labels.
    """
    config = load_simulation_config()

    # 1. Training set: Normal baseline runs (seed 100)
    sim_normal = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP01_NORMAL_SUNNY, run_id="TRAIN_NORM")
    sim_normal.reset(new_seed=100)
    train_pts = sim_normal.run_simulation(duration_hours=24.0)
    train_df = pd.DataFrame([pt.__dict__ for pt in train_pts])

    # 2. Testing set: Mixed operational scenario with injected degradation (seed 200)
    # First 12 hours normal, next 12 hours injected panel degradation (EXP06)
    sim_test_norm = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP01_NORMAL_SUNNY, run_id="TEST_NORM")
    sim_test_norm.reset(new_seed=200)
    test_norm_pts = sim_test_norm.run_simulation(duration_hours=12.0)

    sim_test_fault = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP06_PANEL_DEGRADATION, run_id="TEST_FAULT")
    sim_test_fault.reset(new_seed=201)
    test_fault_pts = sim_test_fault.run_simulation(duration_hours=12.0)

    test_pts = test_norm_pts + test_fault_pts
    test_df = pd.DataFrame([pt.__dict__ for pt in test_pts])

    # Ground truth: normal run points = 0; fault run daylight points = 1 (nighttime is inactive)
    ground_truth = []
    for pt in test_norm_pts:
        ground_truth.append(0)
    for pt in test_fault_pts:
        # Anomaly is manifested during daylight generation
        is_active_anomaly = pt.solar_irradiance_w_m2 > 50.0 and pt.power_deficit_kw > 5.0
        ground_truth.append(1 if is_active_anomaly else 0)

    return train_df, test_df, ground_truth
