"""Reusable Sidepanel navigation component shared across all OrangeHRM domain slices."""

from __future__ import annotations

from playwright.sync_api import Locator, Page, expect


class Sidebar:
    """Encapsulates OrangeHRM's left Sidepanel navigation and module filtering."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self.nav: Locator = page.get_by_role("navigation", name="Sidepanel")
        self.search_input: Locator = self.nav.get_by_placeholder("Search")
        self.menu_links: Locator = self.nav.get_by_role("listitem").get_by_role("link")

    def expect_visible(self) -> None:
        """Assert the Sidepanel navigation is visible after authentication."""
        expect(self.nav).to_be_visible()

    def navigate_to_module(self, module_name: str) -> None:
        """Click a primary module link (e.g., 'PIM', 'Leave', 'Dashboard') in the Sidepanel."""
        self.expect_visible()
        module_link = self.nav.get_by_role("link", name=module_name, exact=True)
        expect(module_link).to_be_visible()
        module_link.click()

    def filter_modules(self, query: str) -> None:
        """Filter the sidebar module list using the built-in Search box."""
        self.expect_visible()
        self.search_input.fill(query)

    def clear_filter(self) -> None:
        """Clear the sidebar Search box."""
        self.search_input.fill("")

    def expect_module_heading(self, module_name: str) -> None:
        """Assert the topbar breadcrumb displays the active module heading."""
        expect(self.page.get_by_role("heading", name=module_name, exact=True)).to_be_visible()
