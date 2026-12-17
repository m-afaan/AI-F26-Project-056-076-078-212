"""Automated tests for SmartShield URL Feature Extraction Engine."""

import pytest
from core.feature_extractor import FEATURE_NAMES, extract_features


def test_legitimate_url_features():
    ext = extract_features("https://www.github.com/python/cpython")
    f = ext.features
    assert len(f) == len(FEATURE_NAMES)
    assert len(ext.to_vector()) == len(FEATURE_NAMES)
    assert f["uses_https"] == 1
    assert f["has_ip_address"] == 0
    assert f["has_at_symbol"] == 0
    assert f["is_shortened_url"] == 0
    assert f["brand_in_subdomain"] == 0
    assert f["suspicious_keyword_count"] == 0


def test_suspicious_phishing_url_features():
    url = "http://secure-paypal-verification.login-update.xyz/webscr?cmd=login&user=verify"
    ext = extract_features(url)
    f = ext.features
    assert f["uses_https"] == 0
    assert f["suspicious_keyword_count"] >= 3
    assert f["brand_in_subdomain"] == 1
    assert "paypal" in ext.matched_brands
    assert f["suspicious_tld"] == 1
    assert f["query_param_count"] == 2
    assert f["unusual_hostname_pattern"] == 1


def test_ip_port_and_at_symbol_features():
    url = "http://paypal.com@192.168.1.50:8080/login//verify"
    ext = extract_features(url)
    f = ext.features
    assert f["has_at_symbol"] == 1
    assert f["has_ip_address"] == 1
    assert f["has_suspicious_port"] == 1
    assert f["double_slash_in_path"] == 1


def test_shortener_detection():
    ext = extract_features("http://bit.ly/urgent-verify")
    assert ext.features["is_shortened_url"] == 1
    assert ext.shortener_domain == "bit.ly"


def test_invalid_url_raises_value_error():
    with pytest.raises(ValueError):
        extract_features("not a valid url")
