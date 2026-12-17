"""URL validation, normalization, and safe structural parsing for SmartShield.

This module parses and validates URL strings purely locally without ever
opening the URL, performing DNS lookups, or fetching remote content.
"""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field
from typing import List, Optional
from urllib.parse import urlsplit

MAX_URL_LENGTH = 2048

# Common multi-part public suffixes so domain/subdomain splitting is accurate
MULTI_PART_TLDS = {
    "co.uk", "org.uk", "ac.uk", "gov.uk", "com.au", "net.au", "org.au",
    "co.nz", "co.in", "org.in", "ac.in", "com.pk", "edu.pk", "gov.pk",
    "org.pk", "com.br", "com.cn", "co.jp", "co.za", "com.mx", "com.sg",
    "com.my", "com.tr", "com.sa", "com.eg", "co.kr", "com.tw", "com.hk",
}

ALLOWED_SCHEMES = {"http", "https", "ftp"}

# Validates individual DNS labels (ASCII / punycode)
_LABEL_RE = re.compile(r"^[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$")


@dataclass
class ValidatedURL:
    """Structured result of URL validation and normalization."""

    is_valid: bool
    raw_url: str
    normalized_url: str = ""
    scheme: str = ""
    scheme_assumed: bool = False
    hostname: str = ""
    punycode_hostname: str = ""
    domain: str = ""
    subdomain: str = ""
    tld: str = ""
    port: Optional[int] = None
    path: str = ""
    query: str = ""
    fragment: str = ""
    is_ip: bool = False
    is_unicode: bool = False
    warnings: List[str] = field(default_factory=list)
    error: Optional[str] = None


def _check_ip_address(host: str) -> bool:
    """Return True if host is an IPv4, IPv6, or hex/decimal obfuscated IP."""
    cleaned = host.strip("[]")
    try:
        ipaddress.ip_address(cleaned)
        return True
    except ValueError:
        pass
    # Detect integer/hex obfuscated IPv4 like 0x7f000001 or 2130706433
    if re.fullmatch(r"0x[0-9a-fA-F]+", cleaned):
        return True
    if re.fullmatch(r"\d{8,10}", cleaned):
        return True
    return False


def _split_domain_parts(hostname: str) -> tuple[str, str, str]:
    """Split a hostname into (subdomain, registered_domain, tld)."""
    labels = [lbl for lbl in hostname.split(".") if lbl]
    if len(labels) < 2:
        return "", hostname, ""

    last_two = f"{labels[-2]}.{labels[-1]}"
    if last_two in MULTI_PART_TLDS and len(labels) >= 3:
        tld = last_two
        domain = f"{labels[-3]}.{tld}"
        subdomain = ".".join(labels[:-3])
    else:
        tld = labels[-1]
        domain = f"{labels[-2]}.{tld}"
        subdomain = ".".join(labels[:-2])

    return subdomain, domain, tld


