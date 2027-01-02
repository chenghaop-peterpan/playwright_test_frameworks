"""Reusable top navigation Header component for Practice Software Testing."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect


class HeaderComponent:
    """Encapsulates the Toolshop top navigation bar and primary links."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.nav_bar: Locator = page.get_by_role("navigation").first
        self.home_link: Locator = page.get_by_test_id("nav-home")
        self.categories_button: Locator = page.get_by_test_id("nav-categories")
        self.contact_link: Locator = page.get_by_test_id("nav-contact")
        self.sign_in_link: Locator = page.get_by_test_id("nav-sign-in")
        self.language_select: Locator = page.get_by_test_id("language-select")

    def expect_visible(self) -> None:
        """Assert the main navigation header and primary menu entries are rendered."""
        expect(self.nav_bar).to_be_visible()
        expect(self.home_link).to_be_visible()
        expect(self.contact_link).to_be_visible()
        expect(self.sign_in_link).to_be_visible()
