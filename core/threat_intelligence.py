"""Optional External Threat Intelligence Integration for SmartShield.

Disabled by default. SmartShield operates fully locally without any API keys.
External queries are ONLY sent when:
  1. Configured in .env (SMARTSHIELD_ENABLE_THREAT_API=true + valid API key), AND
  2. The user explicitly consents to external URL lookup for the scan.
"""

from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from typing import Optional

import requests
from dotenv import load_dotenv

load_dotenv()


@dataclass
class ThreatIntelResult:
    """Structured result from an optional external threat intelligence lookup."""

    enabled: bool
    queried: bool
    available: bool
    provider: str
    status: str  # "Disabled", "Consent Required", "Clean", "Suspicious", "Malicious", "Unavailable"
    malicious_count: int = 0
    suspicious_count: int = 0
    harmless_count: int = 0
    ti_risk_score: Optional[int] = None  # 0..100 when available, None otherwise
    details: str = ""


class ThreatIntelligenceClient:
    """Optional external threat intelligence client (VirusTotal v3 / urlscan.io)."""

    def __init__(self) -> None:
        self.reload_config()

    def reload_config(self) -> None:
        load_dotenv(override=True)
        enabled_raw = os.getenv("SMARTSHIELD_ENABLE_THREAT_API", "false").strip().lower()
        self.enabled = enabled_raw in {"true", "1", "yes", "on"}
        self.provider = os.getenv("SMARTSHIELD_THREAT_PROVIDER", "virustotal").strip().lower()
        self.api_key = os.getenv("SMARTSHIELD_THREAT_API_KEY", "").strip()
        try:
            self.timeout = max(1, min(20, int(os.getenv("SMARTSHIELD_API_TIMEOUT", "5"))))
        except ValueError:
            self.timeout = 5

    @property
    def is_configured(self) -> bool:
        return self.enabled and bool(self.api_key)

    def lookup(self, normalized_url: str, user_consented: bool = False) -> ThreatIntelResult:
        """Optionally query external threat intelligence with strict consent & timeout handling."""
        if not self.enabled:
            return ThreatIntelResult(
                enabled=False,
                queried=False,
                available=False,
                provider=self.provider,
                status="Disabled",
                details="External threat intelligence is disabled. Analysis uses local engines only.",
            )

        if not self.api_key:
            return ThreatIntelResult(
                enabled=True,
                queried=False,
                available=False,
                provider=self.provider,
                status="Unavailable",
                details=(
                    "Threat intelligence is enabled in configuration, but no API key was found "
                    "in .env. Continuing with local detection engines."
                ),
            )

        if not user_consented:
            return ThreatIntelResult(
                enabled=True,
                queried=False,
                available=False,
                provider=self.provider,
                status="Consent Required",
                details=(
                    "External lookup was skipped because user consent was not granted. "
                    "URLs are never transmitted to third parties without explicit permission."
                ),
            )

        if self.provider == "virustotal":
            return self._query_virustotal(normalized_url)
        if self.provider == "urlscan":
            return self._query_urlscan(normalized_url)

        return ThreatIntelResult(
            enabled=True,
            queried=False,
            available=False,
            provider=self.provider,
            status="Unavailable",
            details=f"Unsupported threat intelligence provider '{self.provider}'.",
        )

    def _query_virustotal(self, normalized_url: str) -> ThreatIntelResult:
        """Query VirusTotal v3 URL report by base64url-encoded URL ID."""
        try:
            url_id = base64.urlsafe_b64encode(normalized_url.encode("utf-8")).decode("ascii").rstrip("=")
            endpoint = f"https://www.virustotal.com/api/v3/urls/{url_id}"
            headers = {"x-apikey": self.api_key, "Accept": "application/json"}
            resp = requests.get(endpoint, headers=headers, timeout=self.timeout)

            if resp.status_code == 404:
                return ThreatIntelResult(
                    enabled=True,
                    queried=True,
                    available=False,
                    provider="virustotal",
                    status="Unavailable",
                    details="URL has no prior record in VirusTotal. Local risk score is unaffected.",
                )

            if resp.status_code in (401, 403):
                return ThreatIntelResult(
                    enabled=True,
                    queried=True,
                    available=False,
                    provider="virustotal",
                    status="Unavailable",
                    details="VirusTotal API authentication failed. Verify SMARTSHIELD_THREAT_API_KEY.",
                )

            if resp.status_code == 429:
                return ThreatIntelResult(
                    enabled=True,
                    queried=True,
                    available=False,
                    provider="virustotal",
                    status="Unavailable",
                    details="VirusTotal API rate limit reached. Continuing with local analysis.",
                )

            resp.raise_for_status()
            data = resp.json()
            stats = data.get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
            malicious = int(stats.get("malicious", 0))
            suspicious = int(stats.get("suspicious", 0))
            harmless = int(stats.get("harmless", 0))

            if malicious >= 2:
                status = "Malicious"
                ti_score = 95
            elif malicious == 1 or suspicious >= 2:
                status = "Suspicious"
                ti_score = 60
            else:
                status = "Clean"
                ti_score = 5

            return ThreatIntelResult(
                enabled=True,
                queried=True,
                available=True,
                provider="virustotal",
                status=status,
                malicious_count=malicious,
                suspicious_count=suspicious,
                harmless_count=harmless,
                ti_risk_score=ti_score,
                details=(
                    f"VirusTotal vendor detections: {malicious} malicious, "
                    f"{suspicious} suspicious, {harmless} harmless."
                ),
            )
        except requests.Timeout:
            return ThreatIntelResult(
                enabled=True,
                queried=True,
                available=False,
                provider="virustotal",
                status="Unavailable",
                details=f"VirusTotal request timed out after {self.timeout}s. Using local analysis.",
            )
        except requests.RequestException as exc:
            return ThreatIntelResult(
                enabled=True,
                queried=True,
                available=False,
                provider="virustotal",
                status="Unavailable",
                details=f"VirusTotal lookup failed ({type(exc).__name__}). Using local analysis.",
            )

    def _query_urlscan(self, normalized_url: str) -> ThreatIntelResult:
        """Query urlscan.io search API for existing public verdicts."""
        try:
            endpoint = "https://urlscan.io/api/v1/search/"
            headers = {"API-Key": self.api_key, "Accept": "application/json"}
            resp = requests.get(
                endpoint,
                headers=headers,
                params={"q": f'page.url:"{normalized_url}"', "size": 1},
                timeout=self.timeout,
            )
            resp.raise_for_status()
            results = resp.json().get("results", [])
            if not results:
                return ThreatIntelResult(
                    enabled=True,
                    queried=True,
                    available=False,
                    provider="urlscan",
                    status="Unavailable",
                    details="No prior scan found on urlscan.io. Using local analysis.",
                )

            verdict = results[0].get("verdicts", {}).get("overall", {})
            score = int(verdict.get("score", 0))
            malicious = bool(verdict.get("malicious", False))
            if malicious or score >= 50:
                status, ti_score = "Malicious", 90
            elif score > 0:
                status, ti_score = "Suspicious", 55
            else:
                status, ti_score = "Clean", 5

            return ThreatIntelResult(
                enabled=True,
                queried=True,
                available=True,
                provider="urlscan",
                status=status,
                malicious_count=1 if malicious else 0,
                ti_risk_score=ti_score,
                details=f"urlscan.io overall verdict: {status} (score: {score}).",
            )
        except requests.RequestException as exc:
            return ThreatIntelResult(
                enabled=True,
                queried=True,
                available=False,
                provider="urlscan",
                status="Unavailable",
                details=f"urlscan.io lookup failed ({type(exc).__name__}). Using local analysis.",
            )
