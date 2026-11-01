"""
FloatTwin 4.0 - Performance & Evaluation Metrics Module.
Provides calculation of Photovoltaic metrics (PR, Capacity Factor, RMSE)
and Machine Learning anomaly evaluation metrics (Precision, Recall, F1, Confusion Matrix).
"""
from typing import Dict, Any, List
import numpy as np


def calculate_confusion_matrix(y_true: List[int], y_pred: List[int]) -> Dict[str, int]:
    """Computes TP, FP, TN, FN for binary anomaly classification (1=anomaly, 0=normal)."""
    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 1)
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 1)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 0)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 0)
    return {"TP": tp, "FP": fp, "TN": tn, "FN": fn}


def calculate_classification_metrics(y_true: List[int], y_pred: List[int]) -> Dict[str, float]:
    """Computes Precision, Recall, F1-Score, and Accuracy."""
    cm = calculate_confusion_matrix(y_true, y_pred)
    tp, fp, tn, fn = cm["TP"], cm["FP"], cm["TN"], cm["FN"]

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2.0 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
    accuracy = (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) > 0 else 0.0

    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "accuracy": round(accuracy, 4),
        "confusion_matrix": cm,
    }


def calculate_pv_pr(actual_energy_kwh: float, reference_energy_kwh: float) -> float:
    """Computes IEC 61724 Performance Ratio (PR)."""
    if reference_energy_kwh <= 0.0:
        return 0.0
    return round(actual_energy_kwh / reference_energy_kwh, 4)


def calculate_rmse(y_true: List[float], y_pred: List[float]) -> float:
    """Calculates Root Mean Squared Error."""
    errors = np.array(y_true) - np.array(y_pred)
    return float(np.sqrt(np.mean(errors ** 2)))
