"""Hybrid Risk Assessment & End-to-End URL Analysis Orchestrator for SmartShield.

Combines:
  1. URL Validation & Structural Parsing
  2. Feature Extraction (21 lexical/structural features)
  3. Explainable Rule-Based Detection (0-100)
  4. Random Forest Machine Learning Classification (0-100 probability score)
  5. Optional External Threat Intelligence (only when configured & consented)

Scoring Methodology (Transparent & Configurable):
  - Local mode (Rule + ML):
        Final Score = round(0.45 * Rule_Score + 0.55 * ML_Risk_Score)
  - Full Hybrid mode (Rule + ML + Available Threat Intelligence):
        Final Score = round(0.35 * Rule_Score + 0.45 * ML_Risk_Score + 0.20 * TI_Score)
  - Fallback mode (ML unavailable):
        Final Score = Rule_Score
  - Risk Categories:
        0  - 34 : Low Risk
        35 - 64 : Medium Risk
        65 - 100: High Risk

All outputs are risk estimates and explicitly include a non-guarantee disclaimer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

from core.feature_extractor import ExtractedFeatures, extract_features
from core.ml_engine import MLDetectionEngine, MLPredictionResult
from core.rule_engine import RuleBasedEngine, RuleEvaluationResult
from core.threat_intelligence import ThreatIntelResult, ThreatIntelligenceClient
from core.url_validator import ValidatedURL, validate_url

DISCLAIMER_TEXT = (
    "Disclaimer: SmartShield provides automated heuristic and machine learning risk "
    "estimates based on URL structure. These scores are decision-support indicators "
    "and cannot guarantee that a website is completely safe or definitively malicious."
)


@dataclass
class HybridRiskReport:
    """Complete explainable URL security analysis report."""

    scan_timestamp: str
    validated_url: ValidatedURL
    extracted_features: Optional[ExtractedFeatures] = None
    rule_result: Optional[RuleEvaluationResult] = None
    ml_result: Optional[MLPredictionResult] = None
    threat_intel: Optional[ThreatIntelResult] = None
    final_risk_score: int = 0  # 0..100
    risk_category: str = "Low"  # "Low", "Medium", "High"
    scoring_breakdown: str = ""
    recommendations: List[str] = field(default_factory=list)
    disclaimer: str = DISCLAIMER_TEXT


def categorize_risk(score: int) -> str:
    """Map numeric risk score (0-100) to Low, Medium, or High."""
    if score >= 65:
        return "High"
    if score >= 35:
        return "Medium"
    return "Low"


def build_recommendations(
    risk_category: str,
    rule_result: RuleEvaluationResult,
    ml_result: MLPredictionResult,
    threat_intel: ThreatIntelResult,
) -> List[str]:
    """Generate actionable, context-aware security recommendations."""
    recs: List[str] = []
    rule_ids = {r.rule_id for r in rule_result.triggered_rules}

    if risk_category == "High":
        recs.append(
            "Avoid opening this link or entering passwords, financial details, or personal information."
        )
        recs.append(
            "If this link claims to come from a known service, navigate manually by typing the official website address into your browser."
        )
    elif risk_category == "Medium":
        recs.append(
            "Proceed with caution and verify the sender and exact registered domain before interacting with the page."
        )
        recs.append(
            "Do not submit sensitive credentials unless you independently confirm the website's authenticity."
        )
    else:
        recs.append(
            "No major URL-level phishing indicators were detected, though standard browsing vigilance is always recommended."
        )

    if "R01" in rule_ids:
        recs.append(
            "Legitimate consumer services rarely ask users to sign in via raw IP addresses; treat IP-hosted login links as untrusted."
        )
    if "R02" in rule_ids:
        recs.append(
            "Inspect the registered domain carefully — brand names in subdomains or hyphenated prefixes do not indicate official ownership."
        )
    if "R04" in rule_ids:
        recs.append(
            "Use a trusted URL expander to inspect the final destination before clicking shortened links."
        )
    if "R12" in rule_ids:
        recs.append(
            "This link does not specify HTTPS encryption; avoid submitting sensitive data over unencrypted HTTP connections."
        )
    if "R13" in rule_ids:
        recs.append(
            "Inspect internationalized or Punycode domains carefully for visually similar substitute characters."
        )
    if threat_intel.available and threat_intel.status in ("Malicious", "Suspicious"):
        recs.append(
            f"External threat intelligence ({threat_intel.provider}) flagged this URL as {threat_intel.status}; block or report the link."
        )
    if ml_result.available and ml_result.predicted_label == "Phishing" and risk_category != "High":
        recs.append(
            "The machine learning classifier detected structural similarity to known phishing URLs; verify the source before trusting it."
        )

    return recs


class SmartShieldAnalyzer:
    """High-level analysis agent coordinating all SmartShield detection engines."""

    def __init__(
        self,
        rule_engine: RuleBasedEngine | None = None,
        ml_engine: MLDetectionEngine | None = None,
        threat_client: ThreatIntelligenceClient | None = None,
        rule_weight: float = 0.45,
        ml_weight: float = 0.55,
    ) -> None:
        self.rule_engine = rule_engine or RuleBasedEngine()
        self.ml_engine = ml_engine or MLDetectionEngine()
        self.threat_client = threat_client or ThreatIntelligenceClient()
        self.rule_weight = rule_weight
        self.ml_weight = ml_weight

    def analyze_url(self, raw_url: str, allow_external_api: bool = False) -> HybridRiskReport:
        """Validate and analyze a URL, returning a complete HybridRiskReport."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        validated = validate_url(raw_url)

        if not validated.is_valid:
            return HybridRiskReport(
                scan_timestamp=timestamp,
                validated_url=validated,
                final_risk_score=0,
                risk_category="Invalid",
                scoring_breakdown="Analysis aborted due to invalid URL format.",
                recommendations=["Verify the URL syntax and ensure it includes a valid domain name."],
            )

        extracted = extract_features(validated)
        rule_result = self.rule_engine.evaluate(extracted)
        ml_result = self.ml_engine.predict(extracted)
        threat_intel = self.threat_client.lookup(
            validated.normalized_url,
            user_consented=allow_external_api,
        )

        final_score, breakdown = self._compute_hybrid_score(rule_result, ml_result, threat_intel)
        risk_category = categorize_risk(final_score)
        recommendations = build_recommendations(risk_category, rule_result, ml_result, threat_intel)

        return HybridRiskReport(
            scan_timestamp=timestamp,
            validated_url=validated,
            extracted_features=extracted,
            rule_result=rule_result,
            ml_result=ml_result,
            threat_intel=threat_intel,
            final_risk_score=final_score,
            risk_category=risk_category,
            scoring_breakdown=breakdown,
            recommendations=recommendations,
            disclaimer=DISCLAIMER_TEXT,
        )

    def _compute_hybrid_score(
        self,
        rule_result: RuleEvaluationResult,
        ml_result: MLPredictionResult,
        threat_intel: ThreatIntelResult,
    ) -> tuple[int, str]:
        """Combine available detection engine scores transparently."""
        r_score = rule_result.rule_score

        if ml_result.available and threat_intel.available and threat_intel.ti_risk_score is not None:
            m_score = ml_result.ml_risk_score
            t_score = threat_intel.ti_risk_score
            combined = int(round(0.35 * r_score + 0.45 * m_score + 0.20 * t_score))
            combined = max(0, min(100, combined))
            breakdown = (
                f"Hybrid Score = 35% Rule Engine ({r_score}) + "
                f"45% Random Forest ML ({m_score}) + "
                f"20% Threat Intelligence ({t_score}) = {combined}/100"
            )
            return combined, breakdown

        if ml_result.available:
            m_score = ml_result.ml_risk_score
            combined = int(round(self.rule_weight * r_score + self.ml_weight * m_score))
            combined = max(0, min(100, combined))
            breakdown = (
                f"Hybrid Score = {int(self.rule_weight * 100)}% Rule Engine ({r_score}) + "
                f"{int(self.ml_weight * 100)}% Random Forest ML ({m_score}) = {combined}/100 "
                f"(Threat Intel: {threat_intel.status})"
            )
            return combined, breakdown

        # Fallback if ML model is not available
        combined = max(0, min(100, r_score))
        breakdown = (
            f"Rule-Only Fallback Score = 100% Rule Engine ({r_score}) = {combined}/100 "
            f"(ML Engine unavailable; Threat Intel: {threat_intel.status})"
        )
        return combined, breakdown
