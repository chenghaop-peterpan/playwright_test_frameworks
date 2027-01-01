"""Pytest fixtures for 02-classic-pom: storage_state auth reuse, POM injection, and browser health monitoring."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any, Generator

# Ensure `02-classic-pom/` is on sys.path even when pytest is invoked from the monorepo root or IDE Test Explorer.
_SUBPROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_SUBPROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_SUBPROJECT_ROOT))

import pytest
from playwright.sync_api import Browser, ConsoleMessage, Page, Playwright, Request, Response

from src.pages.cart_page import CartPage
from src.pages.inventory_page import InventoryPage
from src.pages.login_page import LoginPage
from src.utils.helpers import PROJECT_ROOT, extract_origin, load_test_data, strip_query_string

logger = logging.getLogger(__name__)
AUTH_STATE_PATH = PROJECT_ROOT / ".auth" / "standard_user.json"


def _attach_browser_health_monitor(page: Page, target_origin: str) -> list[str]:
    """Attach same-origin error listeners to a page and return the failure collector list."""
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


@pytest.fixture(scope="session", autouse=True)
def configure_test_id_attribute(playwright: Playwright) -> None:
    """Align Playwright's get_by_test_id() with SauceDemo's `data-test` attribute."""
    playwright.selectors.set_test_id_attribute("data-test")


@pytest.fixture(scope="session")
def test_data() -> dict[str, Any]:
    """Load SauceDemo credentials and checkout test data once per session."""
    return load_test_data()


@pytest.fixture(scope="session")
def auth_storage_state(
    browser: Browser,
    base_url: str,
    test_data: dict[str, Any],
) -> Path:
    """Authenticate once as standard_user and persist storage_state to .auth/standard_user.json."""
    AUTH_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    account = test_data["standard_user"]

    context = browser.new_context(base_url=base_url)
    page = context.new_page()
    try:
        login_page = LoginPage(page)
        login_page.open()
        login_page.login(account["username"], account["password"])

        inventory_page = InventoryPage(page)
        inventory_page.expect_loaded()

        context.storage_state(path=str(AUTH_STATE_PATH))
        logger.info("Persisted authenticated storage_state to %s", AUTH_STATE_PATH)
    finally:
        context.close()

    return AUTH_STATE_PATH


@pytest.fixture(autouse=True)
def monitor_default_page_health(request: pytest.FixtureRequest, base_url: str) -> Generator[None, None, None]:
    """Enforce same-origin health monitoring on unauthenticated tests using the default `page` fixture."""
    if "page" not in request.fixturenames:
        yield
        return

    page: Page = request.getfixturevalue("page")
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
    """Provide an isolated pre-authenticated Page reusing .auth/standard_user.json."""
    context = browser.new_context(
        base_url=base_url,
        storage_state=str(auth_storage_state),
    )
    page = context.new_page()
    failures = _attach_browser_health_monitor(page, extract_origin(base_url))
    try:
        yield page
    finally:
        context.close()

    if failures:
        pytest.fail("Same-origin authenticated page health check failed:\n- " + "\n- ".join(failures))


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    """Inject an unauthenticated LoginPage for authentication tests."""
    return LoginPage(page)


@pytest.fixture
def inventory_page(authenticated_page: Page) -> InventoryPage:
    """Inject a pre-authenticated InventoryPage backed by storage_state."""
    return InventoryPage(authenticated_page)


@pytest.fixture
def cart_page(authenticated_page: Page) -> CartPage:
    """Inject a pre-authenticated CartPage sharing the active authenticated_page session."""
    return CartPage(authenticated_page)
