"""Shared fixtures and pytest-bdd hooks for 04-bdd-pytest."""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any, Generator
from urllib.parse import urlparse

# Ensure `04-bdd-pytest/` is on sys.path even when invoked from the monorepo root.
_SUBPROJECT_ROOT = Path(__file__).resolve().parent
if str(_SUBPROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_SUBPROJECT_ROOT))

import pytest
from playwright.sync_api import Browser, ConsoleMessage, Page, Playwright, Request, Response

from pages.cart_page import CartPage
from pages.login_page import LoginPage

logger = logging.getLogger(__name__)
AUTH_STATE_PATH = _SUBPROJECT_ROOT / ".auth" / "standard_user.json"


def _strip_query(url: str) -> str:
    return url.split("?", 1)[0]


def _origin(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}".lower()


def _attach_health_monitor(page: Page, target_origin: str) -> list[str]:
    failures: list[str] = []

    def on_page_error(exc: Exception) -> None:
        message = f"Uncaught pageerror: {exc}"
        logger.error(message)
        failures.append(message)

    def on_console(msg: ConsoleMessage) -> None:
        if msg.type == "error":
            logger.warning("Browser console error: %s", msg.text)

    def on_request_failed(req: Request) -> None:
        logger.warning("Network request failed: %s %s (%s)", req.method, _strip_query(req.url), req.failure)

    def on_response(resp: Response) -> None:
        if resp.status < 500:
            return
        entry = f"HTTP {resp.status} on {resp.request.method} {_strip_query(resp.url)}"
        if not target_origin or _origin(resp.url) == target_origin:
            logger.error("Same-origin server error: %s", entry)
            failures.append(entry)
        else:
            logger.warning("Third-party server error (warning only): %s", entry)

    page.on("pageerror", on_page_error)
    page.on("console", on_console)
    page.on("requestfailed", on_request_failed)
    page.on("response", on_response)
    return failures


@pytest.fixture(scope="session", autouse=True)
def configure_test_id_attribute(playwright: Playwright) -> None:
    """Align Playwright's get_by_test_id() with SauceDemo's `data-test` attribute."""
    playwright.selectors.set_test_id_attribute("data-test")


@pytest.fixture(scope="session")
def auth_storage_state(browser: Browser, base_url: str) -> Path:
    """Authenticate once as standard_user and persist storage_state for cart BDD scenarios."""
    AUTH_STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    context = browser.new_context(base_url=base_url)
    page = context.new_page()
    try:
        login_page = LoginPage(page)
        login_page.open()
        login_page.login("standard_user", "secret_sauce")
        login_page.expect_catalog_loaded()
        context.storage_state(path=str(AUTH_STATE_PATH))
        logger.info("Persisted BDD storage_state to %s", AUTH_STATE_PATH)
    finally:
        context.close()
    return AUTH_STATE_PATH


@pytest.fixture(autouse=True)
def monitor_default_page_health(
    request: pytest.FixtureRequest,
    base_url: str,
) -> Generator[None, None, None]:
    """Attach same-origin health listeners to unauthenticated BDD scenarios using `page`."""
    if "page" not in request.fixturenames:
        yield
        return
    page: Page = request.getfixturevalue("page")
    failures = _attach_health_monitor(page, _origin(base_url))
    yield
    if failures:
        pytest.fail("Same-origin page health check failed:\n- " + "\n- ".join(failures))


@pytest.fixture
def authenticated_page(
    browser: Browser,
    base_url: str,
    auth_storage_state: Path,
) -> Generator[Page, None, None]:
    """Provide an isolated pre-authenticated Page for shopping cart BDD scenarios."""
    context = browser.new_context(
        base_url=base_url,
        storage_state=str(auth_storage_state),
    )
    page = context.new_page()
    failures = _attach_health_monitor(page, _origin(base_url))
    try:
        yield page
    finally:
        context.close()

    if failures:
        pytest.fail("Same-origin authenticated page health check failed:\n- " + "\n- ".join(failures))


@pytest.fixture
def login_page(page: Page) -> LoginPage:
    """Inject an unauthenticated LoginPage for login.feature scenarios."""
    return LoginPage(page)


@pytest.fixture
def cart_page(authenticated_page: Page) -> CartPage:
    """Inject a pre-authenticated CartPage for shopping_cart.feature scenarios."""
    return CartPage(authenticated_page)


def pytest_bdd_step_error(
    request: pytest.FixtureRequest,
    feature: Any,
    scenario: Any,
    step: Any,
    step_func: Any,
    step_func_args: dict[str, Any],
    exception: Exception,
) -> None:
    """Log structured Gherkin Feature / Scenario / Step metadata when a BDD step fails."""
    logger.error(
        "BDD step failed | Feature=%r | Scenario=%r | Step='%s %s' | Error=%s",
        feature.name,
        scenario.name,
        step.keyword,
        step.name,
        exception,
    )
