"""Route-mocked UI tests validating empty states, 500 resilience, and synthetic data rendering."""

from __future__ import annotations

import json

import pytest
from playwright.sync_api import Page, Request, Route, expect

from core.pages.home_page import HomePage
from test_data.user_factory import build_mock_product

PRODUCTS_ROUTE_GLOB = "**/api.practicesoftwaretesting.com/products**"
CORS_HEADERS = {"access-control-allow-origin": "*"}


def _fulfill_products(page: Page, *, status: int, payload: dict) -> None:
    def handler(route: Route, _request: Request) -> None:
        route.fulfill(
            status=status,
            content_type="application/json",
            headers=CORS_HEADERS,
            body=json.dumps(payload),
        )

    page.route(PRODUCTS_ROUTE_GLOB, handler)


@pytest.mark.ui
@pytest.mark.p0
def test_mocked_faker_product_renders_decoupled_from_backend(
    page: Page,
    home_page: HomePage,
) -> None:
    """Inject a synthetic product via page.route() and assert UI renders it without real backend data."""
    synthetic = build_mock_product(name="Quantum Mock Wrench", price=99.95)
    _fulfill_products(
        page,
        status=200,
        payload={
            "current_page": 1,
            "data": [synthetic],
            "from": 1,
            "last_page": 1,
            "per_page": 9,
            "to": 1,
            "total": 1,
        },
    )

    home_page.open()
    expect(home_page.product_names).to_have_count(1)
    expect(home_page.product_names.first).to_have_text("Quantum Mock Wrench")


@pytest.mark.ui
@pytest.mark.p1
@pytest.mark.regression
def test_empty_products_response_renders_no_results_banner(
    page: Page,
    home_page: HomePage,
) -> None:
    """Mock an empty product payload and assert the 'There are no products found.' empty state."""
    _fulfill_products(
        page,
        status=200,
        payload={
            "current_page": 1,
            "data": [],
            "from": None,
            "last_page": 1,
            "per_page": 9,
            "to": None,
            "total": 0,
        },
    )

    home_page.open()
    home_page.expect_empty_catalog_state()


@pytest.mark.ui
@pytest.mark.p1
@pytest.mark.regression
def test_server_500_error_keeps_storefront_shell_resilient(
    page: Page,
    home_page: HomePage,
) -> None:
    """Mock HTTP 500 on /products and verify the UI shell remains crash-free and interactive."""
    _fulfill_products(
        page,
        status=500,
        payload={"message": "Internal Server Error"},
    )

    home_page.open()
    expect(home_page.search_input).to_be_visible()
    expect(home_page.search_input).to_be_enabled()
    expect(home_page.product_names).to_have_count(0)
