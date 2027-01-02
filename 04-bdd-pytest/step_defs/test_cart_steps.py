"""Thin pytest-bdd step definitions for features/shopping_cart.feature delegating to CartPage."""

from __future__ import annotations

from pytest_bdd import given, parsers, scenarios, then, when

from pages.cart_page import CartPage

scenarios("shopping_cart.feature")


@given(parsers.parse('the user is signed in as "{username}"'))
def open_authenticated_catalog(cart_page: CartPage, username: str) -> None:
    assert username == "standard_user", f"Unsupported pre-authenticated user: {username}"
    cart_page.open_catalog()


@when(parsers.parse('the user adds "{product_name}" to the cart'))
def add_product(cart_page: CartPage, product_name: str) -> None:
    cart_page.add_product_to_cart(product_name)


@when("the user opens the shopping cart")
def open_shopping_cart(cart_page: CartPage) -> None:
    cart_page.open_cart()


@when(parsers.parse('the user removes "{product_name}" from the cart'))
def remove_product(cart_page: CartPage, product_name: str) -> None:
    cart_page.remove_product_from_cart(product_name)


@when(
    parsers.parse(
        'the user completes checkout for "{first_name}" "{last_name}" with postal code "{postal_code}"'
    )
)
def complete_checkout(
    cart_page: CartPage,
    first_name: str,
    last_name: str,
    postal_code: str,
) -> None:
    cart_page.complete_checkout(first_name, last_name, postal_code)


@then(parsers.parse('the cart badge should display "{count}"'))
def verify_cart_badge(cart_page: CartPage, count: str) -> None:
    cart_page.expect_badge_count(count)


@then("the cart badge should be hidden")
def verify_cart_badge_hidden(cart_page: CartPage) -> None:
    cart_page.expect_badge_hidden()


@then(parsers.parse('the cart should contain "{first_item}" and "{second_item}"'))
def verify_two_cart_items(cart_page: CartPage, first_item: str, second_item: str) -> None:
    cart_page.expect_cart_items([first_item, second_item])


@then(parsers.parse('the cart should contain only "{expected_item}"'))
def verify_single_cart_item(cart_page: CartPage, expected_item: str) -> None:
    cart_page.expect_cart_items([expected_item])


@then(parsers.parse('the order confirmation should display "{confirmation_heading}"'))
def verify_order_confirmation(cart_page: CartPage, confirmation_heading: str) -> None:
    cart_page.expect_order_confirmation(confirmation_heading)
