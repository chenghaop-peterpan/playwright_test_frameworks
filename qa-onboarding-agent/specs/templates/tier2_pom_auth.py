"""Golden Template — Tier 2: Classic POM + storage_state (aligns with 02-classic-pom).

Use this template when `tools/router.py` selects `02-classic-pom`
(directly for `saas-core-e2e`, or as fallback for `03-vertical-slice` / `05-enterprise-multilayer`).

Rules enforced:
- Encapsulate locators and actions inside lightweight Page Objects.
- Reuse pre-authenticated `STORAGE_STATE_PATH` via `conftest.py` instead of re-logging in per test.
- Keep one dedicated test for authentication flows if unauthenticated testing is required.
- Resilient locators + Web-First Assertions only.
"""

from __future__ import annotations

import pytest
from playwright.sync_api import Locator, Page, expect


class PrimaryWorkspacePage:
    """Minimal Page Object encapsulating core locators from discovery_report.md."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading: Locator = page.get_by_role("heading").first
        self.primary_action: Locator = page.get_by_role("button").first

    def open(self, path: str = "", *, check_http_ok: bool = True) -> None:
        """Navigate to a workspace route.

        Calibrated from 02-classic-pom (SauceDemo): pass `check_http_ok=False` for
        static-hosted SPA deep routes that return an HTTP 404 shell before client-side
        routing hydrates, then assert loaded state with Web-First Assertions.
        """
        response = self.page.goto(path)
        if check_http_ok:
            assert response is not None and response.ok, f"Failed to open {path!r}: {response}"

    def assert_loaded(self) -> None:
        expect(self.heading).to_be_visible()


@pytest.mark.smoke
@pytest.mark.p0
def test_authenticated_workspace_smoke(page: Page) -> None:
    """Verify the authenticated primary route loads without same-origin health errors."""
    workspace = PrimaryWorkspacePage(page)
    workspace.open("")
    workspace.assert_loaded()


@pytest.mark.essential
@pytest.mark.p0
def test_core_business_workflow(page: Page) -> None:
    """Verify a critical authenticated E2E journey with observable state assertions."""
    workspace = PrimaryWorkspacePage(page)
    workspace.open("")
    workspace.assert_loaded()

    expect(workspace.primary_action).to_be_visible()
