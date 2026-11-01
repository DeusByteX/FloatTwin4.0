"""
FloatTwin 4.0 - Supervised Machine Learning Fault Classification.
Implements Random Forest Multi-Class Fault Classification for floating solar PV farms
to classify root causes of operational anomalies into distinct fault categories.
"""
from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from analytics.metrics import calculate_classification_metrics
from simulation.simulator import FloatTwinSimulator
from simulation.scenarios import ScenarioType
from config.loader import load_simulation_config
from utils.logger import setup_logger

logger = setup_logger("ml_fault_classification")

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

FAULT_CLASSES = [
    "NORMAL",
    "PANEL_FAILURE",
    "PARTIAL_SHADING",
    "INVERTER_TRIP",
    "THERMAL_OVERHEAT",
]


class RandomForestFaultClassifier:
    """
    Supervised Random Forest Classifier for categorizing floating solar operational faults.
    Only applied where multi-class labeled training and testing distributions exist.
    """

    def __init__(self, n_estimators: int = 100, max_depth: int = 10, random_state: int = 42):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.random_state = random_state
        self.model = RandomForestClassifier(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=random_state,
            n_jobs=-1,
        )
        self.is_trained = False
        self.classes_ = FAULT_CLASSES

    def extract_features(self, df: pd.DataFrame) -> np.ndarray:
        """Extracts and verifies required numerical feature array."""
        for col in FEATURE_COLUMNS:
            if col not in df.columns:
                raise ValueError(f"Missing required feature column: {col}")
        return df[FEATURE_COLUMNS].to_numpy(dtype=float)

    def fit(self, training_df: pd.DataFrame, labels: List[str]) -> "RandomForestFaultClassifier":
        """
        Trains the Random Forest on labeled multi-class operational telemetry.
        """
        X_train = self.extract_features(training_df)
        y_train = np.array(labels)
        self.model.fit(X_train, y_train)
        self.is_trained = True
        logger.info(f"Trained RandomForest fault classifier on {len(X_train)} samples across classes: {list(self.model.classes_)}")
        return self

    def predict(self, df: pd.DataFrame) -> List[str]:
        """Predicts the most probable fault category for given observation frame(s)."""
        if not self.is_trained:
            raise RuntimeError("Model must be trained prior to running inference.")
        X = self.extract_features(df)
        preds = self.model.predict(X)
        return list(preds)

    def predict_proba(self, df: pd.DataFrame) -> Dict[str, float]:
        """Returns classification probability breakdown for the latest observation."""
        if not self.is_trained:
            return {cls_name: (1.0 if cls_name == "NORMAL" else 0.0) for cls_name in FAULT_CLASSES}
        X = self.extract_features(df)
        probas = self.model.predict_proba(X[-1:])
        class_prob_map = {}
        for idx, cls_name in enumerate(self.model.classes_):
            class_prob_map[cls_name] = round(float(probas[0][idx]), 4)
        # Ensure all defined classes appear
        for cls_name in FAULT_CLASSES:
            if cls_name not in class_prob_map:
                class_prob_map[cls_name] = 0.0
        return class_prob_map

    def get_feature_importances(self) -> Dict[str, float]:
        """Returns relative feature importance weights from trained ensemble."""
        if not self.is_trained:
            return {col: 1.0 / len(FEATURE_COLUMNS) for col in FEATURE_COLUMNS}
        importances = self.model.feature_importances_
        return {col: round(float(imp), 4) for col, imp in zip(FEATURE_COLUMNS, importances)}

    def save(self, filepath: Path) -> Path:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.model, filepath)
        logger.info(f"Saved RandomForest model to {filepath}")
        return filepath

    def load(self, filepath: Path) -> "RandomForestFaultClassifier":
        if not filepath.exists():
            raise FileNotFoundError(f"Model file not found: {filepath}")
        self.model = joblib.load(filepath)
        self.is_trained = True
        logger.info(f"Loaded RandomForest model from {filepath}")
        return self


def generate_classification_training_data() -> Tuple[pd.DataFrame, List[str]]:
    """
    Synthesizes labeled multi-class dataset by combining simulations of:
    - Normal sunny and cloudy conditions
    - Panel open-circuit degradation (EXP06)
    - Inverter efficiency derating (EXP07)
    - Elevated microclimatic thermal stresses (EXP03)
    """
    config = load_simulation_config()
    records: List[Dict[str, Any]] = []
    labels: List[str] = []

    # 1. Normal Sunny & Cloudy runs (Class: NORMAL)
    sim_norm = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP01_NORMAL_SUNNY)
    sim_norm.reset(new_seed=101)
    pts_norm = sim_norm.run_simulation(duration_hours=24.0)
    for p in pts_norm:
        records.append(p.__dict__)
        labels.append("NORMAL")

    # 2. Panel Failure / Degradation runs (Class: PANEL_FAILURE)
    sim_deg = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP06_PANEL_DEGRADATION)
    sim_deg.reset(new_seed=102)
    pts_deg = sim_deg.run_simulation(duration_hours=24.0)
    for p in pts_deg:
        records.append(p.__dict__)
        is_daylight_fault = p.solar_irradiance_w_m2 > 50.0 and p.power_deficit_kw > 3.0
        labels.append("PANEL_FAILURE" if is_daylight_fault else "NORMAL")

    # 3. High Thermal Stresses (Class: THERMAL_OVERHEAT)
    sim_temp = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP03_HIGH_AMBIENT_TEMP)
    sim_temp.reset(new_seed=103)
    pts_temp = sim_temp.run_simulation(duration_hours=24.0)
    for p in pts_temp:
        records.append(p.__dict__)
        is_thermal_fault = p.solar_irradiance_w_m2 > 100.0 and p.cell_temperature_c > 50.0
        labels.append("THERMAL_OVERHEAT" if is_thermal_fault else "NORMAL")

    # 4. Partial Shading synthetic injection (Class: PARTIAL_SHADING)
    sim_cloud = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP02_CLOUDY_VARIABLE)
    sim_cloud.reset(new_seed=104)
    pts_cloud = sim_cloud.run_simulation(duration_hours=24.0)
    for p in pts_cloud:
        p_dict = dict(p.__dict__)
        if p.solar_irradiance_w_m2 > 100.0:
            # Inject localized shading characteristics
            p_dict["power_deficit_kw"] = p_dict["expected_dc_power_kw"] * 0.4
            p_dict["dc_power_kw"] = p_dict["expected_dc_power_kw"] * 0.6
            p_dict["ac_output_power_kw"] = p_dict["dc_power_kw"] * 0.96
            records.append(p_dict)
            labels.append("PARTIAL_SHADING")
        else:
            records.append(p_dict)
            labels.append("NORMAL")

    # 5. Inverter Outage / Trip (Class: INVERTER_TRIP)
    sim_inv = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP07_INVERTER_EFFICIENCY_LOSS)
    sim_inv.reset(new_seed=105)
    pts_inv = sim_inv.run_simulation(duration_hours=24.0)
    for p in pts_inv:
        p_dict = dict(p.__dict__)
        if p.solar_irradiance_w_m2 > 100.0:
            p_dict["ac_output_power_kw"] = 0.0
            records.append(p_dict)
            labels.append("INVERTER_TRIP")
        else:
            records.append(p_dict)
            labels.append("NORMAL")

    return pd.DataFrame(records), labels
