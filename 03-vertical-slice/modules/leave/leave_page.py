"""Page Object encapsulated within the Leave vertical slice."""

from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from modules.leave.leave_data import (
    DEFAULT_STATUS_CHIP,
    LEAVE_MODULE_NAME,
    LEAVE_SECTION_HEADING,
)
from shared.components.sidebar import Sidebar


class LeavePage:
    """Encapsulates OrangeHRM Leave List navigation and filter panel assertions."""

    def __init__(self, page: Page, sidebar: Sidebar) -> None:
        self.page = page
        self.sidebar = sidebar
        self.section_heading: Locator = page.get_by_role(
            "heading",
            name=LEAVE_SECTION_HEADING,
            exact=True,
        )
        self.date_inputs: Locator = page.get_by_placeholder("yyyy-dd-mm")
        self.employee_name_input: Locator = page.get_by_placeholder("Type for hints...")
        self.include_past_employees_checkbox: Locator = page.get_by_role("checkbox")
        self.include_past_employees_switch: Locator = page.locator(".oxd-switch-input")
        self.default_status_chip: Locator = page.locator(".oxd-chip").filter(
            has_text=DEFAULT_STATUS_CHIP
        )
        self.search_button: Locator = page.get_by_role("button", name="Search")
        self.reset_button: Locator = page.get_by_role("button", name="Reset")
        self.results_table: Locator = page.get_by_role("table")
        self.records_summary: Locator = page.get_by_text(
            re.compile(r"(No Records Found|\(\d+\) Record(s)? Found)")
        ).first

    def open_via_sidebar(self) -> None:
        """Navigate to Leave through the shared Sidepanel and verify filter UI renders."""
        self.sidebar.navigate_to_module(LEAVE_MODULE_NAME)
        self.expect_filter_interface_loaded()

    def expect_filter_interface_loaded(self) -> None:
        """Assert the Leave List filter panel and results table are visible."""
        expect(self.page).to_have_url(re.compile(r"/leave/viewLeaveList"))
        self.sidebar.expect_module_heading(LEAVE_MODULE_NAME)
        expect(self.section_heading).to_be_visible()
        expect(self.date_inputs).to_have_count(2)
        expect(self.employee_name_input).to_be_visible()
        expect(self.default_status_chip).to_be_visible()
        expect(self.search_button).to_be_enabled()
        expect(self.reset_button).to_be_enabled()
        expect(self.results_table).to_be_visible()

    def toggle_include_past_employees(self) -> None:
        """Toggle the 'Include Past Employees' switch and assert its checked state."""
        expect(self.include_past_employees_checkbox).not_to_be_checked()
        self.include_past_employees_switch.click()
        expect(self.include_past_employees_checkbox).to_be_checked()

    def submit_search(self) -> None:
        """Execute a Leave List search and verify the summary banner renders."""
        self.search_button.click()
        expect(self.records_summary).to_be_visible(timeout=15_000)
        expect(self.results_table).to_be_visible(timeout=15_000)

    def reset_filters(self) -> None:
        """Reset Leave List filters and verify toggle and status chip are cleared."""
        self.reset_button.click()
        expect(self.include_past_employees_checkbox).not_to_be_checked(timeout=15_000)
        expect(self.default_status_chip).to_be_hidden(timeout=15_000)
        expect(self.results_table).to_be_visible(timeout=15_000)
