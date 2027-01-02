"""Root pytest configuration for 05-enterprise-multilayer."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure `05-enterprise-multilayer/` is on sys.path even when invoked from the monorepo root.
_SUBPROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_SUBPROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_SUBPROJECT_ROOT))

import pytest
from playwright.sync_api import Playwright

pytest_plugins = [
    "core.fixtures.layer_fixtures",
]


def pytest_addoption(parser: pytest.Parser) -> None:
    """Register CLI flag to generate or refresh visual regression baselines."""
    parser.addoption(
        "--update-snapshots",
        action="store_true",
        default=False,
        help="Generate or overwrite visual regression PNG baselines under tests/visual/baselines/.",
    )


@pytest.fixture(scope="session", autouse=True)
def configure_test_id_attribute(playwright: Playwright) -> None:
    """Align Playwright's get_by_test_id() with Practice Software Testing's `data-test` attribute."""
    playwright.selectors.set_test_id_attribute("data-test")
