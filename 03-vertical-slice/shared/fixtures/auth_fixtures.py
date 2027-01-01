"""Shared authentication and browser health fixtures loaded via pytest_plugins."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Generator

import pytest
from playwright.sync_api import Browser, ConsoleMessage, Page, Request, Response

from modules.auth.auth_data import ADMIN_ACCOUNT, LOGIN_PATH
from modules.auth.auth_page import AuthPage
from shared.components.sidebar import Sidebar
from shared.utils.helpers import (
    PROJECT_ROOT,
    configure_page_timeouts,
    extract_origin,
    navigate_to,
    strip_query_string,
)

logger = logging.getLogger(__name__)
AUTH_STATE_PATH = PROJECT_ROOT / ".auth" / "admin_user.json"
DASHBOARD_PATH = "/web/index.php/dashboard/index"


def _attach_browser_health_monitor(page: Page, target_origin: str) -> list[str]:
    """Attach same-origin error listeners (fail on pageerror / same-origin 5xx; warn otherwise)."""
    same_origin_failures: list[str] = []

    def on_page_error(exc: Exception) -> None:
        message = f"Uncaught pageerror: {exc}"
        logger.error(message)
        same_origin_failures.append(message)

    def on_console(msg: ConsoleMessage) -> None:
        if msg.type == "error":
            logger.warning("Browser console error: %s", msg.text)

    def on_request_failed(req: Request) -> None:
        clean = strip_query_string(req.url)
        logger.warning("Network request failed: %s %s (%s)", req.method, clean, req.failure)

    def on_response(resp: Response) -> None:
        if resp.status < 500:
            return
        clean = strip_query_string(resp.url)
        entry = f"HTTP {resp.status} on {resp.request.method} {clean}"
        if not target_origin or extract_origin(resp.url) == target_origin:
            logger.error("Same-origin server error: %s", entry)
            same_origin_failures.append(entry)
        else:
            logger.warning("Third-party server error (warning only): %s", entry)

    page.on("pageerror", on_page_error)
    page.on("console", on_console)
    page.on("requestfailed", on_request_failed)
    page.on("response", on_response)
    return same_origin_failures


@pytest.fixture(scope="session")
def auth_storage_state(browser: Browser, base_url: str) -> Path:
    """Authenticate once as Admin and persist the `orangehrm` session cookie to .auth/admin_user.json."""
    AUTH_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)

    context = browser.new_context(base_url=base_url)
    page = context.new_page()
    configure_page_timeouts(page)
    try:
        auth_page = AuthPage(page)
        auth_page.open()
        auth_page.login(ADMIN_ACCOUNT.username, ADMIN_ACCOUNT.password)
        auth_page.expect_dashboard_loaded()

        context.storage_state(path=str(AUTH_STATE_PATH))
        logger.info("Persisted OrangeHRM storage_state to %s", AUTH_STATE_PATH)
    finally:
        context.close()

    return AUTH_STATE_PATH


@pytest.fixture(autouse=True)
def monitor_default_page_health(
    request: pytest.FixtureRequest,
    base_url: str,
) -> Generator[None, None, None]:
    """Apply timeouts and same-origin health monitoring to unauthenticated tests using `page`."""
    if "page" not in request.fixturenames:
        yield
        return

    page: Page = request.getfixturevalue("page")
    configure_page_timeouts(page)
    failures = _attach_browser_health_monitor(page, extract_origin(base_url))
    yield
    if failures:
        pytest.fail("Same-origin page health check failed:\n- " + "\n- ".join(failures))


@pytest.fixture
def authenticated_page(
    browser: Browser,
    base_url: str,
    auth_storage_state: Path,
) -> Generator[Page, None, None]:
    """Provide an isolated pre-authenticated Page already landed on the Dashboard."""
    context = browser.new_context(
        base_url=base_url,
        storage_state=str(auth_storage_state),
    )
    page = context.new_page()
    configure_page_timeouts(page)
    failures = _attach_browser_health_monitor(page, extract_origin(base_url))
    try:
        navigate_to(page, DASHBOARD_PATH)
        Sidebar(page).expect_visible()
        yield page
    finally:
        context.close()

    if failures:
        pytest.fail(
            "Same-origin authenticated page health check failed:\n- "
            + "\n- ".join(failures)
        )


@pytest.fixture
def sidebar(authenticated_page: Page) -> Sidebar:
    """Inject the shared Sidepanel component bound to the active authenticated_page."""
    return Sidebar(authenticated_page)


@pytest.fixture
def login_url_path() -> str:
    """Expose the canonical OrangeHRM login path for auth slice tests."""
    return LOGIN_PATH
