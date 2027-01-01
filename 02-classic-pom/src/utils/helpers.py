"""Shared utility helpers for test data loading, price parsing, and URL sanitization."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ACCOUNTS_FILE = PROJECT_ROOT / "test_data" / "accounts.json"


def load_test_data(path: Path = ACCOUNTS_FILE) -> dict[str, Any]:
    """Load structured JSON test data from the project's test_data directory."""
    return json.loads(path.read_text(encoding="utf-8"))


def parse_price(price_text: str) -> float:
    """Extract numeric USD price value from strings such as '$29.99' or 'Item total: $39.98'."""
    match = re.search(r"\$([0-9]+(?:\.[0-9]+)?)", price_text)
    if not match:
        raise ValueError(f"Could not parse currency amount from {price_text!r}")
    return float(match.group(1))


def strip_query_string(url: str) -> str:
    """Strip query parameters from a URL to prevent logging tokens or secrets."""
    return url.split("?", 1)[0]


def extract_origin(url: str) -> str:
    """Return normalized 'scheme://host[:port]' origin for same-origin comparisons."""
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}".lower()