def validate_url(raw_url: str) -> ValidatedURL:
    """Validate and normalize a user-supplied URL string safely.

    Never connects to the network or opens the target URL.
    """
    if raw_url is None or not isinstance(raw_url, str):
        return ValidatedURL(
            is_valid=False,
            raw_url="" if raw_url is None else str(raw_url),
            error="URL input must be a non-empty text string.",
        )

    cleaned = raw_url.strip()
    if not cleaned:
        return ValidatedURL(
            is_valid=False,
            raw_url=raw_url,
            error="Please enter a URL to analyze.",
        )

    warnings: List[str] = []

    if any(ch.isspace() for ch in cleaned):
        return ValidatedURL(
            is_valid=False,
            raw_url=raw_url,
            error="URL contains whitespace characters and appears malformed.",
        )

    if len(cleaned) > MAX_URL_LENGTH:
        warnings.append(
            f"URL exceeds {MAX_URL_LENGTH} characters ({len(cleaned)} chars); "
            "analyzed safely as an unusually long input."
        )

    # Reject dangerous non-web schemes explicitly
    scheme_match = re.match(r"^([a-zA-Z][a-zA-Z0-9+.-]*):", cleaned)
    scheme_assumed = False
    if scheme_match:
        detected_scheme = scheme_match.group(1).lower()
        if detected_scheme not in ALLOWED_SCHEMES:
            # Check if it's actually host:port without scheme (e.g. example.com:8080)
            if "://" not in cleaned and re.match(r"^[a-zA-Z0-9.-]+:\d+(/.*)?$", cleaned):
                normalized = f"http://{cleaned}"
                scheme_assumed = True
                warnings.append("No protocol scheme provided; evaluated assuming HTTP.")
            else:
                return ValidatedURL(
                    is_valid=False,
                    raw_url=raw_url,
                    error=f"Unsupported URL scheme '{detected_scheme}:'. Use http:// or https://.",
                )
        else:
            if not cleaned.lower().startswith(f"{detected_scheme}://"):
                return ValidatedURL(
                    is_valid=False,
                    raw_url=raw_url,
                    error="Malformed URL: missing '://' after protocol scheme.",
                )
            normalized = cleaned
    else:
        normalized = f"http://{cleaned}"
        scheme_assumed = True
        warnings.append("No protocol scheme provided; evaluated assuming HTTP.")

    try:
        parsed = urlsplit(normalized)
    except ValueError as exc:
        return ValidatedURL(
            is_valid=False,
            raw_url=raw_url,
            error=f"Malformed URL syntax: {exc}",
        )

    scheme = parsed.scheme.lower()
    raw_host = parsed.hostname
    if not raw_host:
        return ValidatedURL(
            is_valid=False,
            raw_url=raw_url,
            error="Could not extract a valid hostname from the URL.",
        )

    # Validate port safely
    port: Optional[int] = None
    try:
        port = parsed.port
    except ValueError:
        return ValidatedURL(
            is_valid=False,
            raw_url=raw_url,
            error="URL contains an invalid port number.",
        )

    is_ip = _check_ip_address(raw_host)
    is_unicode = any(ord(ch) > 127 for ch in raw_host) or "xn--" in raw_host.lower()

    # Handle IDN / Unicode domains safely via idna
    punycode_host = raw_host.lower()
    if not is_ip:
        try:
            punycode_host = raw_host.encode("idna").decode("ascii").lower()
        except UnicodeError:
            return ValidatedURL(
                is_valid=False,
                raw_url=raw_url,
                error="Hostname contains invalid internationalized (IDN) characters.",
            )

        if ".." in punycode_host or punycode_host.startswith(".") or punycode_host.endswith("."):
            return ValidatedURL(
                is_valid=False,
                raw_url=raw_url,
                error="Hostname contains malformed dot placement.",
            )

        labels = punycode_host.split(".")
        if len(labels) < 2 and punycode_host != "localhost":
            return ValidatedURL(
                is_valid=False,
                raw_url=raw_url,
                error="Hostname must include a valid top-level domain (e.g., .com, .org).",
            )

        for label in labels:
            if not _LABEL_RE.match(label):
                return ValidatedURL(
                    is_valid=False,
                    raw_url=raw_url,
                    error=f"Hostname label '{label}' contains invalid characters.",
                )

        tld = labels[-1]
        if punycode_host != "localhost" and (len(tld) < 2 or tld.isdigit()):
            return ValidatedURL(
                is_valid=False,
                raw_url=raw_url,
                error=f"Top-level domain '.{tld}' is not valid.",
            )

        subdomain, domain, tld = _split_domain_parts(punycode_host)
    else:
        subdomain = ""
        domain = raw_host
        tld = ""

    return ValidatedURL(
        is_valid=True,
        raw_url=raw_url,
        normalized_url=normalized,
        scheme=scheme,
        scheme_assumed=scheme_assumed,
        hostname=raw_host.lower(),
        punycode_hostname=punycode_host,
        domain=domain,
        subdomain=subdomain,
        tld=tld,
        port=port,
        path=parsed.path or "",
        query=parsed.query or "",
        fragment=parsed.fragment or "",
        is_ip=is_ip,
        is_unicode=is_unicode,
        warnings=warnings,
        error=None,
    )
