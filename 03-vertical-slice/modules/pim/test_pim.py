"""Vertical slice tests for the OrangeHRM PIM module (reusing shared auth fixtures)."""

from __future__ import annotations

import pytest
from playwright.sync_api import Page

from modules.pim.pim_data import NON_EXISTENT_EMPLOYEE_ID
from modules.pim.pim_page import PimPage
from shared.components.sidebar import Sidebar


@pytest.mark.smoke
@pytest.mark.pim
@pytest.mark.p0
def test_pim_module_loads_employee_table_smoke(
    authenticated_page: Page,
    sidebar: Sidebar,
) -> None:
    """Verify navigating to PIM via Sidebar renders the Employee Information table."""
    pim_page = PimPage(authenticated_page, sidebar)
    pim_page.open_via_sidebar()
    assert pim_page.get_first_employee_id() != ""


@pytest.mark.pim
@pytest.mark.p0
def test_search_existing_employee_by_id_renders_matching_row(
    authenticated_page: Page,
    sidebar: Sidebar,
) -> None:
    """Dynamically pick an active Employee Id from row 1, search by it, and verify table rendering."""
    pim_page = PimPage(authenticated_page, sidebar)
    pim_page.open_via_sidebar()

    target_employee_id = pim_page.get_first_employee_id()
    pim_page.search_by_employee_id(target_employee_id)
    pim_page.expect_matching_employee_row(target_employee_id)

    pim_page.reset_filters()


@pytest.mark.pim
@pytest.mark.p1
@pytest.mark.regression
def test_search_nonexistent_employee_shows_no_records_found(
    authenticated_page: Page,
    sidebar: Sidebar,
) -> None:
    """Verify searching a non-existent Employee Id displays 'No Records Found' and zero rows."""
    pim_page = PimPage(authenticated_page, sidebar)
    pim_page.open_via_sidebar()

    pim_page.search_by_employee_id(NON_EXISTENT_EMPLOYEE_ID)
    pim_page.expect_no_records_found()
