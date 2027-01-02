"""Page Object for Toolshop Home catalog, search/filters, and Product Detail view."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from core.components.header import HeaderComponent


class HomePage:
    """Encapsulates Practice Software Testing storefront catalog and product detail interactions."""

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url.rstrip("/")
        self.header = HeaderComponent(page)

        # Catalog & search controls (scope filters to desktop <div>; mobile <button> shares data-test="filters")
        self.filters_panel: Locator = page.locator("div[data-test='filters']")
        self.sort_select: Locator = page.get_by_test_id("sort")
        self.search_input: Locator = page.get_by_test_id("search-query")
        self.search_submit: Locator = page.get_by_test_id("search-submit")
        self.search_reset: Locator = page.get_by_test_id("search-reset")
        self.product_names: Locator = page.get_by_test_id("product-name")
        self.no_results_banner: Locator = page.get_by_test_id("no-results")

        # Product detail controls
        self.detail_name: Locator = page.get_by_test_id("product-name")
        self.detail_unit_price: Locator = page.get_by_test_id("unit-price")
        self.detail_description: Locator = page.get_by_test_id("product-description")
        self.add_to_cart_button: Locator = page.get_by_test_id("add-to-cart")

    def open(self) -> None:
        """Open the storefront home page and verify header and filter shell load."""
        response = self.page.goto(self.base_url, wait_until="domcontentloaded")
        status = response.status if response is not None else None
        assert response is not None and response.ok, (
            f"Expected HTTP < 400 on storefront home ({self.base_url}), got HTTP {status}. "
            "If running from a cloud CI runner and receiving HTTP 403, Cloudflare WAF may be "
            "blocking datacenter IPs; run `-m api` in CI or execute full UI/E2E/Visual locally."
        )
        self.header.expect_visible()
        expect(self.filters_panel).to_be_visible()

    def expect_catalog_loaded(self) -> None:
        """Assert at least one product card is rendered in the catalog."""
        expect(self.product_names.first).to_be_visible()

    def search_products(self, query: str) -> None:
        """Enter a search term and submit the catalog search form."""
        self.search_input.fill(query)
        self.search_submit.click()

    def open_product_by_name(self, product_name: str) -> None:
        """Click a product card by its displayed name and verify navigation to detail page."""
        target = self.product_names.filter(has_text=product_name).first
        expect(target).to_be_visible()
        target.click()
        expect(self.page).to_have_url(re.compile(r"/product/"))
        expect(self.detail_name).to_have_text(product_name)

    def expect_product_detail_matches(self, expected_name: str, expected_price: float) -> None:
        """Assert product detail heading, unit price, description, and Add to Cart action."""
        expect(self.detail_name).to_have_text(expected_name)
        expect(self.detail_unit_price).to_have_text(f"{expected_price:.2f}")
        expect(self.detail_description).to_be_visible()
        expect(self.add_to_cart_button).to_be_visible()

    def expect_empty_catalog_state(self) -> None:
        """Assert empty-state feedback renders with zero product cards."""
        expect(self.no_results_banner).to_be_visible()
        expect(self.no_results_banner).to_contain_text("There are no products found.")
        expect(self.product_names).to_have_count(0)
