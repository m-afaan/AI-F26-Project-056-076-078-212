# SmartShield — Intelligent Phishing & URL Threat Detection Agent

## Team

| Name | Roll Number | GitHub |
|---|---|---|
| Saim Altaf | 24014119-056 | [saim-056](https://github.com/saim-056) |
| Muhammad Afaan | 24014119-076 | [m-afaan](https://github.com/m-afaan) |
| Sheraz Ahmad Baryar | 24014119-078 | [SherazAhmadBaryar](https://github.com/SherazAhmadBaryar) |
| Muzaffar Mehmood | 24014119-212 | [muzaffarmehmoodkhan](https://github.com/muzaffarmehmoodkhan) |

## Idea

**One sentence:** SmartShield is an intelligent Python-based agent that analyzes suspicious URLs using rule-based detection, machine learning and optional threat intelligence, then generates a risk assessment report with safety recommendations.

**Who uses it and why:** Internet users, students and beginners who receive unfamiliar links through email, messaging applications and social media can use SmartShield to assess potentially dangerous URLs. Manually identifying phishing links is difficult because suspicious websites can closely resemble legitimate websites. SmartShield helps users understand potential risks by explaining the indicators behind its decisions.

## Agent Design

**What it perceives (input):**

The agent accepts a URL entered by the user through a Python graphical interface. It validates the URL and extracts features such as URL length, domain structure, number of subdomains, special characters, suspicious keywords, IP-based hostnames and HTTPS usage.

It also uses a labelled phishing and legitimate URL dataset for machine learning. If configured, it can optionally retrieve URL reputation information from an external threat intelligence API.

**How it decides:**

SmartShield uses a hybrid detection approach combining rule-based analysis and a Random Forest machine learning classifier.

1. **URL Validation:** Checks the URL format and extracts its domain and components.
2. **Feature Extraction:** Converts URL characteristics into structured numerical and categorical features.
3. **Rule-Based Detection:** Applies predefined security rules to identify suspicious URL patterns and assigns risk points.
4. **Machine Learning:** Uses a Random Forest model trained on labelled URL data to classify URLs as potentially phishing or legitimate.
5. **Threat Intelligence:** Optionally checks the URL against an available external threat intelligence service when configured and enabled.
6. **Risk Assessment:** Combines the available detection results and assigns an estimated risk score from 0 to 100, with Low, Medium or High risk categories.

The system uses explainable rules alongside machine learning so users can understand the reasons behind its decisions. Machine learning predictions and risk scores are estimates, not guarantees that a website is safe or malicious.

**What it does (output / action):**

The agent displays an analysis report through its graphical interface containing:

- Submitted URL and extracted domain.
- Detected URL characteristics.
- Rule-based detection results.
- Machine learning prediction.
- Estimated risk score and category.
- Threat intelligence result, if available.
- Reasons for suspicious indicators.
- Appropriate safety recommendations.

It also saves scan results locally using SQLite or CSV so users can review previous analyses.

### Diagram

```mermaid
flowchart TD
    A["User enters URL in GUI"] --> B["Validate and normalize URL"]
    B --> C{"Is URL valid?"}
    C -- "No" --> D["Display validation error"]
    D --> A
    C -- "Yes" --> E["Extract URL features"]
    E --> F["Rule-Based Analysis"]
    E --> G["Random Forest ML Prediction"]
    F --> H{"Threat API enabled?"}
    G --> H
    H -- "Yes" --> I["Optional Threat Intelligence Lookup"]
    H -- "No" --> J["Continue with local results"]
    I --> K["Combine available evidence"]
    J --> K
    K --> L["Calculate estimated risk score"]
    L --> M["Classify risk: Low / Medium / High"]
    M --> N["Generate GUI Analysis Report"]
    N --> O["Save Scan History Locally"]
    O --> P["Display Recommendations"]
```

## Tools and Libraries

| Need | What we will use |
|---|---|
| Programming language | Python |
| Graphical interface | Tkinter |
| URL validation and parsing | `urllib.parse`, `re` |
| URL feature extraction | Python, Pandas, NumPy |
| Machine learning | Scikit-learn (Random Forest) |
| Model storage | Joblib |
| External API requests | Requests |
| API configuration | python-dotenv |
| Local scan history | SQLite |
| Testing | pytest |
| Dataset processing | Pandas |

**How to run it:**

After cloning the repository:

```bash
# Create a virtual environment
python -m venv .venv

# Windows activation
.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start the application
python main.py
```

The README will also document the equivalent activation command for Linux and macOS.

The project will include a pre-trained model or a documented local training command and a small sample dataset so users can run it without manually collecting training data.

External threat intelligence will be optional. If an API key is required, it will be stored in a local `.env` file. The repository will contain `.env.example`, and `.env` will be included in `.gitignore`.

## Constraints Check

- [x] Runs from Python scripts on a local computer.
- [x] Does not use n8n, Zapier, GitHub Actions or a hosting service.
- [x] Setup instructions will be documented in README.md and requirements.txt will be included.
- [x] No API keys will be committed. `.env` will be ignored and `.env.example` will document required configuration.
- [x] Can be demonstrated in about five minutes using sample URLs and locally stored data.

## Plan

| Milestone | Goal | Owner |
|---|---|---|
| 1 | Set up the project, create the GUI, implement URL input, validation and feature extraction. | Saim and Afaan |
| 2 | Develop the rule-based detection engine, prepare the labelled dataset and train the Random Forest model. | Sheraz |
| 3 | Integrate the detection components, implement risk assessment, generate reports and save scan history. Add optional API integration if time permits. | Muzaffar and Everyone |
| 4 | Complete integration, test on sample URLs, fix errors, prepare README, requirements.txt, test on a fresh clone and practise the five-minute demonstration. | Everyone |

**Team collaboration:** Work will be completed in ascending roll-number order through individual Git branches and pull requests into `main`. Saim will create the proposal file, Afaan will complete the Idea section, Sheraz will complete Agent Design and the diagram, and Muzaffar will complete Tools, Plan and Risks. Every member will make at least one meaningful commit to `PROPOSAL.md`. All members will participate in project testing and final integration.

## Risks

| What could go wrong | What we will do about it |
|---|---|
| Machine learning model produces incorrect predictions. | Use a labelled dataset, evaluate precision, recall and F1-score, and combine predictions with explainable detection rules. |
| Dataset contains outdated or unrepresentative URLs. | Use a suitable labelled dataset, clean the data and test with separate sample URLs. |
| External API is unavailable or requires an API key. | Keep API integration optional and ensure local rule-based and ML detection work independently. |
| A legitimate URL is incorrectly flagged. | Display the reasons behind each decision and present results as risk assessments rather than absolute judgments. |
| GUI integration causes errors or takes too much time. | Use Tkinter with a simple interface and prioritize the complete analysis workflow over advanced design. |
| Suspicious URLs expose users to unsafe websites. | Analyze URL strings without automatically opening websites or downloading their content. Make external URL submission optional and clearly inform users before sharing a URL with a third-party service. |
| The project exceeds the available development time. | Prioritize validation, feature extraction, rule-based detection, ML classification and local reporting. Remove optional API integration first. |
| Team members encounter Git merge conflicts. | Follow the assigned roll-number order, work in separate branches and edit only assigned sections or files. |
| Project works on one computer but fails on another. | Include requirements.txt, README setup instructions and test the project on a fresh clone. |
