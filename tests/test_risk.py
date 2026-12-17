"""Automated tests for SmartShield Hybrid Risk Assessment & Threat Intel Fallback."""

from core.risk_assessment import SmartShieldAnalyzer, categorize_risk


def test_categorize_risk_boundaries():
    assert categorize_risk(0) == "Low"
    assert categorize_risk(34) == "Low"
    assert categorize_risk(35) == "Medium"
    assert categorize_risk(64) == "Medium"
    assert categorize_risk(65) == "High"
    assert categorize_risk(100) == "High"


def test_end_to_end_legitimate_scan():
    analyzer = SmartShieldAnalyzer()
    report = analyzer.analyze_url("https://docs.python.org/3/library/urllib.parse.html")
    assert report.validated_url.is_valid is True
    assert report.risk_category == "Low"
    assert report.final_risk_score < 35
    assert report.threat_intel is not None
    assert report.threat_intel.status == "Disabled"
    assert "cannot guarantee" in report.disclaimer.lower()


def test_end_to_end_high_risk_phishing_scan():
    analyzer = SmartShieldAnalyzer()
    report = analyzer.analyze_url(
        "http://secure-paypal-verification.login-update.xyz/webscr?cmd=login&user=verify"
    )
    assert report.validated_url.is_valid is True
    assert report.risk_category == "High"
    assert report.final_risk_score >= 65
    assert len(report.recommendations) >= 2


def test_invalid_url_handled_cleanly():
    analyzer = SmartShieldAnalyzer()
    report = analyzer.analyze_url("")
    assert report.validated_url.is_valid is False
    assert report.risk_category == "Invalid"
