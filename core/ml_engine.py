"""Machine Learning Inference Engine for SmartShield.

Loads the trained scikit-learn Random Forest classifier and model evaluation
metadata, providing phishing probability estimates and graceful fallback when
the model artifact is missing.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd

from core.feature_extractor import FEATURE_NAMES, ExtractedFeatures

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL_PATH = PROJECT_ROOT / "models" / "random_forest.joblib"
DEFAULT_METADATA_PATH = PROJECT_ROOT / "models" / "model_metadata.json"


@dataclass
class MLPredictionResult:
    """Structured prediction output from the Random Forest classifier."""

    available: bool
    predicted_label: str  # "Phishing", "Legitimate", or "Unavailable"
    phishing_probability: float  # 0.0 .. 1.0
    legitimate_probability: float  # 0.0 .. 1.0
    confidence_percent: float  # 0.0 .. 100.0
    ml_risk_score: int  # 0 .. 100 (int(round(phishing_probability * 100)))
    top_features: List[Dict[str, Any]] = field(default_factory=list)
    message: str = ""


class MLDetectionEngine:
    """Wrapper around the persisted Random Forest phishing classifier."""

    def __init__(
        self,
        model_path: Path | str | None = None,
        metadata_path: Path | str | None = None,
    ) -> None:
        self.model_path = Path(model_path) if model_path else DEFAULT_MODEL_PATH
        self.metadata_path = Path(metadata_path) if metadata_path else DEFAULT_METADATA_PATH
        self.model: Any = None
        self.feature_names: List[str] = list(FEATURE_NAMES)
        self.metadata: Dict[str, Any] = {}
        self.load_error: Optional[str] = None
        self.load()

    def load(self) -> bool:
        """Load the joblib model and optional JSON metadata safely."""
        self.model = None
        self.load_error = None

        if self.metadata_path.exists():
            try:
                self.metadata = json.loads(self.metadata_path.read_text(encoding="utf-8"))
            except Exception:
                self.metadata = {}

        if not self.model_path.exists():
            self.load_error = (
                f"Trained model file not found at '{self.model_path}'. "
                "Run 'python scripts/train_model.py' to train and generate the model."
            )
            return False

        try:
            artifact = joblib.load(self.model_path)
            if isinstance(artifact, dict) and "model" in artifact:
                self.model = artifact["model"]
                self.feature_names = artifact.get("feature_names", list(FEATURE_NAMES))
            else:
                self.model = artifact
                self.feature_names = list(FEATURE_NAMES)
            return True
        except Exception as exc:
            self.load_error = f"Failed to load ML model: {exc}"
            self.model = None
            return False

    @property
    def is_ready(self) -> bool:
        return self.model is not None

    def get_model_metadata(self) -> Dict[str, Any]:
        """Return saved training/evaluation metadata (metrics, confusion matrix, dataset info)."""
        return dict(self.metadata)

    def predict(self, extracted: ExtractedFeatures) -> MLPredictionResult:
        """Run Random Forest classification on extracted URL features."""
        if not self.is_ready:
            return MLPredictionResult(
                available=False,
                predicted_label="Unavailable",
                phishing_probability=0.0,
                legitimate_probability=0.0,
                confidence_percent=0.0,
                ml_risk_score=0,
                message=self.load_error or "ML model is not loaded.",
            )

        try:
            row = {name: float(extracted.features.get(name, 0.0)) for name in self.feature_names}
            df = pd.DataFrame([row], columns=self.feature_names)
            probs = self.model.predict_proba(df)[0]
            classes = list(self.model.classes_)

            if 1 in classes:
                phish_idx = classes.index(1)
            else:
                phish_idx = len(classes) - 1
            legit_idx = 0 if phish_idx != 0 else 1

            phishing_prob = float(np.clip(probs[phish_idx], 0.0, 1.0))
            legitimate_prob = float(np.clip(probs[legit_idx], 0.0, 1.0))
            predicted_label = "Phishing" if phishing_prob >= 0.5 else "Legitimate"
            confidence = round(max(phishing_prob, legitimate_prob) * 100.0, 1)
            ml_risk_score = int(round(phishing_prob * 100.0))

            # Extract top global feature importances paired with this URL's values
            top_features: List[Dict[str, Any]] = []
            if hasattr(self.model, "feature_importances_"):
                importances = self.model.feature_importances_
                ranked = sorted(
                    zip(self.feature_names, importances),
                    key=lambda item: item[1],
                    reverse=True,
                )[:6]
                for fname, imp in ranked:
                    top_features.append(
                        {
                            "feature": fname,
                            "value": extracted.features.get(fname, 0),
                            "importance": round(float(imp), 4),
                        }
                    )

            return MLPredictionResult(
                available=True,
                predicted_label=predicted_label,
                phishing_probability=round(phishing_prob, 4),
                legitimate_probability=round(legitimate_prob, 4),
                confidence_percent=confidence,
                ml_risk_score=ml_risk_score,
                top_features=top_features,
                message=(
                    f"Random Forest estimated {phishing_prob:.1%} phishing probability "
                    f"(predicted: {predicted_label}, confidence: {confidence:.1f}%)."
                ),
            )
        except Exception as exc:
            return MLPredictionResult(
                available=False,
                predicted_label="Unavailable",
                phishing_probability=0.0,
                legitimate_probability=0.0,
                confidence_percent=0.0,
                ml_risk_score=0,
                message=f"ML inference error: {exc}",
            )
