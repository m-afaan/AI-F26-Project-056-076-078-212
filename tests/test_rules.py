"""Automated tests for SmartShield Rule-Based Detection Engine."""

from core.feature_extractor import extract_features
from core.rule_engine import RuleBasedEngine


def test_clean_legitimate_url_low_rule_score():
    engine = RuleBasedEngine()
    ext = extract_features("https://www.wikipedia.org/wiki/Python_programming")
    res = engine.evaluate(ext)
    assert res.rule_score == 0
    assert res.risk_level == "Low"
    assert len(res.triggered_rules) == 0


def test_missing_https_alone_is_not_high_risk():
    engine = RuleBasedEngine()
    ext = extract_features("http://www.example.com/about")
    res = engine.evaluate(ext)
    assert res.risk_level == "Low"
    assert res.rule_score <= 15
    assert any(r.rule_id == "R12" for r in res.triggered_rules)
    r12 = next(r for r in res.triggered_rules if r.rule_id == "R12")
    assert "alone" in r12.explanation.lower()


def test_ip_phishing_url_triggers_high_risk():
    engine = RuleBasedEngine()
    ext = extract_features("http://192.168.1.105:8080/banking/login/verify-account.php")
    res = engine.evaluate(ext)
    rule_ids = {r.rule_id for r in res.triggered_rules}
    assert "R01" in rule_ids
    assert "R05" in rule_ids
    assert "R09" in rule_ids
    assert res.risk_level == "High"
    assert res.rule_score >= 60


def test_brand_impersonation_and_at_symbol():
    engine = RuleBasedEngine()
    ext = extract_features("http://paypal.com@evil-login-verify.xyz/confirm")
    res = engine.evaluate(ext)
    rule_ids = {r.rule_id for r in res.triggered_rules}
    assert "R03" in rule_ids
    assert "R11" in rule_ids
    assert res.rule_score >= 60
