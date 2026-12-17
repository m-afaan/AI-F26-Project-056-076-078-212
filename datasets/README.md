# SmartShield Datasets

## Primary Training Dataset — UCI PhiUSIIL Phishing URL Dataset

- **Source:** UCI Machine Learning Repository (Dataset ID 967) — *PhiUSIIL Phishing URL Dataset* (Prasad & Chandra, 2024)
- **URL:** `https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset`
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0)
- **Label Mapping:** In SmartShield, labels are standardized to:
  - `0` = Legitimate URL
  - `1` = Phishing URL
- **Preprocessing:** `scripts/train_model.py` downloads a balanced stratified sample (default: 10,000 URLs — 5,000 legitimate, 5,000 phishing), validates URL syntax, removes duplicate normalized URLs prior to splitting, extracts 21 lexical/structural features, and performs an 80/20 stratified train/test split (`random_state=42`).

## Local Sample / Fallback Dataset (`sample_urls.csv`)

- Contains 60 harmless labelled test URLs (30 legitimate, 30 synthetic phishing-pattern examples) used for:
  - Offline development fallback if the UCI repository is unreachable.
  - Automated unit/integration testing and live demonstration.
- **Note:** `sample_urls.csv` is NOT used to report benchmark accuracy when the full UCI PhiUSIIL dataset is available.

## Known Dataset Limitations

1. **Temporal Drift:** Phishing campaigns evolve rapidly (new TLDs, compromised legitimate hosts, short-lived domains). Models trained on static snapshots require periodic retraining.
2. **Lexical-Only Scope:** Because SmartShield intentionally never visits or downloads remote web pages for safety, URL-only features cannot detect phishing hosted on clean, newly compromised legitimate domains without suspicious URL patterns.
3. **Class Distribution:** In real-world web traffic, legitimate URLs vastly outnumber phishing URLs. Training on a 50/50 balanced sample maximizes recall and precision balance, so outputs should always be interpreted as risk estimates alongside explainable heuristic rules.

## Retraining Locally

```bash
python scripts/train_model.py --download-uci --sample-size 10000
```
