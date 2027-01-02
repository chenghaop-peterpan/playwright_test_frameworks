"""Offline unit tests for Stage 0-1 explorer guardrails, URL normalization, and reporting."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.explorer import (
    DiscoveryResult,
    PageFinding,
    detect_auth_wall,
    detect_captcha_signals,
    is_destructive_link,
    normalize_route_pattern,
    select_discovery_profile,
    strip_query_string,
    write_outputs,
)


@pytest.mark.unit
@pytest.mark.p0
@pytest.mark.parametrize(
    ("raw_url", "expected_pattern"),
    [
        ("https://shop.example.com/products/12345?page=2&token=secret", "/products/{id}"),
        ("https://shop.example.com/orders/550e8400-e29b-41d4-a716-446655440000", "/orders/{id}"),
        ("https://shop.example.com/product/01MBAPKVZTXMY2GVQZRBSNH7G9", "/product/{id}"),
        ("https://demo.playwright.dev/todomvc/#/active", "/todomvc"),
    ],
)
def test_normalize_route_pattern_collapses_dynamic_ids_and_queries(
    raw_url: str,
    expected_pattern: str,
) -> None:
    """Verify dynamic numeric/UUID/ULID paths and query params collapse to prevent loops."""
    assert normalize_route_pattern(raw_url) == expected_pattern
    assert "?" not in strip_query_string(raw_url)


@pytest.mark.unit
@pytest.mark.p0
def test_destructive_link_filter_blocks_unsafe_actions() -> None:
    """Verify read-only explorer filters destructive or session-ending links."""
    assert is_destructive_link("/account/logout", "Logout") is True
    assert is_destructive_link("/orders/delete", "Delete Order") is True
    assert is_destructive_link("/checkout/pay", "Pay Now") is True
    assert is_destructive_link("/products", "Browse Products") is False


@pytest.mark.unit
@pytest.mark.p0
def test_captcha_and_auth_wall_detection_guardrails() -> None:
    """Verify 80/20 CAPTCHA and unauthenticated login wall detectors fire accurately."""
    assert detect_captcha_signals("Just a moment...", "Verify you are human via Cloudflare Turnstile") is True
    assert detect_captcha_signals("Swag Labs", "Products catalog") is False

    login_aria = '- form "Login":\n  - textbox "Username"\n  - textbox "Password"\n  - button "Login"'
    assert detect_auth_wall("https://www.saucedemo.com/", login_aria, has_storage_state=False) is True
    assert detect_auth_wall("https://www.saucedemo.com/", login_aria, has_storage_state=True) is False
    assert detect_auth_wall("https://demo.playwright.dev/todomvc", '- heading "todos"', has_storage_state=False) is False


@pytest.mark.unit
@pytest.mark.p1
def test_profile_selection_and_report_output(tmp_path: Path) -> None:
    """Verify auto profile resolution and dual output (Markdown report + JSON signals)."""
    assert select_discovery_profile("auto", has_storage_state=True, api_endpoints_count=0) == "auth-gated"
    assert select_discovery_profile("auto", has_storage_state=False, api_endpoints_count=4) == "ui-api-dual"
    assert select_discovery_profile("auto", has_storage_state=False, api_endpoints_count=0) == "public-spa"

    result = DiscoveryResult(
        target_url="https://demo.playwright.dev/todomvc",
        profile_requested="auto",
        profile_resolved="public-spa",
        has_storage_state=False,
        captcha_detected=False,
        auth_wall_detected=False,
        unauthenticated_auth_wall=False,
        pages_discovered=1,
        nav_modules_count=0,
        api_endpoints=[],
        api_endpoints_count=0,
        same_origin_errors_count=0,
        third_party_warnings_count=0,
        pages=[
            PageFinding(
                url="https://demo.playwright.dev/todomvc",
                route_pattern="/todomvc",
                depth=0,
                status=200,
                title="React • TodoMVC",
                aria_snapshot='- heading "todos"',
                captcha_detected=False,
                auth_wall_detected=False,
            )
        ],
    )

    report_path, signals_path = write_outputs(result, tmp_path)
    assert report_path.is_file()
    assert signals_path.is_file()
    assert '- heading "todos"' in report_path.read_text(encoding="utf-8")
    signals = json.loads(signals_path.read_text(encoding="utf-8"))
    assert signals["profile_resolved"] == "public-spa"
    assert signals["pages_discovered"] == 1
