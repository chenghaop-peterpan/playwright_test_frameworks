"""Headless REST API contract tests powered by Playwright's APIRequestContext."""

from __future__ import annotations

import pytest

from core.api_clients.catalog_client import CatalogApiClient
from test_data.user_factory import build_dynamic_user


@pytest.mark.smoke
@pytest.mark.api
@pytest.mark.p0
def test_products_endpoint_returns_valid_paginated_schema(
    catalog_client: CatalogApiClient,
) -> None:
    """Verify GET /products responds with HTTP 200 and a valid paginated product list."""
    response = catalog_client.list_products(page=1)
    assert response.status == 200

    body = response.json()
    for required_key in ("current_page", "data", "per_page", "total"):
        assert required_key in body, f"Missing pagination key {required_key!r}"

    products = body["data"]
    assert isinstance(products, list) and len(products) > 0

    first = products[0]
    for field in ("id", "name", "price", "in_stock"):
        assert field in first, f"Missing product field {field!r}"
    assert isinstance(first["name"], str) and first["name"].strip() != ""
    assert isinstance(first["price"], (int, float)) and first["price"] > 0


@pytest.mark.api
@pytest.mark.p0
def test_categories_and_brands_endpoints_are_non_empty(
    catalog_client: CatalogApiClient,
) -> None:
    """Verify GET /categories and GET /brands return HTTP 200 with non-empty catalogs."""
    categories_resp = catalog_client.list_categories()
    assert categories_resp.status == 200
    categories = categories_resp.json()
    assert isinstance(categories, list) and len(categories) > 0
    assert {"id", "name", "slug"}.issubset(categories[0].keys())

    brands_resp = catalog_client.list_brands()
    assert brands_resp.status == 200
    brands = brands_resp.json()
    assert isinstance(brands, list) and len(brands) > 0
    assert {"id", "name", "slug"}.issubset(brands[0].keys())


@pytest.mark.api
@pytest.mark.p1
@pytest.mark.regression
def test_product_detail_endpoint_matches_catalog_summary(
    catalog_client: CatalogApiClient,
) -> None:
    """Verify GET /products/{id} returns consistent metadata for an active product."""
    catalog = catalog_client.list_products(page=1).json()["data"]
    sample = catalog[0]

    detail_resp = catalog_client.get_product(sample["id"])
    assert detail_resp.status == 200
    detail = detail_resp.json()

    assert detail["id"] == sample["id"]
    assert detail["name"] == sample["name"]
    assert detail["price"] == sample["price"]


@pytest.mark.api
@pytest.mark.p1
@pytest.mark.regression
def test_dynamic_user_factory_generates_collision_free_profiles() -> None:
    """Verify Faker user factory produces distinct, schema-valid registration payloads."""
    user_a = build_dynamic_user()
    user_b = build_dynamic_user()

    assert user_a.email != user_b.email
    assert user_a.password != user_b.password

    payload = user_a.to_register_payload()
    assert {"first_name", "last_name", "email", "password", "address", "dob"}.issubset(
        payload.keys()
    )
    assert {"street", "city", "state", "country", "postal_code"}.issubset(
        payload["address"].keys()
    )
