"""Shared utility helpers for 03-vertical-slice (owned by platform/architect role)."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import Page

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ACTION_TIMEOUT_MS = 20_000
DEFAULT_NAVIGATION_TIMEOUT_MS = 45_000


def strip_query_string(url: str) -> str:
    """Strip query parameters before logging to prevent leaking session tokens."""
    return url.split("?", 1)[0]


def extract_origin(url: str) -> str:
    """Return normalized 'scheme://host[:port]' origin for same-origin health filtering."""
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}".lower()


def configure_page_timeouts(page: Page) -> None:
    """Apply resilient timeouts suitable for Vue.js SPAs on shared demo servers."""
    page.set_default_timeout(DEFAULT_ACTION_TIMEOUT_MS)
    page.set_default_navigation_timeout(DEFAULT_NAVIGATION_TIMEOUT_MS)


def navigate_to(page: Page, path: str) -> None:
    """Navigate using domcontentloaded to avoid stalling on slow third-party fonts/assets."""
    response = page.goto(path, wait_until="domcontentloaded")
    assert response is not None and response.status < 500, (
        f"Server error while navigating to {path!r}: {response}"
    )
