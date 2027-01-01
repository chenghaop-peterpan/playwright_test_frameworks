"""Vertical slice tests for the OrangeHRM Leave module (reusing shared auth fixtures)."""

from __future__ import annotations

import pytest
from playwright.sync_api import Page

from modules.leave.leave_page import LeavePage
from shared.components.sidebar import Sidebar


@pytest.mark.smoke
@pytest.mark.leave
@pytest.mark.p0
def test_leave_module_renders_filter_interface_smoke(
    authenticated_page: Page,
    sidebar: Sidebar,
) -> None:
    """Verify navigating to Leave via Sidebar renders Leave List filters and results table."""
    leave_page = LeavePage(authenticated_page, sidebar)
    leave_page.open_via_sidebar()


@pytest.mark.leave
@pytest.mark.p1
@pytest.mark.regression
def test_leave_filter_search_and_reset_controls(
    authenticated_page: Page,
    sidebar: Sidebar,
) -> None:
    """Verify toggling 'Include Past Employees', searching, and resetting restores default filters."""
    leave_page = LeavePage(authenticated_page, sidebar)
    leave_page.open_via_sidebar()

    leave_page.toggle_include_past_employees()
    leave_page.submit_search()
    leave_page.reset_filters()
