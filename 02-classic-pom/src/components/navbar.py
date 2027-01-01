"""Reusable Navbar UI component shared across all authenticated SauceDemo pages."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect


class Navbar:
    """Encapsulates the Swag Labs top navigation bar, cart badge, and sidebar menu."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.section_title: Locator = page.get_by_test_id("title")
        self.cart_link: Locator = page.get_by_test_id("shopping-cart-link")
        self.cart_badge: Locator = page.get_by_test_id("shopping-cart-badge")
        self.open_menu_button: Locator = page.get_by_role("button", name="Open Menu")
        self.logout_link: Locator = page.get_by_test_id("logout-sidebar-link")

    def expect_section_title(self, expected_title: str) -> None:
        """Assert the secondary header title matches the active page."""
        expect(self.section_title).to_have_text(expected_title)

    def expect_cart_count(self, expected_count: int) -> None:
        """Assert the shopping cart badge displays the expected count (or is hidden when 0)."""
        if expected_count == 0:
            expect(self.cart_badge).to_be_hidden()
        else:
            expect(self.cart_badge).to_be_visible()
            expect(self.cart_badge).to_have_text(str(expected_count))

    def open_cart(self) -> None:
        """Click the shopping cart icon to navigate to the cart page."""
        self.cart_link.click()

    def logout(self) -> None:
        """Open the sidebar menu and log out of the active session."""
        self.open_menu_button.click()
        expect(self.logout_link).to_be_visible()
        self.logout_link.click()
