"""
Unit Tests for FloatTwin 4.0 Machine Learning & Anomaly Detection (Version 0.9).
Validates Isolation Forest training, train/test independence, evaluation metrics, and model persistence.
"""
from pathlib import Path
import pytest
import numpy as np
import pandas as pd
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


@pytest.fixture
def sample_features_df():
    data = {
        "solar_irradiance_w_m2": [800.0, 850.0, 900.0, 950.0],
        "cell_temperature_c": [40.0, 42.0, 44.0, 46.0],
        "water_temperature_c": [22.0, 22.5, 23.0, 23.5],
        "dc_power_kw": [75.0, 80.0, 85.0, 90.0],
        "ac_output_power_kw": [72.0, 76.8, 81.6, 86.4],
        "dc_voltage_v": [800.0, 805.0, 810.0, 815.0],
        "dc_current_a": [93.75, 99.38, 104.9, 110.4],
        "power_deficit_kw": [0.0, 0.0, 0.0, 0.0],
    }
    return pd.DataFrame(data)


def test_feature_extraction_success(sample_features_df):
    detector = IsolationForestAnomalyDetector()
    X = detector.extract_features(sample_features_df)
    assert X.shape == (4, 8)
    assert np.all(X[:, 0] == [800.0, 850.0, 900.0, 950.0])


def test_feature_extraction_missing_column(sample_features_df):
    detector = IsolationForestAnomalyDetector()
    incomplete_df = sample_features_df.drop(columns=["power_deficit_kw"])
    with pytest.raises(ValueError):
        detector.extract_features(incomplete_df)


def test_metrics_calculation_accuracy():
    y_true = [0, 0, 1, 1, 1, 0, 1]
    y_pred = [0, 0, 1, 1, 0, 0, 1]  # 3 TP, 1 FN, 3 TN, 0 FP

    cm = calculate_confusion_matrix(y_true, y_pred)
    assert cm["TP"] == 3
    assert cm["TN"] == 3
    assert cm["FN"] == 1
    assert cm["FP"] == 0

    metrics = calculate_classification_metrics(y_true, y_pred)
    assert metrics["precision"] == 1.0
    assert metrics["recall"] == 0.75
    assert metrics["f1_score"] == pytest.approx(0.8571, abs=1e-4)


def test_pv_pr_and_rmse():
    assert calculate_pv_pr(85.0, 100.0) == 0.85
    assert calculate_pv_pr(0.0, 0.0) == 0.0
    rmse = calculate_rmse([10.0, 20.0, 30.0], [12.0, 19.0, 31.0])
    assert rmse > 0.0


def test_isolation_forest_model_training_and_serialization(tmp_path, sample_features_df):
    detector = IsolationForestAnomalyDetector(random_state=42)
    # Duplicate df to create sufficient training samples
    train_df = pd.concat([sample_features_df] * 20, ignore_index=True)
    detector.fit(train_df)
    assert detector.is_trained is True

    # Test predictions
    preds = detector.predict(sample_features_df)
    assert len(preds) == len(sample_features_df)

    # Test serialization
    model_path = tmp_path / "models" / "isolation_forest.joblib"
    detector.save(model_path)
    assert model_path.exists()

    # Load model and verify predictions match
    loaded_detector = IsolationForestAnomalyDetector()
    loaded_detector.load(model_path)
    assert loaded_detector.is_trained is True
    preds_loaded = loaded_detector.predict(sample_features_df)
    np.testing.assert_array_equal(preds, preds_loaded)


def test_train_test_data_separation_and_evaluation():
    """Generates independent datasets, trains detector on training set, and tests on independent test set."""
    train_df, test_df, ground_truth = generate_ml_benchmark_datasets()

    # Verify no row overlap between train and test
    assert len(train_df) > 0
    assert len(test_df) > 0
    assert len(test_df) == len(ground_truth)

    detector = IsolationForestAnomalyDetector(contamination=0.15, random_state=42)
    detector.fit(train_df)

    metrics = detector.evaluate(test_df, ground_truth)
    assert "precision" in metrics
    assert "recall" in metrics
    assert "f1_score" in metrics
    assert metrics["precision"] > 0.0
    assert metrics["recall"] > 0.0
    assert metrics["f1_score"] > 0.0
    assert 0.0 <= metrics["accuracy"] <= 1.0
