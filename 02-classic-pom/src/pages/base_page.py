"""Base Page Object providing shared navigation and assertion helpers."""

from __future__ import annotations

import re

from playwright.sync_api import Page, expect


class BasePage:
    """Foundation class inherited by all SauceDemo Page Objects."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def navigate(self, path: str = "", *, check_http_ok: bool = True) -> None:
        """Navigate relative to pytest-playwright's --base-url.

        Set `check_http_ok=False` for static-hosted SPA deep routes that serve an
        HTTP 404 fallback shell before client-side routing hydrates the view.
        """
        response = self.page.goto(path)
        if check_http_ok:
            assert response is not None and response.ok, (
                f"Expected successful HTTP response for {path!r}, got {response}"
            )

    def expect_url_contains(self, fragment: str) -> None:
        """Assert the active browser URL contains the expected path fragment."""
        expect(self.page).to_have_url(re.compile(re.escape(fragment)))

    def expect_document_title(self, title: str = "Swag Labs") -> None:
        """Assert the HTML document title matches the expected value."""
        expect(self.page).to_have_title(title)
