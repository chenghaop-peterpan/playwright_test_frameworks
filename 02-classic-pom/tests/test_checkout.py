"""Inventory sorting and end-to-end checkout tests reusing authenticated storage_state."""

from __future__ import annotations

from typing import Any

import pytest

from src.pages.cart_page import CartPage
from src.pages.inventory_page import InventoryPage


@pytest.mark.smoke
@pytest.mark.checkout
@pytest.mark.p0
def test_authenticated_inventory_loads_via_storage_state(inventory_page: InventoryPage) -> None:
    """Verify storage_state bypasses the login form and opens Products directly."""
    inventory_page.open()
    inventory_page.navbar.expect_cart_count(0)
    assert len(inventory_page.get_all_item_names()) == 6


@pytest.mark.checkout
@pytest.mark.p1
@pytest.mark.regression
@pytest.mark.parametrize(
    ("sort_option", "mode"),
    [
        ("lohi", "price_asc"),
        ("hilo", "price_desc"),
        ("za", "name_desc"),
    ],
    ids=["price_low_to_high", "price_high_to_low", "name_z_to_a"],
)
def test_sort_products_updates_inventory_order(
    inventory_page: InventoryPage,
    sort_option: str,
    mode: str,
) -> None:
    """Verify inventory sorting orders products accurately by price or name."""
    inventory_page.open()
    inventory_page.sort_by(sort_option)

    if mode == "price_asc":
        prices = inventory_page.get_all_item_prices()
        assert prices == sorted(prices)
    elif mode == "price_desc":
        prices = inventory_page.get_all_item_prices()
        assert prices == sorted(prices, reverse=True)
    elif mode == "name_desc":
        names = inventory_page.get_all_item_names()
        assert names == sorted(names, reverse=True)


@pytest.mark.checkout
@pytest.mark.p0
def test_add_two_items_and_complete_checkout(
    inventory_page: InventoryPage,
    cart_page: CartPage,
    test_data: dict[str, Any],
) -> None:
    """Sort catalog, add 2 products, verify Navbar badge, and complete 3-step checkout."""
    items_to_buy: list[str] = test_data["checkout_items"]
    customer: dict[str, str] = test_data["checkout_customer"]

    inventory_page.open()
    inventory_page.sort_by("lohi")

    expected_subtotal = 0.0
    for idx, product_name in enumerate(items_to_buy, start=1):
        expected_subtotal += inventory_page.add_item_to_cart(product_name)
        inventory_page.navbar.expect_cart_count(idx)

    inventory_page.navbar.open_cart()
    cart_page.expect_cart_loaded(items_to_buy)

    cart_page.proceed_to_checkout()
    cart_page.fill_customer_info_and_continue(
        first_name=customer["first_name"],
        last_name=customer["last_name"],
        postal_code=customer["postal_code"],
    )
    cart_page.expect_overview_totals(expected_subtotal)
    cart_page.finish_order()
