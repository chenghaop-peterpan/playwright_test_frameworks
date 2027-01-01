"""Seed & Same-Origin Health Monitoring Template (conftest_template.py).

Copy this file to `tests/conftest.py` during Stage 3 code generation.
Features:
- Optional `STORAGE_STATE_PATH` seed loading for authenticated apps.
- Autouse Same-Origin health check: fails strictly on uncaught browser JS errors
  (`pageerror`) and same-origin HTTP 5xx responses; logs third-party errors as warnings.
- Strips URL query strings before logging to prevent leaking tokens or secrets.
- Supports `HEALTH_ALLOWLIST` (comma-separated substrings) to suppress known benign noise.
"""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import pytest
from playwright.sync_api import ConsoleMessage, Page, Request, Response

logger = logging.getLogger(__name__)


def _clean_url(url: str) -> str:
    return url.split("?", 1)[0]


def _origin(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}".lower()


def _is_allowlisted(text: str, allowlist: list[str]) -> bool:
    return any(token and token in text for token in allowlist)


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict[str, Any]) -> dict[str, Any]:
    """Load optional pre-authenticated storage_state.json seed when configured."""
    storage_state = os.getenv("STORAGE_STATE_PATH", "").strip()
    if storage_state and Path(storage_state).is_file():
        logger.info("Loading storage_state seed from %s", storage_state)
        return {**browser_context_args, "storage_state": storage_state}
    return browser_context_args


@pytest.fixture(autouse=True)
def monitor_page_health(request: pytest.FixtureRequest, base_url: str) -> Any:
    """Enforce strict same-origin health monitoring on tests that use the `page` fixture."""
    if "page" not in request.fixturenames:
        yield
        return

    page: Page = request.getfixturevalue("page")
    target_origin = _origin(base_url)
    allowlist = [
        item.strip()
        for item in os.getenv("HEALTH_ALLOWLIST", "").split(",")
        if item.strip()
    ]

    same_origin_failures: list[str] = []

    def on_page_error(exc: Exception) -> None:
        message = f"Uncaught pageerror: {exc}"
        if _is_allowlisted(message, allowlist):
            logger.info("Allowlisted %s", message)
            return
        logger.error(message)
        same_origin_failures.append(message)

    def on_console(msg: ConsoleMessage) -> None:
        if msg.type != "error":
            return
        text = msg.text
        if _is_allowlisted(text, allowlist):
            logger.info("Allowlisted console error: %s", text)
            return
        logger.warning("Browser console error: %s", text)

    def on_request_failed(req: Request) -> None:
        clean = _clean_url(req.url)
        failure_text = str(req.failure) if req.failure else "unknown failure"
        logger.warning("Network request failed: %s %s (%s)", req.method, clean, failure_text)

    def on_response(resp: Response) -> None:
        if resp.status < 500:
            return
        clean = _clean_url(resp.url)
        resp_origin = _origin(resp.url)
        entry = f"HTTP {resp.status} on {resp.request.method} {clean}"
        if _is_allowlisted(entry, allowlist):
            logger.info("Allowlisted %s", entry)
            return
        if not target_origin or resp_origin == target_origin:
            logger.error("Same-origin server error: %s", entry)
            same_origin_failures.append(entry)
        else:
            logger.warning("Third-party server error (ignored for strict gate): %s", entry)

    page.on("pageerror", on_page_error)
    page.on("console", on_console)
    page.on("requestfailed", on_request_failed)
    page.on("response", on_response)

    yield

    if same_origin_failures:
        pytest.fail(
            "Same-origin page health check failed:\n- "
            + "\n- ".join(same_origin_failures)
        )
