"""Golden Template — Tier 1: Feature-Based (aligns with 01-feature-based).

Use this template when `tools/router.py` selects `01-feature-based`
(e.g., `poc-light` or `public-smoke-only`).

Rules enforced:
- Resilient locators only: get_by_role > get_by_label / get_by_placeholder > get_by_test_id.
- Web-First Assertions (`expect(...)`) only; never use `time.sleep()` or `if expect(...):`.
- Explicit priority (`p0`/`p1`/`p2`) and category (`smoke`/`essential`) markers.
"""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, expect


@pytest.mark.smoke
@pytest.mark.p0
def test_homepage_smoke_loads_core_ui(page: Page) -> None:
    """Verify the primary entry route responds cleanly and renders core interactive controls."""
    response = page.goto("")
    assert response is not None and response.ok, f"Expected HTTP < 400, got {response}"

    expect(page).to_have_title(re.compile(r".+"))
    expect(page.get_by_role("heading").first).to_be_visible()


@pytest.mark.essential
@pytest.mark.p0
def test_primary_user_journey(page: Page) -> None:
    """Verify the primary end-to-end user flow produces an observable state change."""
    page.goto("")

    # Replace placeholders with verified locators from workspace/<slug>/discovery_report.md
    primary_input = page.get_by_placeholder("Enter item...")
    primary_input.fill("Sample item")
    primary_input.press("Enter")

    expect(page.get_by_text("Sample item")).to_be_visible()
