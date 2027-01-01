"""Page Object encapsulated within the PIM vertical slice."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from modules.pim.pim_data import NO_RECORDS_TEXT, PIM_MODULE_NAME, PIM_SECTION_HEADING
from shared.components.sidebar import Sidebar


class PimPage:
    """Encapsulates OrangeHRM PIM Employee List filtering and table assertions."""

    def __init__(self, page: Page, sidebar: Sidebar) -> None:
        self.page = page
        self.sidebar = sidebar
        self.section_heading: Locator = page.get_by_role(
            "heading",
            name=PIM_SECTION_HEADING,
            exact=True,
        )
        self.employee_id_input: Locator = (
            page.locator(".oxd-input-group")
            .filter(has_text="Employee Id")
            .get_by_role("textbox")
        )
        self.search_button: Locator = page.get_by_role("button", name="Search")
        self.reset_button: Locator = page.get_by_role("button", name="Reset")
        self.results_table: Locator = page.get_by_role("table")
        self.table_rows: Locator = page.locator(".oxd-table-body .oxd-table-card")
        self.records_summary: Locator = page.locator(".orangehrm-horizontal-padding").first

    def open_via_sidebar(self) -> None:
        """Navigate to PIM through the shared Sidepanel and verify the module renders."""
        self.sidebar.navigate_to_module(PIM_MODULE_NAME)
        self.expect_loaded()

    def expect_loaded(self) -> None:
        """Assert the PIM Employee List view and data table are loaded."""
        expect(self.page).to_have_url(re.compile(r"/pim/viewEmployeeList"))
        self.sidebar.expect_module_heading(PIM_MODULE_NAME)
        expect(self.section_heading).to_be_visible()
        expect(self.results_table).to_be_visible()
        expect(self.table_rows.first).to_be_visible()

    def get_first_employee_id(self) -> str:
        """Read the Employee Id dynamically from the first visible row to avoid hardcoded demo data."""
        expect(self.table_rows.first).to_be_visible()
        # OrangeHRM table cells: [0]=checkbox, [1]=Id, [2]=First (& Middle) Name, [3]=Last Name
        id_cell = self.table_rows.first.get_by_role("cell").nth(1)
        employee_id = id_cell.inner_text().strip()
        assert employee_id, "Expected a non-empty Employee Id in the first PIM table row"
        return employee_id

    def search_by_employee_id(self, employee_id: str) -> None:
        """Filter the employee directory by exact Employee Id."""
        self.employee_id_input.fill(employee_id)
        self.search_button.click()

    def reset_filters(self) -> None:
        """Reset PIM search filters and verify the input clears."""
        self.reset_button.click()
        expect(self.employee_id_input).to_have_value("")

    def expect_matching_employee_row(self, employee_id: str) -> None:
        """Assert search returns at least one matching row displaying the exact Employee Id."""
        expect(self.records_summary).to_contain_text(
            re.compile(r"Record(s)? Found"),
            timeout=15_000,
        )
        matching_row = self.table_rows.filter(has_text=employee_id)
        expect(matching_row.first).to_be_visible(timeout=15_000)

    def expect_no_records_found(self) -> None:
        """Assert search yields an empty result set with 'No Records Found'."""
        expect(self.records_summary).to_contain_text(NO_RECORDS_TEXT, timeout=15_000)
        expect(self.table_rows).to_have_count(0, timeout=15_000)
