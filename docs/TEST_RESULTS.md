# SmartShield — Automated & Manual Test Results Report

**Test Date:** 2026-12-17  
**Environment:** Windows 11, Python 3.13.14 (`.venv`), Pytest 9.2.0  
**Database:** Local SQLite3 (`database/smartshield.db`)  
**Threat Intelligence Mode:** Disabled (Offline Local Operation)

---

## 1. Automated Pytest Suite Results

**Command Executed:**
```bash
pytest -v tests
```

**Actual Summary:** `31 passed in 8.09s` (0 failed, 0 skipped, 0 errors).

| Test Module | Test Cases | Passed | Failed | Scope Covered |
|---|---:|---:|---:|---|
| `tests/test_validator.py` | 15 | 15 | 0 | HTTPS/HTTP parsing, missing scheme, IPv4, Unicode IDN/Punycode, 10 invalid/malformed inputs, >2048-char URLs |
| `tests/test_features.py` | 5 | 5 | 0 | 21-feature vector, phishing keywords, brand spoofing, `@`/IP/port/double-slash, URL shorteners, invalid input error |
| `tests/test_rules.py` | 4 | 4 | 0 | Clean URL 0 score, missing HTTPS non-conclusive rule R12, IP phishing High risk, `@` + brand spoofing |
| `tests/test_ml.py` | 2 | 2 | 0 | Trained Random Forest model loading & probability ordering, missing model graceful fallback |
| `tests/test_risk.py` | 4 | 4 | 0 | Score tier boundaries (0/34/35/64/65/100), end-to-end Legitimate & High-Risk scans, invalid URL handling |
| `tests/test_database.py` | 1 | 1 | 0 | SQLite insert, get by ID, search, category filter, dashboard KPI aggregation, delete single, clear all |
| **Total** | **31** | **31** | **0** | **100% Pass Rate** |

---

## 2. Manual Application & Live GUI Test Results

All manual tests were executed directly against the running Tkinter desktop application (`python main.py`) using harmless test strings (no external websites were visited).

| Test ID | Test Case | Input / Action | Expected Result | Actual Result | Pass / Fail | Remarks |
|---|---|---|---|---|---|---|
| TC-01 | Legitimate sample URL | `https://docs.python.org/3/library/urllib.parse.html` | Low Risk (<35), 0 rules triggered, Legitimate ML | Score **21/100 (Low Risk)**, 0/14 rules triggered, ML: Legitimate (61.6% conf.) | **PASS** | Captured in `03_legitimate_result.png` |
| TC-02 | Suspicious medium-risk URL | `https://account-portal-help.xyz/docs/guide` | Medium Risk (35–64), clear explanation | Score **61/100 (Medium Risk)**, R05/R08/R11 triggered | **PASS** | Captured in `04_suspicious_medium_result.png` |
| TC-03 | High-risk phishing URL | `http://secure-paypal-verification.login-update.xyz/webscr?cmd=login&user=verify` | High Risk (>=65), multiple high-severity rules + Phishing ML | Score **98/100 (High Risk)**, 6 rules triggered (98/100), ML: Phishing (97.7% conf.) | **PASS** | Captured in `05_high_risk_result.png` & `06_detailed_indicators.png` |
| TC-04 | URL containing IP address & custom port | `http://192.168.1.105:8080/banking/login/verify-account.php` | High Risk, R01 (IP), R05 (Keywords), R09 (Port) triggered | Score **97/100 (High Risk)**, R01/R05/R09/R12 triggered | **PASS** | Verified in live scan & `test_rules.py` |
| TC-05 | URL with `@` symbol & brand impersonation | `http://paypal.com@malicious-verify-portal.xyz/account/confirm` | High Risk, R02/R03/R11 triggered | Score **92/100 (High Risk)**, all expected indicators displayed | **PASS** | Recorded in SQLite history |
| TC-06 | Empty input | `""` (blank field) + click Analyze | Inline validation error; no crash; nothing saved | Validation error shown: *"Please enter a URL before starting analysis."* | **PASS** | Verified in GUI & `test_validator.py` |
| TC-07 | Malformed / invalid URLs | `"not a valid url"`, `"http://"`, `"javascript:alert(1)"` | Rejected cleanly with actionable error message | Rejected cleanly; `is_valid=False`; zero crashes | **PASS** | Covered by 10 parametrized pytest cases |
| TC-08 | Repeated scans & Dashboard update | Run 8 sequential scans across Low/Med/High | Dashboard KPIs, Risk Distribution bar, and Recent Events update live | Total=8 (3 Low, 2 Med, 3 High), Avg 54.8/100 rendered accurately | **PASS** | Captured in `01_dashboard.png` |
| TC-09 | SQLite Scan History retrieval & management | Navigate to Scan History, search, filter, sort, view, delete | Records persist across restarts; search/filter/delete work | All 8 records displayed, color-coded, searchable & inspectable | **PASS** | Captured in `07_scan_history.png` |
| TC-10 | API-disabled offline operation | Default `.env` (`SMARTSHIELD_ENABLE_THREAT_API=false`) | Full local detection works; Threat Intel clearly marked Disabled | Threat Intel card displays `Disabled`; no external network requests sent | **PASS** | Verified across all live scans |

---

## 3. Random Forest Model Evaluation (Held-Out Test Set)

- **Dataset:** 9,971 unique valid URLs (5,000 Legitimate, 4,971 Phishing) from UCI PhiUSIIL Phishing URL Dataset + Open-Source Deep-Path URL Corpus
- **Split:** 7,976 Training / 1,995 Unseen Test (80/20 stratified, deduplicated before split)
- **Accuracy:** `92.23%`
- **Precision (Phishing):** `96.36%`
- **Recall (Phishing):** `87.74%`
- **F1-Score:** `91.85%`
- **ROC-AUC:** `0.9780`
- **Confusion Matrix:** `TN = 967`, `FP = 33`, `FN = 122`, `TP = 873`
