"""Underlying Page Object for SauceDemo catalog, cart, and checkout BDD steps."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect


class CartPage:
    """Encapsulates catalog item selection, cart badge/contents, and checkout steps."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.section_title: Locator = page.get_by_test_id("title")
        self.inventory_items: Locator = page.get_by_test_id("inventory-item")
        self.item_names: Locator = page.get_by_test_id("inventory-item-name")
        self.cart_link: Locator = page.get_by_test_id("shopping-cart-link")
        self.cart_badge: Locator = page.get_by_test_id("shopping-cart-badge")

        # Cart & Checkout controls
        self.checkout_button: Locator = page.get_by_role("button", name="Checkout")
        self.first_name_input: Locator = page.get_by_placeholder("First Name")
        self.last_name_input: Locator = page.get_by_placeholder("Last Name")
        self.postal_code_input: Locator = page.get_by_placeholder("Zip/Postal Code")
        self.continue_button: Locator = page.get_by_role("button", name="Continue")
        self.finish_button: Locator = page.get_by_role("button", name="Finish")
        self.complete_header: Locator = page.get_by_test_id("complete-header")

    def open_catalog(self) -> None:
        """Open /inventory.html directly using pre-authenticated storage_state."""
        # SauceDemo static host returns HTTP 404 shell on deep SPA route before React hydrates.
        self.page.goto("/inventory.html")
        expect(self.page).to_have_url(re.compile(r"/inventory\.html"))
        expect(self.section_title).to_have_text("Products")
        expect(self.inventory_items.first).to_be_visible()

    def _item_card(self, product_name: str) -> Locator:
        return self.inventory_items.filter(has_text=product_name)

    def add_product_to_cart(self, product_name: str) -> None:
        """Add a named product to the cart from the catalog."""
        card = self._item_card(product_name)
        expect(card).to_have_count(1)
        card.get_by_role("button", name="Add to cart").click()
        expect(card.get_by_role("button", name="Remove")).to_be_visible()

    def open_cart(self) -> None:
        """Open the shopping cart view via the header cart icon."""
        self.cart_link.click()
        expect(self.page).to_have_url(re.compile(r"/cart\.html"))
        expect(self.section_title).to_have_text("Your Cart")

    def remove_product_from_cart(self, product_name: str) -> None:
        """Remove a named product from the active cart view."""
        card = self._item_card(product_name)
        expect(card).to_have_count(1)
        card.get_by_role("button", name="Remove").click()
        expect(card).to_have_count(0)

    def expect_badge_count(self, expected_count: str) -> None:
        """Assert the cart badge displays the expected count."""
        expect(self.cart_badge).to_be_visible()
        expect(self.cart_badge).to_have_text(expected_count)

    def expect_badge_hidden(self) -> None:
        """Assert the cart badge is hidden when the cart is empty."""
        expect(self.cart_badge).to_be_hidden()

    def expect_cart_items(self, expected_names: list[str]) -> None:
        """Assert the cart contains the exact expected product names."""
        expect(self.inventory_items).to_have_count(len(expected_names))
        expect(self.item_names).to_have_text(expected_names)

    def complete_checkout(
        self,
        first_name: str,
        last_name: str,
        postal_code: str,
    ) -> None:
        """Execute SauceDemo's 3-step checkout flow from cart to order completion."""
        self.checkout_button.click()
        expect(self.section_title).to_have_text("Checkout: Your Information")

        self.first_name_input.fill(first_name)
        self.last_name_input.fill(last_name)
        self.postal_code_input.fill(postal_code)
        self.continue_button.click()

        expect(self.section_title).to_have_text("Checkout: Overview")
        self.finish_button.click()
        expect(self.page).to_have_url(re.compile(r"/checkout-complete\.html"))
        expect(self.section_title).to_have_text("Checkout: Complete!")

    def expect_order_confirmation(self, expected_heading: str) -> None:
        """Assert the checkout completion confirmation heading matches the expected text."""
        expect(self.complete_header).to_have_text(expected_heading)
