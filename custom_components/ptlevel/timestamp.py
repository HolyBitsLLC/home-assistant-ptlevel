"""Parse PTDevices timestamp strings into timezone-aware datetimes.

The PTDevices API renders ``updated_at`` / ``tx_reported_at`` in a few
different shapes depending on the account and endpoint. The observed form uses
an English ordinal suffix and a 12-hour clock, for example
``"Jul 14th 2026, 12:13 PM"``; ISO 8601 and Unix epochs are also accepted.

Home Assistant's ``timestamp`` sensor device class requires a timezone-aware
``datetime``. Values without an explicit zone are interpreted in the Home
Assistant instance time zone, because the vendor renders them in account-local
time. Callers that cannot supply a zone fall back to UTC; that is a last
resort, not a claim that the vendor sends UTC.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime, tzinfo
from typing import Any

_ORDINAL_RE = re.compile(r"(?<=\d)(st|nd|rd|th)\b", re.IGNORECASE)
_WHITESPACE_RE = re.compile(r"\s+")
_EPOCH_RE = re.compile(r"^\d{9,13}(?:\.\d+)?$")

#: Formats tried after the ordinal suffix has been stripped.
_FORMATS = (
    "%b %d %Y, %I:%M %p",
    "%b %d, %Y %I:%M %p",
    "%b %d %Y %I:%M %p",
    "%b %d %Y, %I:%M %p %z",
    "%b %d %Y %I:%M %p %z",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%dT%H:%M:%S",
    "%m/%d/%Y %I:%M %p",
    "%m/%d/%Y %H:%M:%S",
)


def _as_utc(value: datetime, default_time_zone: tzinfo | None) -> datetime:
    """Return an aware UTC datetime, applying a default zone when naive."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=default_time_zone or UTC)
    return value.astimezone(UTC)


def _from_epoch(value: float) -> datetime | None:
    """Convert seconds or milliseconds since the Unix epoch to UTC."""
    if value <= 0:
        return None
    if value > 1e11:
        value = value / 1000.0
    try:
        return datetime.fromtimestamp(value, tz=UTC)
    except (OverflowError, OSError, ValueError):
        return None


def parse_timestamp(
    value: Any, default_time_zone: tzinfo | None = None
) -> datetime | None:
    """Parse a PTDevices timestamp into an aware UTC ``datetime``.

    Returns ``None`` for empty, missing, or unparseable values so the entity
    can report ``unavailable`` instead of raising.
    """
    if value is None or isinstance(value, bool):
        return None

    if isinstance(value, datetime):
        return _as_utc(value, default_time_zone)

    if isinstance(value, (int, float)):
        return _from_epoch(float(value))

    if not isinstance(value, str):
        return None

    text = value.strip()
    if not text:
        return None

    if _EPOCH_RE.match(text):
        return _from_epoch(float(text))

    # ISO 8601, including a trailing ``Z``.
    iso_text = text[:-1] + "+00:00" if text.endswith(("Z", "z")) else text
    try:
        return _as_utc(datetime.fromisoformat(iso_text), default_time_zone)
    except ValueError:
        pass

    cleaned = _WHITESPACE_RE.sub(" ", _ORDINAL_RE.sub("", text)).strip()

    # Explicit zone suffixes that strptime does not cover here.
    for suffix, suffix_zone in ((" UTC", UTC), (" GMT", UTC)):
        if cleaned.upper().endswith(suffix):
            cleaned = cleaned[: -len(suffix)].strip()
            zone = suffix_zone
            break
    else:
        zone = default_time_zone

    for fmt in _FORMATS:
        try:
            parsed = datetime.strptime(cleaned, fmt)
        except ValueError:
            continue
        return _as_utc(parsed, zone)

    return None
