import pytest
from playwright.sync_api import Page, expect


@pytest.mark.p2
@pytest.mark.regression
def test_open_todomvc_link_has_expected_href(page: Page) -> None:
    """Verify the external TodoMVC link is visible and points to the official site."""
    page.goto("")

    real_app_link = page.get_by_role("link", name="real TodoMVC app.")
    expect(real_app_link).to_be_visible()
    expect(real_app_link).to_have_attribute("href", "https://todomvc.com/")
