"""Page Object encapsulated within the Auth vertical slice."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from modules.auth.auth_data import LOGIN_PATH
from shared.components.sidebar import Sidebar
from shared.utils.helpers import navigate_to


class AuthPage:
    """Encapsulates OrangeHRM login page interactions and assertions."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.heading: Locator = page.get_by_role("heading", name="Login", exact=True)
        self.username_input: Locator = page.get_by_placeholder("Username")
        self.password_input: Locator = page.get_by_placeholder("Password")
        self.login_button: Locator = page.get_by_role("button", name="Login")
        self.alert_banner: Locator = page.get_by_role("alert")

    def open(self) -> None:
        """Open the OrangeHRM login page and verify form readiness."""
        navigate_to(self.page, LOGIN_PATH)
        expect(self.heading).to_be_visible()
        expect(self.username_input).to_be_visible()
        expect(self.login_button).to_be_enabled()

    def login(self, username: str, password: str) -> None:
        """Fill credentials and submit the login form."""
        self.username_input.fill(username)
        self.password_input.fill(password)
        self.login_button.click()

    def expect_dashboard_loaded(self) -> None:
        """Assert login succeeded and landed on the authenticated Dashboard."""
        expect(self.page).to_have_url(re.compile(r"/dashboard/index"))
        sidebar = Sidebar(self.page)
        sidebar.expect_visible()
        sidebar.expect_module_heading("Dashboard")

    def expect_invalid_credentials_alert(self, expected_message: str) -> None:
        """Assert the authentication error alert displays the expected message."""
        expect(self.alert_banner).to_be_visible()
        expect(self.alert_banner).to_contain_text(expected_message)
