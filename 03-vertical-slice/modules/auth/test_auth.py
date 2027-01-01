"""Vertical slice tests for OrangeHRM authentication (unauthenticated context)."""

from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

from modules.auth.auth_data import ADMIN_ACCOUNT, INVALID_CREDENTIAL_CASES, CredentialCase
from modules.auth.auth_page import AuthPage


@pytest.mark.smoke
@pytest.mark.auth
@pytest.mark.p0
def test_login_page_renders_form_smoke(page: Page) -> None:
    """Verify the OrangeHRM login screen loads cleanly with OrangeHRM title and inputs."""
    auth_page = AuthPage(page)
    auth_page.open()
    expect(page).to_have_title("OrangeHRM")


@pytest.mark.auth
@pytest.mark.p0
def test_admin_login_succeeds_and_displays_dashboard(page: Page) -> None:
    """Verify Admin logs in with valid credentials and lands on the Dashboard."""
    auth_page = AuthPage(page)
    auth_page.open()
    auth_page.login(ADMIN_ACCOUNT.username, ADMIN_ACCOUNT.password)
    auth_page.expect_dashboard_loaded()


@pytest.mark.auth
@pytest.mark.p1
@pytest.mark.regression
@pytest.mark.parametrize(
    "case",
    INVALID_CREDENTIAL_CASES,
    ids=[case.case_id for case in INVALID_CREDENTIAL_CASES],
)
def test_invalid_credentials_display_alert(page: Page, case: CredentialCase) -> None:
    """Verify invalid username or password triggers the 'Invalid credentials' alert."""
    auth_page = AuthPage(page)
    auth_page.open()
    auth_page.login(case.username, case.password)
    auth_page.expect_invalid_credentials_alert(case.expected_error)
