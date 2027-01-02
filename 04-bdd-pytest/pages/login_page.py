"""Underlying Page Object for SauceDemo login used by pytest-bdd step definitions."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect


class LoginPage:
    """Encapsulates SauceDemo authentication form locators and assertions."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.username_input: Locator = page.get_by_placeholder("Username")
        self.password_input: Locator = page.get_by_placeholder("Password")
        self.login_button: Locator = page.get_by_role("button", name="Login")
        self.error_banner: Locator = page.get_by_test_id("error")
        self.section_title: Locator = page.get_by_test_id("title")

    def open(self) -> None:
        """Open the SauceDemo login page and verify form readiness."""
        response = self.page.goto("")
        assert response is not None and response.ok, (
            f"Expected HTTP < 400 on login page, got {response}"
        )
        expect(self.username_input).to_be_visible()
        expect(self.login_button).to_be_enabled()

    def login(self, username: str, password: str) -> None:
        """Submit username and password on the login form."""
        self.username_input.fill(username)
        self.password_input.fill(password)
        self.login_button.click()

    def expect_catalog_loaded(self) -> None:
        """Assert login succeeded and the Products catalog is displayed."""
        expect(self.page).to_have_url(re.compile(r"/inventory\.html"))
        expect(self.section_title).to_have_text("Products")

    def expect_error_contains(self, expected_message: str) -> None:
        """Assert the login error banner is visible and contains the expected text."""
        expect(self.error_banner).to_be_visible()
        expect(self.error_banner).to_contain_text(expected_message)
