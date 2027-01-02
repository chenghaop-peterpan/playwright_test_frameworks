"""Lean end-to-end happy path tests combining API ground truth with real UI journeys."""

from __future__ import annotations

import pytest

from core.api_clients.catalog_client import CatalogApiClient
from core.pages.home_page import HomePage


@pytest.mark.smoke
@pytest.mark.e2e
@pytest.mark.p0
def test_search_and_open_product_detail_matches_api_ground_truth(
    catalog_client: CatalogApiClient,
    home_page: HomePage,
) -> None:
    """Fetch a live product from REST API, search for it in UI, and assert detail page consistency."""
    products = catalog_client.list_products(page=1).json()["data"]
    expected_product = products[0]
    expected_name: str = expected_product["name"]
    expected_price: float = float(expected_product["price"])

    home_page.open()
    home_page.expect_catalog_loaded()
    home_page.search_products(expected_name)
    home_page.open_product_by_name(expected_name)
    home_page.expect_product_detail_matches(expected_name, expected_price)
