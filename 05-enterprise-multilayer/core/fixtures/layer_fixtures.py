"""Layered fixtures (config, headless APIRequestContext, POM, health monitor, visual flags)."""

from __future__ import annotations

import logging
from typing import Any, Generator
from urllib.parse import urlparse

import pytest
from playwright.sync_api import APIRequestContext, ConsoleMessage, Page, Playwright, Request, Response

from config.settings import AppSettings, get_settings
from core.api_clients.catalog_client import CatalogApiClient
from core.pages.home_page import HomePage

logger = logging.getLogger(__name__)


def _strip_query(url: str) -> str:
    return url.split("?", 1)[0]


def _origin(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}".lower()


@pytest.fixture(scope="session")
def settings() -> AppSettings:
    """Provide cached pydantic-settings configuration for the active environment."""
    cfg = get_settings()
    logger.info(
        "Loaded AppSettings | env=%s | ui=%s | api=%s",
        cfg.app_env,
        cfg.ui_base_url,
        cfg.api_base_url,
    )
    return cfg


@pytest.fixture(scope="session")
def update_snapshots(pytestconfig: pytest.Config) -> bool:
    """Return True when `--update-snapshots` is passed on the CLI."""
    return bool(pytestconfig.getoption("--update-snapshots"))


@pytest.fixture(scope="session")
def browser_context_args(
    browser_context_args: dict[str, Any],
    settings: AppSettings,
) -> dict[str, Any]:
    """Lock viewport dimensions across UI, E2E, and Visual layers for deterministic rendering."""
    return {
        **browser_context_args,
        "viewport": {
            "width": settings.viewport_width,
            "height": settings.viewport_height,
        },
    }


@pytest.fixture(scope="session")
def api_request_context(
    playwright: Playwright,
    settings: AppSettings,
) -> Generator[APIRequestContext, None, None]:
    """Provide a reusable headless APIRequestContext targeting the REST API."""
    context = playwright.request.new_context(
        base_url=settings.api_base_url,
        extra_http_headers={"Accept": "application/json"},
    )
    try:
        yield context
    finally:
        context.dispose()


@pytest.fixture(scope="session")
def catalog_client(api_request_context: APIRequestContext) -> CatalogApiClient:
    """Inject the headless CatalogApiClient for API and hybrid E2E tests."""
    return CatalogApiClient(api_request_context)


@pytest.fixture(autouse=True)
def monitor_browser_health(
    request: pytest.FixtureRequest,
    settings: AppSettings,
) -> Generator[None, None, None]:
    """Enforce browser health monitoring on UI/E2E/Visual tests using the `page` fixture.

    Tests marked `@pytest.mark.ui` intentionally inject mocked HTTP 500 errors, so they
    still fail strictly on uncaught JS `pageerror` while logging mocked 5xx as warnings.
    """
    if "page" not in request.fixturenames:
        yield
        return

    page: Page = request.getfixturevalue("page")
    page.set_default_timeout(settings.default_timeout_ms)
    page.set_default_navigation_timeout(settings.navigation_timeout_ms)

    is_mocked_ui_test = request.node.get_closest_marker("ui") is not None
    watched_origins = {_origin(settings.ui_base_url), _origin(settings.api_base_url)}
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
        if _origin(resp.url) in watched_origins and not is_mocked_ui_test:
            logger.error("Watched-origin server error: %s", entry)
            failures.append(entry)
        else:
            logger.warning("Server 5xx (ignored by mocked-ui or third-party rule): %s", entry)

    page.on("pageerror", on_page_error)
    page.on("console", on_console)
    page.on("requestfailed", on_request_failed)
    page.on("response", on_response)

    yield

    if failures:
        pytest.fail("Browser health check failed:\n- " + "\n- ".join(failures))


@pytest.fixture
def home_page(page: Page, settings: AppSettings) -> HomePage:
    """Inject the Toolshop HomePage bound to the active environment's UI base URL."""
    return HomePage(page, settings.ui_base_url)
