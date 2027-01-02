"""Headless REST API client backed by Playwright's APIRequestContext."""

from __future__ import annotations

import logging
import time
from typing import Any

from playwright.sync_api import APIRequestContext, APIResponse

logger = logging.getLogger(__name__)


class CatalogApiClient:
    """Typed client for Practice Software Testing's public catalog REST API."""

    def __init__(self, request_context: APIRequestContext) -> None:
        self.request = request_context

    def _get(self, path: str, params: dict[str, Any] | None = None) -> APIResponse:
        start = time.perf_counter()
        response = self.request.get(path, params=params)
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("API GET %s -> HTTP %d (%.1f ms)", path, response.status, elapsed_ms)
        return response

    def list_products(self, *, page: int = 1) -> APIResponse:
        """Fetch paginated products from GET /products."""
        return self._get("/products", params={"page": page})

    def get_product(self, product_id: str) -> APIResponse:
        """Fetch a single product detail from GET /products/{id}."""
        return self._get(f"/products/{product_id}")

    def list_categories(self) -> APIResponse:
        """Fetch all product categories from GET /categories."""
        return self._get("/categories")

    def list_brands(self) -> APIResponse:
        """Fetch all product brands from GET /brands."""
        return self._get("/brands")
