"""Stage 3 generated Smoke Test strictly following specs/templates/tier1_feature_based.py."""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, expect


@pytest.mark.smoke
@pytest.mark.p0
def test_todomvc_homepage_smoke(page: Page) -> None:
    """Verify TodoMVC entry route responds cleanly and renders core interactive controls."""
    response = page.goto("")
    assert response is not None and response.ok, f"Expected HTTP < 400, got {response}"

    expect(page).to_have_title(re.compile(r"TodoMVC"))
    expect(page.get_by_role("heading", name="todos")).to_be_visible()

    new_todo_input = page.get_by_placeholder("What needs to be done?")
    expect(new_todo_input).to_be_visible()
    expect(new_todo_input).to_be_enabled()
