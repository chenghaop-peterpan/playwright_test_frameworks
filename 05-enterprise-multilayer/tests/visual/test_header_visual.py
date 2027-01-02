"""Visual regression test verifying critical UI components against PNG baselines."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from playwright.sync_api import Page, Request, Route

from config.settings import AppSettings
from core.pages.home_page import HomePage
from core.utils.visual_diff import assert_visual_snapshot
from test_data.user_factory import build_mock_product

BASELINE_DIR = Path(__file__).resolve().parent / "baselines"
HEADER_BASELINE = BASELINE_DIR / "storefront_header.png"


@pytest.mark.visual
@pytest.mark.p2
@pytest.mark.regression
def test_storefront_header_matches_visual_baseline(
    page: Page,
    home_page: HomePage,
    settings: AppSettings,
    update_snapshots: bool,
) -> None:
    """Capture the Toolshop top navigation bar and verify zero visual drift against baseline."""
    # Stabilize background catalog fetch so page layout and height never shift between runs.
    fixed_product = build_mock_product(name="Visual Baseline Pliers", price=14.15)
    page.route(
        "**/api.practicesoftwaretesting.com/products**",
        lambda route, _req: route.fulfill(
            status=200,
            content_type="application/json",
            headers={"access-control-allow-origin": "*"},
            body=json.dumps(
                {
                    "current_page": 1,
                    "data": [fixed_product],
                    "from": 1,
                    "last_page": 1,
                    "per_page": 9,
                    "to": 1,
                    "total": 1,
                }
            ),
        ),
    )

    home_page.open()
    assert_visual_snapshot(
        home_page.header.nav_bar,
        HEADER_BASELINE,
        update_snapshots=update_snapshots,
        max_diff_ratio=settings.visual_diff_threshold,
    )
