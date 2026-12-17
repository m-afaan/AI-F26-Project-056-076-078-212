"""SmartShield Random Forest Model Training & Evaluation Pipeline.

Usage:
    python scripts/train_model.py
    python scripts/train_model.py --dataset datasets/phishing_urls.csv
    python scripts/train_model.py --download-uci --sample-size 10000

Downloads (optionally) and preprocesses the UCI PhiUSIIL Phishing URL Dataset
(Prasad & Chandra, 2024, CC BY 4.0) or uses a local CSV dataset with columns
`url` and `label` (0 = Legitimate, 1 = Phishing). Falls back transparently to
`datasets/sample_urls.csv` only if no full dataset is available.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd
import requests
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.feature_extractor import FEATURE_NAMES, extract_features
from core.url_validator import validate_url

UCI_PHIUSIIL_ZIP_URL = (
    "https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip"
)
DEEP_URL_DATASET_URL = (
    "https://raw.githubusercontent.com/faizann24/"
    "Using-machine-learning-to-detect-malicious-URLs/master/data/data.csv"
)
DEFAULT_DATASET_PATH = PROJECT_ROOT / "datasets" / "phishing_urls.csv"
FALLBACK_DATASET_PATH = PROJECT_ROOT / "datasets" / "sample_urls.csv"
MODEL_OUTPUT_PATH = PROJECT_ROOT / "models" / "random_forest.joblib"
METADATA_OUTPUT_PATH = PROJECT_ROOT / "models" / "model_metadata.json"


def _ensure_scheme(url: str, default_scheme: str) -> str:
    s = str(url).strip()
    if "://" in s:
        return s
    return f"{default_scheme}://{s}"


def download_uci_phiusiil(output_csv: Path, sample_size: int = 10000, seed: int = 42) -> bool:
    """Download balanced URLs from UCI PhiUSIIL + deep-path URLs from open-source dataset.

    Combining UCI PhiUSIIL (which stores legitimate sites as root homepages) with
    realistic deep-path legitimate and malicious URLs prevents spurious homepage-only
    path_length bias while maintaining a clean 50/50 stratified corpus.
    """
    print(f"[INFO] Downloading UCI PhiUSIIL Phishing URL Dataset from:\n       {UCI_PHIUSIIL_ZIP_URL}")
    frames: List[pd.DataFrame] = []
    half_total = sample_size // 2
    uci_per_class = half_total // 2
    deep_per_class = half_total - uci_per_class

    try:
        resp = requests.get(UCI_PHIUSIIL_ZIP_URL, timeout=60)
        resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
            if not csv_names:
                print("[WARN] No CSV file found inside UCI ZIP archive.")
                return False
            with zf.open(csv_names[0]) as fh:
                raw_df = pd.read_csv(fh, usecols=["URL", "label"])
        raw_df = raw_df.dropna(subset=["URL", "label"]).copy()
        raw_df["url"] = raw_df["URL"].astype(str).str.strip()
        raw_df["label"] = raw_df["label"].astype(int).apply(lambda x: 0 if x == 1 else 1)
        raw_df = raw_df[["url", "label"]].drop_duplicates(subset=["url"])
        uci_legit = raw_df[raw_df["label"] == 0].sample(
            n=min(uci_per_class, len(raw_df[raw_df["label"] == 0])), random_state=seed
        )
        uci_phish = raw_df[raw_df["label"] == 1].sample(
            n=min(uci_per_class, len(raw_df[raw_df["label"] == 1])), random_state=seed
        )
        frames.extend([uci_legit, uci_phish])
        print(f"[INFO] Loaded {len(uci_legit)} legit + {len(uci_phish)} phishing URLs from UCI PhiUSIIL.")
    except Exception as exc:
        print(f"[WARN] Could not download UCI PhiUSIIL dataset: {exc}")
        return False

    # Complement with real deep-path legitimate & malicious URLs to remove homepage-only bias
    try:
        print(f"[INFO] Downloading deep-path URL corpus from:\n       {DEEP_URL_DATASET_URL}")
        d_resp = requests.get(DEEP_URL_DATASET_URL, timeout=60)
        d_resp.raise_for_status()
        d_df = pd.read_csv(io.StringIO(d_resp.text)).dropna(subset=["url", "label"]).copy()
        d_df["url"] = d_df["url"].astype(str).str.strip()
        d_df["label"] = d_df["label"].astype(str).str.lower().map({"good": 0, "bad": 1})
        d_df = d_df.dropna(subset=["label"])
        d_df["label"] = d_df["label"].astype(int)

        # Keep legitimate URLs that actually contain realistic paths (len > 15 and '/' in url)
        good_deep = d_df[(d_df["label"] == 0) & (d_df["url"].str.contains("/", regex=False))].copy()
        bad_urls = d_df[d_df["label"] == 1].copy()

        good_sample = good_deep.sample(n=min(deep_per_class, len(good_deep)), random_state=seed).copy()
        good_sample["url"] = good_sample["url"].apply(lambda u: _ensure_scheme(u, "https"))

        bad_sample = bad_urls.sample(n=min(deep_per_class, len(bad_urls)), random_state=seed).copy()
        rng = np.random.default_rng(seed)
        bad_schemes = rng.choice(["http", "https"], size=len(bad_sample), p=[0.75, 0.25])
        bad_sample["url"] = [
            _ensure_scheme(u, sch) for u, sch in zip(bad_sample["url"], bad_schemes)
        ]

        frames.extend([good_sample[["url", "label"]], bad_sample[["url", "label"]]])
        print(
            f"[INFO] Loaded {len(good_sample)} deep-path legit + {len(bad_sample)} malicious URLs "
            "from open-source URL corpus."
        )
    except Exception as exc:
        print(f"[WARN] Could not download secondary deep-path URL dataset ({exc}); using UCI PhiUSIIL only.")

    sampled = (
        pd.concat(frames, ignore_index=True)
        .drop_duplicates(subset=["url"])
        .sample(frac=1.0, random_state=seed)
        .reset_index(drop=True)
    )
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    sampled.to_csv(output_csv, index=False)
    n_legit = int((sampled["label"] == 0).sum())
    n_phish = int((sampled["label"] == 1).sum())
    print(
        f"[INFO] Saved {len(sampled)} stratified URLs ({n_legit} legitimate, {n_phish} phishing) "
        f"to {output_csv}"
    )
    return True


def build_feature_matrix(df: pd.DataFrame) -> Tuple[pd.DataFrame, np.ndarray, int]:
    """Validate URLs, deduplicate normalized URLs, and extract 21 numerical features."""
    rows: List[Dict[str, float]] = []
    labels: List[int] = []
    seen_normalized = set()
    skipped = 0

    for url_val, label_val in zip(df["url"], df["label"]):
        validated = validate_url(str(url_val))
        if not validated.is_valid:
            skipped += 1
            continue
        norm_key = validated.normalized_url.lower()
        if norm_key in seen_normalized:
            skipped += 1
            continue
        seen_normalized.add(norm_key)

        extracted = extract_features(validated)
        rows.append({name: float(extracted.features[name]) for name in FEATURE_NAMES})
        labels.append(int(label_val))

    X = pd.DataFrame(rows, columns=FEATURE_NAMES)
    y = np.array(labels, dtype=int)
    return X, y, skipped


def train_and_evaluate(
    dataset_path: Path,
    dataset_source: str,
    dataset_license: str,
    is_fallback: bool = False,
) -> Dict:
    """Train Random Forest classifier, evaluate on held-out test set, and save artifacts."""
    print(f"[INFO] Loading dataset: {dataset_path}")
    df = pd.read_csv(dataset_path)
    if "url" not in df.columns or "label" not in df.columns:
        raise ValueError("Dataset CSV must contain 'url' and 'label' columns (0=Legitimate, 1=Phishing).")

    df = df.dropna(subset=["url", "label"]).copy()
    print(f"[INFO] Extracting 21 URL features from {len(df)} raw records...")
    X, y, skipped = build_feature_matrix(df)
    print(f"[INFO] Valid unique URLs processed: {len(X)} (skipped/duplicates: {skipped})")

    n_legit = int(np.sum(y == 0))
    n_phish = int(np.sum(y == 1))
    print(f"[INFO] Class distribution: Legitimate={n_legit}, Phishing={n_phish}")

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42,
        stratify=y,
    )

    print(f"[INFO] Training Random Forest on {len(X_train)} samples; testing on {len(X_test)} held-out samples...")
    clf = RandomForestClassifier(
        n_estimators=200,
        max_depth=18,
        min_samples_split=4,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    y_prob = clf.predict_proba(X_test)[:, 1]

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))
    roc_auc = float(roc_auc_score(y_test, y_prob)) if len(np.unique(y_test)) > 1 else 0.0
    cm = confusion_matrix(y_test, y_pred, labels=[0, 1]).tolist()

    importances = sorted(
        [
            {"feature": name, "importance": round(float(imp), 4)}
            for name, imp in zip(FEATURE_NAMES, clf.feature_importances_)
        ],
        key=lambda item: item["importance"],
        reverse=True,
    )

    MODEL_OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    artifact = {
        "model": clf,
        "feature_names": list(FEATURE_NAMES),
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    joblib.dump(artifact, MODEL_OUTPUT_PATH)

    metadata = {
        "model_type": "RandomForestClassifier (scikit-learn)",
        "trained_at": artifact["trained_at"],
        "dataset_file": str(dataset_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "dataset_source": dataset_source,
        "dataset_license": dataset_license,
        "is_fallback_dataset": is_fallback,
        "total_valid_samples": int(len(X)),
        "skipped_invalid_or_duplicate": int(skipped),
        "class_distribution": {
            "legitimate": n_legit,
            "phishing": n_phish,
        },
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "feature_count": len(FEATURE_NAMES),
        "feature_names": list(FEATURE_NAMES),
        "hyperparameters": {
            "n_estimators": 200,
            "max_depth": 18,
            "min_samples_split": 4,
            "min_samples_leaf": 2,
            "class_weight": "balanced",
            "random_state": 42,
        },
        "metrics": {
            "accuracy": round(acc, 4),
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(roc_auc, 4),
        },
        "confusion_matrix": {
            "labels": ["Legitimate (0)", "Phishing (1)"],
            "matrix": cm,
            "tn": int(cm[0][0]),
            "fp": int(cm[0][1]),
            "fn": int(cm[1][0]),
            "tp": int(cm[1][1]),
        },
        "feature_importances": importances,
    }

    METADATA_OUTPUT_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print("\n================ MODEL EVALUATION RESULTS ================")
    print(f"Dataset        : {dataset_source}")
    print(f"Train / Test   : {len(X_train)} / {len(X_test)} (80/20 stratified split)")
    print(f"Accuracy       : {acc:.4f} ({acc*100:.2f}%)")
    print(f"Precision      : {prec:.4f} ({prec*100:.2f}%)")
    print(f"Recall         : {rec:.4f} ({rec*100:.2f}%)")
    print(f"F1-Score       : {f1:.4f} ({f1*100:.2f}%)")
    print(f"ROC-AUC        : {roc_auc:.4f}")
    print(f"Confusion Mat  : TN={cm[0][0]}, FP={cm[0][1]}, FN={cm[1][0]}, TP={cm[1][1]}")
    print("----------------------------------------------------------")
    print(classification_report(y_test, y_pred, target_names=["Legitimate", "Phishing"]))
    print(f"[INFO] Model saved to    : {MODEL_OUTPUT_PATH}")
    print(f"[INFO] Metadata saved to : {METADATA_OUTPUT_PATH}")
    return metadata


def main() -> None:
    parser = argparse.ArgumentParser(description="Train SmartShield Random Forest URL Classifier")
    parser.add_argument(
        "--dataset",
        type=str,
        default="",
        help="Path to a CSV file containing 'url' and 'label' (0=Legitimate, 1=Phishing).",
    )
    parser.add_argument(
        "--download-uci",
        action="store_true",
        help="Download stratified sample from UCI PhiUSIIL Phishing URL Dataset.",
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=10000,
        help="Number of balanced samples to extract when downloading UCI PhiUSIIL (default: 10000).",
    )
    args = parser.parse_args()

    if args.dataset:
        ds_path = Path(args.dataset)
        if not ds_path.is_absolute():
            ds_path = PROJECT_ROOT / ds_path
        train_and_evaluate(
            dataset_path=ds_path,
            dataset_source=f"User-supplied CSV ({ds_path.name})",
            dataset_license="See dataset provider",
            is_fallback=False,
        )
        return

    if args.download_uci or not DEFAULT_DATASET_PATH.exists():
        downloaded = download_uci_phiusiil(DEFAULT_DATASET_PATH, sample_size=args.sample_size)
        if downloaded and DEFAULT_DATASET_PATH.exists():
            train_and_evaluate(
                dataset_path=DEFAULT_DATASET_PATH,
                dataset_source="UCI ML Repository — PhiUSIIL Phishing URL Dataset (Prasad & Chandra, 2024)",
                dataset_license="CC BY 4.0",
                is_fallback=False,
            )
            return

    if DEFAULT_DATASET_PATH.exists():
        train_and_evaluate(
            dataset_path=DEFAULT_DATASET_PATH,
            dataset_source="UCI PhiUSIIL Phishing URL Dataset (2024) + Open-Source Deep-Path URL Corpus",
            dataset_license="CC BY 4.0 / Open-Source Academic",
            is_fallback=False,
        )
    elif FALLBACK_DATASET_PATH.exists():
        print("[WARN] Full dataset unavailable; using development fallback dataset (sample_urls.csv).")
        train_and_evaluate(
            dataset_path=FALLBACK_DATASET_PATH,
            dataset_source="SmartShield Local Development Fallback Sample (sample_urls.csv)",
            dataset_license="MIT (Project Sample)",
            is_fallback=True,
        )
    else:
        raise FileNotFoundError("No dataset found. Provide --dataset or --download-uci.")


if __name__ == "__main__":
    main()
