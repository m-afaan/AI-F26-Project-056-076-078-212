"""Automated tests for SmartShield Random Forest ML Inference Engine."""

from pathlib import Path
from core.feature_extractor import extract_features
from core.ml_engine import MLDetectionEngine


def test_ml_engine_loads_trained_model_and_predicts():
    engine = MLDetectionEngine()
    assert engine.is_ready is True, f"Model failed to load: {engine.load_error}"

    legit_ext = extract_features("https://www.github.com/python/cpython")
    legit_pred = engine.predict(legit_ext)
    assert legit_pred.available is True
    assert 0.0 <= legit_pred.phishing_probability <= 1.0
    assert 0 <= legit_pred.ml_risk_score <= 100
    assert legit_pred.predicted_label in ("Legitimate", "Phishing")

    phish_ext = extract_features(
        "http://secure-paypal-verification.login-update.xyz/webscr?cmd=login&user=verify"
    )
    phish_pred = engine.predict(phish_ext)
    assert phish_pred.available is True
    assert phish_pred.phishing_probability > legit_pred.phishing_probability


def test_ml_engine_handles_missing_model_gracefully(tmp_path: Path):
    missing_model = tmp_path / "does_not_exist.joblib"
    engine = MLDetectionEngine(model_path=missing_model)
    assert engine.is_ready is False
    ext = extract_features("https://www.example.com")
    pred = engine.predict(ext)
    assert pred.available is False
    assert pred.predicted_label == "Unavailable"
