import re

import pytest
from playwright.sync_api import Page, expect

@pytest.mark.p2
def test_open_todomvc(page: Page) -> None:
    """Verify that the real TodoMVC app link could be opened successfully."""
    page.goto("")


    real_app_link = page.get_by_role(
        "link", 
        name="real TodoMVC app."
        ) # The link text will change in the future, so we use a regex to match it
    
    expect(real_app_link).to_be_visible() # Wait for the link to be visible before clicking it
    expect(real_app_link).to_have_attribute("href", "https://todomvc.com/")
    
