"""Automated tests for SmartShield URL validator."""

import pytest
from core.url_validator import validate_url


def test_valid_https_url():
    res = validate_url("https://docs.python.org/3/library/urllib.parse.html")
    assert res.is_valid is True
    assert res.scheme == "https"
    assert res.scheme_assumed is False
    assert res.domain == "python.org"
    assert res.subdomain == "docs"
    assert res.tld == "org"
    assert res.is_ip is False


def test_missing_scheme_assumed_http():
    res = validate_url("www.example.com/login")
    assert res.is_valid is True
    assert res.scheme == "http"
    assert res.scheme_assumed is True
    assert res.normalized_url == "http://www.example.com/login"
    assert len(res.warnings) >= 1


def test_ipv4_url():
    res = validate_url("http://192.168.1.105:8080/banking/login")
    assert res.is_valid is True
    assert res.is_ip is True
    assert res.port == 8080
    assert res.hostname == "192.168.1.105"


def test_unicode_idn_domain():
    res = validate_url("https://münchen.de/info")
    assert res.is_valid is True
    assert res.is_unicode is True
    assert "xn--" in res.punycode_hostname


@pytest.mark.parametrize(
    "bad_input",
    [
        "",
        "   ",
        None,
        "http://",
        "not a valid url with spaces",
        "javascript:alert(1)",
        "https://no_tld_here",
        "http://example..com/test",
        "http://example.com:99999/test",
        "http:missing-slashes.com",
    ],
)
def test_invalid_and_malformed_urls(bad_input):
    res = validate_url(bad_input)
    assert res.is_valid is False
    assert res.error is not None


def test_extremely_long_url_handled_safely():
    long_url = "https://example.com/" + ("a" * 2500)
    res = validate_url(long_url)
    assert res.is_valid is True
    assert any("2048" in w for w in res.warnings)
