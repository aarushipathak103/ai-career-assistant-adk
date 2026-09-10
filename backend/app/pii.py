"""PII detection and masking utilities for resumes and model inputs."""

from __future__ import annotations

import re
from typing import Any

_PATTERNS = {
    "email": re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    "phone": re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{4,5}(?!\w)"),
}

def mask_name(name: str | None) -> str | None:
    """Convert a full name to initials for safe UI/model use."""
    if not name:
        return name

    parts = name.strip().split()

    if len(parts) == 1:
        return parts[0][0].upper()

    return f"{parts[0][0]}{parts[-1][0]}".upper()

def detect_pii(text: str) -> dict[str, int]:
    """Return counts only—never return the sensitive values themselves."""
    return {kind: len(pattern.findall(text)) for kind, pattern in _PATTERNS.items() if pattern.search(text)}


def redact_pii(text: str) -> str:
    """Replace known PII with stable placeholders before model processing or display."""
    redacted = text
    for kind, pattern in _PATTERNS.items():
        redacted = pattern.sub(f"[{kind.upper()}_REDACTED]", redacted)
    return redacted


def mask_value(value: str | None, visible: int = 2) -> str | None:
    """Mask a single value for the UI while preserving a tiny recognition hint."""
    if not value:
        return value
    if "@" in value:
        local, domain = value.split("@", 1)
        return f"{local[:visible]}***@{domain}"
    return f"{'*' * max(len(value) - visible, 0)}{value[-visible:]}"


def redact_profile(profile: dict[str, Any]) -> dict[str, Any]:
    """Create a safe-to-display/model-safe copy without modifying the source profile.

    The raw `profile` from parse_resume() legitimately contains unmasked
    email/phone for exactly two consumers: the Streamlit "reveal PII" opt-in
    display, and generating the candidate's own tailored resume PDF (which
    must show real contact details). Every other consumer — agents, logs,
    guardrails, default UI — must call this function first.
    """
    safe = dict(profile)
    safe["name"] = mask_name(profile.get("name"))
    safe["email"] = mask_value(profile.get("email"))
    safe["phone"] = mask_value(profile.get("phone"))
    if isinstance(safe.get("raw_text"), str):
        safe["raw_text"] = redact_pii(safe["raw_text"])
    return safe


def find_leaked_pii(data: Any, exempt_keys: set[str] = frozenset({"email", "phone", "contact"})) -> dict[str, int]:
    """Recursively scan a JSON-like structure for PII in fields that
    shouldn't contain it. Returns aggregate counts by kind (never the values)."""
    findings: dict[str, int] = {}

    def _scan(value: Any, key: str | None = None) -> None:
        if isinstance(value, str):
            if key in exempt_keys:
                return
            for kind, count in detect_pii(value).items():
                findings[kind] = findings.get(kind, 0) + count
        elif isinstance(value, dict):
            for k, v in value.items():
                _scan(v, k)
        elif isinstance(value, list):
            for item in value:
                _scan(item, key)

    _scan(data)
    return findings
