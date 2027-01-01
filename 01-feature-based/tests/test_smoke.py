import re

import pytest
from playwright.sync_api import Page, expect


@pytest.mark.smoke
@pytest.mark.p0
def test_todomvc_page_loads_with_title_and_input(page: Page) -> None:
    """Verify the TodoMVC homepage loads with the expected title and input field."""
    page.goto("")

    expect(page).to_have_title(re.compile(r"TodoMVC"))
    expect(page.get_by_role("heading", name="todos")).to_be_visible()

    new_todo_input = page.get_by_placeholder("What needs to be done?")
    expect(new_todo_input).to_be_visible()
    expect(new_todo_input).to_be_enabled()
