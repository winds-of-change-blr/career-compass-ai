"""Small shared helpers: hashing, date maths, retry, PII detection and redaction."""
from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Callable, Iterator, Optional, Sequence

log = logging.getLogger(__name__)


# ----------------------------------------------------------------- hashing / text
def stable_hash(obj: Any, length: int = 16) -> str:
    blob = json.dumps(obj, sort_keys=True, default=str, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()[:length]


def file_hash(path: Path, length: int = 16) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:length]


def norm_skill(skill: str) -> str:
    return " ".join(str(skill).lower().split())


# ----------------------------------------------------------------- dates
def monday_of(d: date) -> date:
    return d - timedelta(days=d.weekday())


def next_monday(d: date) -> date:
    """First Monday strictly after `d`."""
    return d + timedelta(days=7 - d.weekday())


# ----------------------------------------------------------------- retry
def with_retry(
    fn: Callable[[], Any],
    attempts: int = 3,
    delay: float = 0.1,
    backoff: float = 2.0,
    exceptions: tuple = (OSError,),
    sleep: Callable[[float], None] = time.sleep,
) -> Any:
    """Call fn(); retry transient errors with exponential back-off, re-raise on the last try."""
    wait = delay
    for attempt in range(1, attempts + 1):
        try:
            return fn()
        except exceptions as exc:
            if attempt == attempts:
                raise
            log.warning("transient %s (attempt %d/%d); retrying in %.2fs",
                        type(exc).__name__, attempt, attempts, wait)
            sleep(wait)
            wait *= backoff


# ----------------------------------------------------------------- PII
# Order matters: government IDs are redacted before phone/email patterns run.
_PII_PATTERNS = (
    ("GOV_ID", re.compile(r"(?<!\d)\d{4}\s?\d{4}\s?\d{4}(?!\d)")),            # Aadhaar-style
    ("GOV_ID", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")),                         # PAN
    ("GOV_ID", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),                          # SSN
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
    ("PHONE", re.compile(r"(?<!\d)(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")),  # Indian mobile
    ("PHONE", re.compile(r"(?<![\w])(?:\+\d{1,3}[\s-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)")),
)


def sanitize_text(text: str, kinds: Optional[Sequence[str]] = None) -> tuple[str, list[str]]:
    """Redact PII in `text`. Returns (clean_text, kinds_found). `kinds` limits which kinds apply."""
    found: list[str] = []
    for kind, rx in _PII_PATTERNS:
        if kinds is not None and kind not in kinds:
            continue
        if rx.search(text):
            if kind not in found:
                found.append(kind)
            text = rx.sub(f"[REDACTED:{kind}]", text)
    return text, found


def iter_strings(obj: Any, path: str = "") -> Iterator[tuple[str, str]]:
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from iter_strings(v, f"{path}.{k}" if path else str(k))
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            yield from iter_strings(v, f"{path}[{i}]")


def redact_payload(obj: Any, kinds: Optional[Sequence[str]] = None) -> Any:
    """Deep copy of `obj` with PII redacted in every string value."""
    if isinstance(obj, str):
        return sanitize_text(obj, kinds)[0]
    if isinstance(obj, dict):
        return {k: redact_payload(v, kinds) for k, v in obj.items()}
    if isinstance(obj, list):
        return [redact_payload(v, kinds) for v in obj]
    return obj


def mask_email(email: str) -> str:
    local, _, domain = str(email).partition("@")
    return f"{local[:1]}***@{domain}" if domain else "***"


def safe_name(value: Any) -> str:
    return re.sub(r"[^\w.-]", "_", str(value))[:80] or "unknown"
