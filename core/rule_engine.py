"""Explainable Rule-Based Detection Engine for SmartShield.

Evaluates extracted URL features against configurable heuristic security rules,
returning transparent risk points and human-readable explanations for each
triggered indicator.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from core.feature_extractor import ExtractedFeatures

# Configurable rule point weights (tunable without modifying core logic)
DEFAULT_RULE_WEIGHTS: Dict[str, int] = {
    "R01_IP_HOSTNAME": 30,
    "R02_BRAND_IMPERSONATION": 28,
    "R03_AT_SYMBOL": 25,
    "R04_SHORTENED_URL": 18,
    "R05_KEYWORDS_SINGLE": 12,
    "R05_KEYWORDS_MULTI": 22,
    "R06_SUBDOMAINS_MODERATE": 14,
    "R06_SUBDOMAINS_EXCESSIVE": 22,
    "R07_URL_LENGTH_LONG": 10,
    "R07_URL_LENGTH_EXTREME": 18,
    "R08_MISLEADING_HOSTNAME": 14,
    "R09_SUSPICIOUS_PORT": 18,
    "R10_DOUBLE_SLASH_PATH": 15,
    "R11_SUSPICIOUS_TLD": 14,
    "R12_MISSING_HTTPS": 10,
    "R13_UNICODE_PUNYCODE": 16,
    "R14_HIGH_SPECIAL_CHARS": 12,
}

TOTAL_RULE_CHECKS = 14


@dataclass
class TriggeredRule:
    """A single security rule triggered during URL analysis."""

    rule_id: str
    title: str
    severity: str  # "High", "Medium", "Low"
    points: int
    explanation: str


@dataclass
class RuleEvaluationResult:
    """Aggregated outcome of the rule-based detection engine."""

    rule_score: int  # Normalized 0..100
    raw_points: int
    risk_level: str  # "Low", "Medium", "High"
    triggered_rules: List[TriggeredRule] = field(default_factory=list)
    total_checks: int = TOTAL_RULE_CHECKS
    passed_checks: int = TOTAL_RULE_CHECKS
    summary: str = ""


class RuleBasedEngine:
    """Configurable heuristic rule engine for phishing URL analysis."""

    def __init__(self, weights: Dict[str, int] | None = None) -> None:
        self.weights = dict(DEFAULT_RULE_WEIGHTS)
        if weights:
            self.weights.update(weights)

    def evaluate(self, extracted: ExtractedFeatures) -> RuleEvaluationResult:
        """Evaluate extracted URL features against all security rules."""
        f = extracted.features
        v = extracted.validated_url
        triggered: List[TriggeredRule] = []

        # R01: IP address used as hostname
        if f["has_ip_address"] == 1:
            triggered.append(
                TriggeredRule(
                    rule_id="R01",
                    title="IP Address Used as Hostname",
                    severity="High",
                    points=self.weights["R01_IP_HOSTNAME"],
                    explanation=(
                        "The URL uses a raw IP address instead of a registered domain name. "
                        "Phishing campaigns frequently host credential-harvesting pages on raw IP servers "
                        "to evade domain-based reputation filters."
                    ),
                )
            )

        # R02: Brand impersonation in subdomain / hyphenated domain / path
        if f["brand_in_subdomain"] == 1:
            brands_str = ", ".join(extracted.matched_brands[:4])
            triggered.append(
                TriggeredRule(
                    rule_id="R02",
                    title="Possible Brand Impersonation Pattern",
                    severity="High",
                    points=self.weights["R02_BRAND_IMPERSONATION"],
                    explanation=(
                        f"Well-known brand name(s) ({brands_str}) appear in the subdomain, "
                        f"compound domain, or path while the registered domain is '{v.domain if v else 'different'}'. "
                        "Attackers often mimic trusted brands to deceive users."
                    ),
                )
            )

        # R03: '@' symbol in URL
        if f["has_at_symbol"] == 1:
            triggered.append(
                TriggeredRule(
                    rule_id="R03",
                    title="Embedded '@' Symbol in URL",
                    severity="High",
                    points=self.weights["R03_AT_SYMBOL"],
                    explanation=(
                        "The URL contains an '@' symbol. Browsers interpret text before '@' as user "
                        "credentials and navigate to the host following it, a classic URL obfuscation trick."
                    ),
                )
            )

        # R04: URL shortening service
        if f["is_shortened_url"] == 1:
            triggered.append(
                TriggeredRule(
                    rule_id="R04",
                    title="URL Shortening Service Detected",
                    severity="Medium",
                    points=self.weights["R04_SHORTENED_URL"],
                    explanation=(
                        f"The link uses the URL shortener '{extracted.shortener_domain}', which hides "
                        "the true destination domain until clicked. Shortened links are commonly used "
                        "to conceal phishing destinations."
                    ),
                )
            )

        # R05: Suspicious phishing keywords
        kw_count = int(f["suspicious_keyword_count"])
        if kw_count >= 2:
            kw_preview = ", ".join(extracted.matched_keywords[:5])
            triggered.append(
                TriggeredRule(
                    rule_id="R05",
                    title="Multiple Phishing-Related Keywords",
                    severity="High",
                    points=self.weights["R05_KEYWORDS_MULTI"],
                    explanation=(
                        f"Detected {kw_count} sensitive or urgency-related keywords ({kw_preview}). "
                        "Combinations of verification, account, or login terms are strong phishing indicators."
                    ),
                )
            )
        elif kw_count == 1:
            kw_preview = extracted.matched_keywords[0]
            triggered.append(
                TriggeredRule(
                    rule_id="R05",
                    title="Suspicious Security/Account Keyword",
                    severity="Low",
                    points=self.weights["R05_KEYWORDS_SINGLE"],
                    explanation=(
                        f"The URL contains the keyword '{kw_preview}'. While legitimate sites also use "
                        "such terms, they warrant verification when combined with unfamiliar domains."
                    ),
                )
            )

        # R06: Unusual subdomain count
        sub_count = int(f["subdomain_count"])
        if sub_count >= 4:
            triggered.append(
                TriggeredRule(
                    rule_id="R06",
                    title="Excessive Subdomain Nesting",
                    severity="High",
                    points=self.weights["R06_SUBDOMAINS_EXCESSIVE"],
                    explanation=(
                        f"The hostname contains {sub_count} subdomain levels. Deep subdomain chains are "
                        "often crafted to push the true registered domain out of view."
                    ),
                )
            )
        elif sub_count == 3:
            triggered.append(
                TriggeredRule(
                    rule_id="R06",
                    title="Elevated Subdomain Depth",
                    severity="Medium",
                    points=self.weights["R06_SUBDOMAINS_MODERATE"],
                    explanation=(
                        f"The hostname uses {sub_count} subdomain levels, which is more complex than "
                        "typical consumer web addresses."
                    ),
                )
            )

        # R07: Excessive URL length
        url_len = int(f["url_length"])
        if url_len > 120:
            triggered.append(
                TriggeredRule(
                    rule_id="R07",
                    title="Extremely Long URL",
                    severity="Medium",
                    points=self.weights["R07_URL_LENGTH_EXTREME"],
                    explanation=(
                        f"The URL is {url_len} characters long. Very long URLs are frequently used "
                        "to hide malicious parameters or obscure the true host in address bars."
                    ),
                )
            )
        elif url_len > 75:
            triggered.append(
                TriggeredRule(
                    rule_id="R07",
                    title="Unusually Long URL",
                    severity="Low",
                    points=self.weights["R07_URL_LENGTH_LONG"],
                    explanation=(
                        f"The URL length ({url_len} characters) exceeds standard web address lengths."
                    ),
                )
            )

        # R08: Misleading hostname structure (multiple hyphens or high digit ratio in domain)
        hostname = v.punycode_hostname if v else ""
        host_hyphens = hostname.count("-")
        host_digits = sum(1 for ch in hostname if ch.isdigit())
        host_digit_ratio = host_digits / max(len(hostname), 1)
        if host_hyphens >= 2 or host_digit_ratio >= 0.30:
            triggered.append(
                TriggeredRule(
                    rule_id="R08",
                    title="Misleading Hostname Structure",
                    severity="Medium",
                    points=self.weights["R08_MISLEADING_HOSTNAME"],
                    explanation=(
                        f"The hostname '{hostname}' contains {host_hyphens} hyphen(s) and "
                        f"{host_digit_ratio:.0%} numeric characters, a pattern commonly seen in "
                        "spoofed or algorithmically generated phishing domains."
                    ),
                )
            )

        # R09: Non-standard port number
        if f["has_suspicious_port"] == 1:
            port_num = v.port if v else "unknown"
            triggered.append(
                TriggeredRule(
                    rule_id="R09",
                    title="Non-Standard Network Port",
                    severity="Medium",
                    points=self.weights["R09_SUSPICIOUS_PORT"],
                    explanation=(
                        f"The URL explicitly specifies non-standard port :{port_num}. Standard public "
                        "websites almost exclusively operate on ports 80 (HTTP) or 443 (HTTPS)."
                    ),
                )
            )

        # R10: Double slash redirect pattern in path
        if f["double_slash_in_path"] == 1:
            triggered.append(
                TriggeredRule(
                    rule_id="R10",
                    title="Double-Slash Redirect Pattern in Path",
                    severity="Medium",
                    points=self.weights["R10_DOUBLE_SLASH_PATH"],
                    explanation=(
                        "An extra '//' sequence appears after the protocol prefix, which is often "
                        "associated with open-redirect chains or deceptive path structuring."
                    ),
                )
            )

        # R11: Suspicious / frequently abused TLD
        if f["suspicious_tld"] == 1:
            tld_name = v.tld if v else "unknown"
            triggered.append(
                TriggeredRule(
                    rule_id="R11",
                    title="High-Risk Top-Level Domain",
                    severity="Medium",
                    points=self.weights["R11_SUSPICIOUS_TLD"],
                    explanation=(
                        f"The domain uses the '.{tld_name}' top-level domain, which has a statistically "
                        "higher incidence of abuse in phishing and spam campaigns."
                    ),
                )
            )

        # R12: Missing HTTPS (explicitly framed as non-conclusive on its own)
        if f["uses_https"] == 0:
            triggered.append(
                TriggeredRule(
                    rule_id="R12",
                    title="Unencrypted HTTP Connection (No HTTPS)",
                    severity="Low",
                    points=self.weights["R12_MISSING_HTTPS"],
                    explanation=(
                        "The URL does not explicitly use HTTPS encryption. Note: missing HTTPS alone "
                        "does not prove a website is phishing, but sensitive credentials should never "
                        "be entered on unencrypted pages."
                    ),
                )
            )

        # R13: Unicode / Punycode domain (IDN homograph risk)
        if v and v.is_unicode:
            triggered.append(
                TriggeredRule(
                    rule_id="R13",
                    title="Internationalized / Punycode Domain",
                    severity="Medium",
                    points=self.weights["R13_UNICODE_PUNYCODE"],
                    explanation=(
                        "The hostname contains non-ASCII Unicode or Punycode ('xn--') characters. "
                        "Attackers can use visually similar characters (homograph attacks) to imitate "
                        "trusted domain names."
                    ),
                )
            )

        # R14: High special character density or heavy query parameters
        if int(f["special_char_count"]) >= 8 or int(f["query_param_count"]) >= 5:
            triggered.append(
                TriggeredRule(
                    rule_id="R14",
                    title="High Special Character / Parameter Density",
                    severity="Low",
                    points=self.weights["R14_HIGH_SPECIAL_CHARS"],
                    explanation=(
                        f"The URL contains {int(f['special_char_count'])} special symbols and "
                        f"{int(f['query_param_count'])} query parameter(s), which can indicate tracking "
                        "redirects or obfuscated phishing payloads."
                    ),
                )
            )

        raw_points = sum(r.points for r in triggered)
        rule_score = min(100, raw_points)

        if rule_score >= 60:
            risk_level = "High"
        elif rule_score >= 25:
            risk_level = "Medium"
        else:
            risk_level = "Low"

        passed_checks = max(0, TOTAL_RULE_CHECKS - len(triggered))
        if not triggered:
            summary = "No heuristic phishing indicators were triggered across all 14 security checks."
        else:
            summary = (
                f"{len(triggered)} of {TOTAL_RULE_CHECKS} heuristic rules triggered "
                f"({rule_score}/100 rule risk score — {risk_level} risk)."
            )

        return RuleEvaluationResult(
            rule_score=rule_score,
            raw_points=raw_points,
            risk_level=risk_level,
            triggered_rules=triggered,
            total_checks=TOTAL_RULE_CHECKS,
            passed_checks=passed_checks,
            summary=summary,
        )
