"""Shared conftest for qa-onboarding-agent: sys.path guard, storage_state seed, and Same-Origin health check."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Any, Generator
from urllib.parse import urlparse

# Ensure `qa-onboarding-agent/` is on sys.path even when invoked from the monorepo root.
_SUBPROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_SUBPROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_SUBPROJECT_ROOT))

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
def monitor_page_health(
    request: pytest.FixtureRequest,
    base_url: str,
) -> Generator[None, None, None]:
    """Enforce strict Same-Origin health checks on tests using the `page` fixture."""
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
            return
        logger.error(message)
        same_origin_failures.append(message)

    def on_console(msg: ConsoleMessage) -> None:
        if msg.type == "error" and not _is_allowlisted(msg.text, allowlist):
            logger.warning("Browser console error: %s", msg.text)

    def on_request_failed(req: Request) -> None:
        logger.warning("Network request failed: %s %s (%s)", req.method, _clean_url(req.url), req.failure)

    def on_response(resp: Response) -> None:
        if resp.status < 500:
            return
        entry = f"HTTP {resp.status} on {resp.request.method} {_clean_url(resp.url)}"
        if _is_allowlisted(entry, allowlist):
            return
        if not target_origin or _origin(resp.url) == target_origin:
            logger.error("Same-origin server error: %s", entry)
            same_origin_failures.append(entry)
        else:
            logger.warning("Third-party server error (warning only): %s", entry)

    page.on("pageerror", on_page_error)
    page.on("console", on_console)
    page.on("requestfailed", on_request_failed)
    page.on("response", on_response)

    yield

    if same_origin_failures:
        pytest.fail("Same-origin page health check failed:\n- " + "\n- ".join(same_origin_failures))
