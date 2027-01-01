"""Page Object for the SauceDemo product inventory page."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect

from src.components.navbar import Navbar
from src.pages.base_page import BasePage
from src.utils.helpers import parse_price


class InventoryPage(BasePage):
    """Encapsulates SauceDemo inventory listing, sorting, and add-to-cart actions."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.navbar = Navbar(page)
        self.sort_select: Locator = page.get_by_role("combobox", name="Sort products")
        self.inventory_items: Locator = page.get_by_test_id("inventory-item")
        self.item_names: Locator = page.get_by_test_id("inventory-item-name")
        self.item_prices: Locator = page.get_by_test_id("inventory-item-price")

    def open(self) -> None:
        """Open the inventory catalog directly (requires authenticated storage_state)."""
        # SauceDemo is a static-hosted SPA whose deep route returns HTTP 404 before React hydrates.
        self.navigate("/inventory.html", check_http_ok=False)
        self.expect_loaded()

    def expect_loaded(self) -> None:
        """Assert the inventory page and product catalog are visible."""
        self.expect_url_contains("/inventory.html")
        self.navbar.expect_section_title("Products")
        expect(self.inventory_items.first).to_be_visible()

    def sort_by(self, option_value: str) -> None:
        """Select a product sort order ('az', 'za', 'lohi', or 'hilo')."""
        self.sort_select.select_option(option_value)
        expect(self.sort_select).to_have_value(option_value)

    def get_all_item_names(self) -> list[str]:
        """Return visible product names in their current rendered order."""
        return self.item_names.all_inner_texts()

    def get_all_item_prices(self) -> list[float]:
        """Return visible product prices as floats in their current rendered order."""
        return [parse_price(text) for text in self.item_prices.all_inner_texts()]

    def _item_card(self, product_name: str) -> Locator:
        return self.inventory_items.filter(has_text=product_name)

    def add_item_to_cart(self, product_name: str) -> float:
        """Add a product to the cart by name and return its numeric unit price."""
        card = self._item_card(product_name)
        expect(card).to_have_count(1)
        price = parse_price(card.get_by_test_id("inventory-item-price").inner_text())
        card.get_by_role("button", name="Add to cart").click()
        expect(card.get_by_role("button", name="Remove")).to_be_visible()
        return price

    def remove_item_from_cart(self, product_name: str) -> None:
        """Remove a product from the cart directly on the inventory page."""
        card = self._item_card(product_name)
        card.get_by_role("button", name="Remove").click()
        expect(card.get_by_role("button", name="Add to cart")).to_be_visible()
