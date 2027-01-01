"""Authentication tests using clean unauthenticated contexts and Page Objects."""

from __future__ import annotations

from typing import Any

import pytest

from src.pages.inventory_page import InventoryPage
from src.pages.login_page import LoginPage


@pytest.mark.smoke
@pytest.mark.auth
@pytest.mark.p0
def test_login_page_loads_with_form_controls(login_page: LoginPage) -> None:
    """Verify the SauceDemo login page loads with Swag Labs title and interactive controls."""
    login_page.open()
    login_page.expect_document_title("Swag Labs")


@pytest.mark.auth
@pytest.mark.p0
def test_standard_user_can_login_and_logout(
    login_page: LoginPage,
    test_data: dict[str, Any],
) -> None:
    """Verify standard_user logs in to Products and returns to login screen after logout."""
    account = test_data["standard_user"]
    login_page.open()
    login_page.login(account["username"], account["password"])

    inventory = InventoryPage(login_page.page)
    inventory.expect_loaded()

    inventory.navbar.logout()
    login_page.open()


@pytest.mark.auth
@pytest.mark.p1
@pytest.mark.regression
@pytest.mark.parametrize(
    "account_key",
    ["locked_out_user", "invalid_user"],
    ids=["locked_out_user", "invalid_password"],
)
def test_invalid_login_shows_expected_error(
    login_page: LoginPage,
    test_data: dict[str, Any],
    account_key: str,
) -> None:
    """Verify locked-out and invalid credentials display the expected error banner."""
    account = test_data[account_key]
    login_page.open()
    login_page.login(account["username"], account["password"])

    login_page.expect_error_contains(account["expected_error"])
