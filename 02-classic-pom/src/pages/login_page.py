"""Page Object for the SauceDemo authentication page."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from src.pages.base_page import BasePage


class LoginPage(BasePage):
    """Encapsulates SauceDemo login form interactions and error state assertions."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.username_input: Locator = page.get_by_placeholder("Username")
        self.password_input: Locator = page.get_by_placeholder("Password")
        self.login_button: Locator = page.get_by_role("button", name="Login")
        self.error_banner: Locator = page.get_by_test_id("error")

    def open(self) -> None:
        """Open the SauceDemo login page and confirm the login form is ready."""
        self.navigate("")
        expect(self.username_input).to_be_visible()
        expect(self.login_button).to_be_enabled()

    def login(self, username: str, password: str) -> None:
        """Submit credentials using the login form."""
        self.username_input.fill(username)
        self.password_input.fill(password)
        self.login_button.click()

    def expect_error_contains(self, expected_substring: str) -> None:
        """Assert the login error banner is visible and contains the expected message."""
        expect(self.error_banner).to_be_visible()
        expect(self.error_banner).to_contain_text(re.compile(re.escape(expected_substring)))
