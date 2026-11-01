"""FloatTwin 4.0 Analytics & Machine Learning Package."""
from analytics.decision_engine import IntelligentDecisionEngine
from analytics.anomaly_detection import (
    IsolationForestAnomalyDetector,
    generate_ml_benchmark_datasets,
    FEATURE_COLUMNS,
)
from analytics.metrics import (
    calculate_classification_metrics,
    calculate_confusion_matrix,
    calculate_pv_pr,
    calculate_rmse,
)

__all__ = [
    "IntelligentDecisionEngine",
    "IsolationForestAnomalyDetector",
    "generate_ml_benchmark_datasets",
    "FEATURE_COLUMNS",
    "calculate_classification_metrics",
    "calculate_confusion_matrix",
    "calculate_pv_pr",
    "calculate_rmse",
]
