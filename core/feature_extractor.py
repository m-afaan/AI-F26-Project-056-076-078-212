"""URL Feature Extraction Engine for SmartShield.

Extracts 21 lexical, structural, and host-based features from validated URLs
for both the Rule-Based Detection Engine and the Random Forest ML Classifier.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Union
from urllib.parse import parse_qsl

from core.url_validator import ValidatedURL, validate_url

# Canonical ordered feature list used consistently across training and inference
FEATURE_NAMES: List[str] = [
    "url_length",
    "domain_length",
    "subdomain_count",
    "dot_count",
    "hyphen_count",
    "special_char_count",
    "has_ip_address",
    "uses_https",
    "suspicious_keyword_count",
    "has_at_symbol",
    "is_shortened_url",
    "has_suspicious_port",
    "unusual_hostname_pattern",
    "path_length",
    "query_param_count",
    "digit_count",
    "digit_ratio",
    "double_slash_in_path",
    "domain_entropy",
    "suspicious_tld",
    "brand_in_subdomain",
]

SUSPICIOUS_KEYWORDS: List[str] = [
    "login", "signin", "sign-in", "verify", "verification", "update",
    "secure", "security", "account", "banking", "confirm", "password",
    "credential", "wallet", "suspend", "suspended", "unlock", "billing",
    "invoice", "recover", "recovery", "authenticate", "webscr", "cmd",
    "urgent", "alert", "support-desk", "helpdesk", "bonus", "prize",
    "free-gift", "claim", "validate", "reconfirm", "kyc", "otp",
]

TARGETED_BRANDS: List[str] = [
    "paypal", "apple", "icloud", "microsoft", "office365", "onedrive",
    "google", "gmail", "amazon", "netflix", "facebook", "instagram",
    "whatsapp", "linkedin", "chase", "wellsfargo", "citibank", "hsbc",
    "bankofamerica", "binance", "coinbase", "dropbox", "adobe", "dhl",
    "fedex", "usps", "steam", "github", "yahoo", "outlook",
]

URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd",
    "buff.ly", "adf.ly", "cutt.ly", "rb.gy", "shorturl.at", "tiny.cc",
    "rebrand.ly", "bl.ink", "soo.gd", "v.gd", "short.io", "s.id",
    "clck.ru", "bc.vc", "lnkd.in", "bit.do",
}

SUSPICIOUS_TLDS = {
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "click", "zip",
    "mov", "pw", "buzz", "work", "loan", "win", "bid", "men",
    "stream", "gdn", "racing", "download", "icu", "cyou", "cfd",
    "sbs", "rest", "fit",
}

SPECIAL_CHARS = set("@?%=&_~!$;,*+")


@dataclass
class ExtractedFeatures:
    """Container for numerical features and human-readable extraction details."""

    features: Dict[str, Union[int, float]]
    matched_keywords: List[str] = field(default_factory=list)
    matched_brands: List[str] = field(default_factory=list)
    shortener_domain: str = ""
    validated_url: ValidatedURL | None = None

    def to_vector(self) -> List[float]:
        """Return features in the canonical FEATURE_NAMES order."""
        return [float(self.features[name]) for name in FEATURE_NAMES]


def _shannon_entropy(text: str) -> float:
    """Compute Shannon entropy (bits/character) of a string."""
    if not text:
        return 0.0
    counts = Counter(text)
    length = len(text)
    return round(
        -sum((c / length) * math.log2(c / length) for c in counts.values()),
        4,
    )


def _find_matched_keywords(url_lower: str) -> List[str]:
    """Find distinct suspicious phishing keywords in the URL."""
    tokens = set(re.split(r"[^a-z0-9-]+", url_lower))
    matched: List[str] = []
    for kw in SUSPICIOUS_KEYWORDS:
        if kw in tokens or kw in url_lower:
            matched.append(kw)
    return sorted(set(matched))


def _find_brand_impersonation(validated: ValidatedURL) -> List[str]:
    """Detect well-known brand names appearing outside their own registered domain."""
    if validated.is_ip:
        return []
    registered_base = validated.domain.split(".")[0].lower() if validated.domain else ""
    sub_and_path = f"{validated.subdomain} {validated.path} {validated.query}".lower()
    matched: List[str] = []
    for brand in TARGETED_BRANDS:
        # Legitimate if the brand IS the registered domain (e.g. paypal.com, accounts.google.com)
        if registered_base == brand:
            continue
        # Suspicious if brand appears in subdomain, hyphenated domain (e.g. paypal-secure.com), or path
        if brand in validated.subdomain.lower():
            matched.append(brand)
        elif brand in registered_base and registered_base != brand:
            matched.append(brand)
        elif re.search(rf"(?:^|[^a-z0-9]){re.escape(brand)}(?:[^a-z0-9]|$)", sub_and_path):
            matched.append(brand)
    return sorted(set(matched))


def extract_features(url_or_validated: Union[str, ValidatedURL]) -> ExtractedFeatures:
    """Extract structured features from a URL string or ValidatedURL object.

    Raises ValueError if the URL is invalid.
    """
    if isinstance(url_or_validated, str):
        validated = validate_url(url_or_validated)
    else:
        validated = url_or_validated

    if not validated.is_valid:
        raise ValueError(validated.error or "Cannot extract features from an invalid URL.")

    url = validated.normalized_url
    url_lower = url.lower()
    hostname = validated.punycode_hostname
    domain = validated.domain

    url_length = len(url)
    domain_length = len(hostname)
    subdomain_labels = [s for s in validated.subdomain.split(".") if s] if validated.subdomain else []
    subdomain_count = len(subdomain_labels)
    dot_count = url.count(".")
    hyphen_count = url.count("-")
    special_char_count = sum(1 for ch in url if ch in SPECIAL_CHARS)
    has_ip_address = 1 if validated.is_ip else 0
    uses_https = 1 if (validated.scheme == "https" and not validated.scheme_assumed) else 0

    matched_keywords = _find_matched_keywords(url_lower)
    suspicious_keyword_count = len(matched_keywords)

    has_at_symbol = 1 if "@" in url else 0

    shortener_match = domain if domain in URL_SHORTENERS else (
        hostname if hostname in URL_SHORTENERS else ""
    )
    is_shortened_url = 1 if shortener_match else 0

    has_suspicious_port = 1 if (validated.port is not None and validated.port not in (80, 443)) else 0

    clean_path = validated.path.rstrip("/")
    path_length = len(clean_path)
    query_params = parse_qsl(validated.query, keep_blank_values=True) if validated.query else []
    query_param_count = len(query_params)

    digit_count = sum(1 for ch in url if ch.isdigit())
    digit_ratio = round(digit_count / max(url_length, 1), 4)

    # Check for '//' occurring after the scheme separator
    after_scheme = url.split("://", 1)[1] if "://" in url else url
    double_slash_in_path = 1 if "//" in after_scheme else 0

    domain_entropy = _shannon_entropy(hostname)
    suspicious_tld = 1 if validated.tld.lower() in SUSPICIOUS_TLDS else 0

    matched_brands = _find_brand_impersonation(validated)
    brand_in_subdomain = 1 if matched_brands else 0

    # Composite unusual hostname pattern indicator
    domain_digits = sum(1 for ch in hostname if ch.isdigit())
    domain_digit_ratio = domain_digits / max(len(hostname), 1)
    domain_hyphens = hostname.count("-")
    unusual_hostname_pattern = 1 if (
        validated.is_unicode
        or "xn--" in hostname
        or domain_hyphens >= 2
        or domain_digit_ratio >= 0.30
        or subdomain_count >= 3
        or (brand_in_subdomain == 1)
    ) else 0

    feature_dict: Dict[str, Union[int, float]] = {
        "url_length": url_length,
        "domain_length": domain_length,
        "subdomain_count": subdomain_count,
        "dot_count": dot_count,
        "hyphen_count": hyphen_count,
        "special_char_count": special_char_count,
        "has_ip_address": has_ip_address,
        "uses_https": uses_https,
        "suspicious_keyword_count": suspicious_keyword_count,
        "has_at_symbol": has_at_symbol,
        "is_shortened_url": is_shortened_url,
        "has_suspicious_port": has_suspicious_port,
        "unusual_hostname_pattern": unusual_hostname_pattern,
        "path_length": path_length,
        "query_param_count": query_param_count,
        "digit_count": digit_count,
        "digit_ratio": digit_ratio,
        "double_slash_in_path": double_slash_in_path,
        "domain_entropy": domain_entropy,
        "suspicious_tld": suspicious_tld,
        "brand_in_subdomain": brand_in_subdomain,
    }

    return ExtractedFeatures(
        features=feature_dict,
        matched_keywords=matched_keywords,
        matched_brands=matched_brands,
        shortener_domain=shortener_match,
        validated_url=validated,
    )
