"""Page Object covering the SauceDemo shopping cart and 3-step checkout flow."""

from __future__ import annotations

import pytest
from playwright.sync_api import Locator, Page, expect

from src.components.navbar import Navbar
from src.pages.base_page import BasePage
from src.utils.helpers import parse_price


class CartPage(BasePage):
    """Encapsulates cart verification and checkout steps (Step 1, Overview, Complete)."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.navbar = Navbar(page)
        self.cart_items: Locator = page.get_by_test_id("inventory-item")
        self.item_names: Locator = page.get_by_test_id("inventory-item-name")
        self.checkout_button: Locator = page.get_by_role("button", name="Checkout")

        # Checkout Step 1: Customer information
        self.first_name_input: Locator = page.get_by_placeholder("First Name")
        self.last_name_input: Locator = page.get_by_placeholder("Last Name")
        self.postal_code_input: Locator = page.get_by_placeholder("Zip/Postal Code")
        self.continue_button: Locator = page.get_by_role("button", name="Continue")

        # Checkout Step 2: Overview
        self.subtotal_label: Locator = page.get_by_test_id("subtotal-label")
        self.tax_label: Locator = page.get_by_test_id("tax-label")
        self.total_label: Locator = page.get_by_test_id("total-label")
        self.finish_button: Locator = page.get_by_role("button", name="Finish")

        # Checkout Step 3: Confirmation
        self.complete_header: Locator = page.get_by_test_id("complete-header")
        self.back_home_button: Locator = page.get_by_role("button", name="Back Home")

    def expect_cart_loaded(self, expected_items: list[str]) -> None:
        """Assert the cart page is visible with the exact expected product names."""
        self.expect_url_contains("/cart.html")
        self.navbar.expect_section_title("Your Cart")
        expect(self.cart_items).to_have_count(len(expected_items))
        expect(self.item_names).to_have_text(expected_items)

    def proceed_to_checkout(self) -> None:
        """Click Checkout and verify Step 1 form is displayed."""
        self.checkout_button.click()
        self.expect_url_contains("/checkout-step-one.html")
        self.navbar.expect_section_title("Checkout: Your Information")
        expect(self.first_name_input).to_be_visible()

    def fill_customer_info_and_continue(
        self,
        first_name: str,
        last_name: str,
        postal_code: str,
    ) -> None:
        """Fill checkout customer information and advance to Checkout Overview."""
        self.first_name_input.fill(first_name)
        self.last_name_input.fill(last_name)
        self.postal_code_input.fill(postal_code)
        self.continue_button.click()
        self.expect_url_contains("/checkout-step-two.html")
        self.navbar.expect_section_title("Checkout: Overview")

    def expect_overview_totals(self, expected_subtotal: float) -> None:
        """Assert item subtotal matches expected sum and total equals subtotal + tax."""
        expect(self.subtotal_label).to_be_visible()
        expect(self.tax_label).to_be_visible()
        expect(self.total_label).to_be_visible()

        actual_subtotal = parse_price(self.subtotal_label.inner_text())
        actual_tax = parse_price(self.tax_label.inner_text())
        actual_total = parse_price(self.total_label.inner_text())

        assert actual_subtotal == pytest.approx(expected_subtotal, abs=0.01)
        assert actual_total == pytest.approx(actual_subtotal + actual_tax, abs=0.01)

    def finish_order(self) -> None:
        """Submit the order on Overview and assert the completion confirmation screen."""
        self.finish_button.click()
        self.expect_url_contains("/checkout-complete.html")
        self.navbar.expect_section_title("Checkout: Complete!")
        expect(self.complete_header).to_have_text("Thank you for your order!")
        expect(self.back_home_button).to_be_visible()
        self.navbar.expect_cart_count(0)
