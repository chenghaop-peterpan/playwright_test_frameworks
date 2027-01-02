"""Stage 3 generated Essential Tests strictly following specs/templates/tier1_feature_based.py."""

from __future__ import annotations

import re

import pytest
from playwright.sync_api import Page, expect


@pytest.mark.essential
@pytest.mark.p0
def test_add_complete_filter_and_clear_todo_journey(page: Page) -> None:
    """Verify the primary TodoMVC lifecycle: add, complete, filter, and clear completed."""
    page.goto("")

    new_todo_input = page.get_by_placeholder("What needs to be done?")
    for item in ("Review onboarding plan", "Run CI smoke gate"):
        new_todo_input.fill(item)
        new_todo_input.press("Enter")

    todo_items = page.get_by_test_id("todo-item")
    todo_titles = page.get_by_test_id("todo-title")
    todo_count = page.get_by_test_id("todo-count")

    expect(todo_items).to_have_count(2)
    expect(todo_count).to_have_text("2 items left")

    # Complete the first item
    todo_items.nth(0).get_by_role("checkbox").check()
    expect(todo_items.nth(0)).to_have_class(re.compile(r"completed"))
    expect(todo_count).to_have_text("1 item left")

    # Filter Active -> Completed -> All
    page.get_by_role("link", name="Active").click()
    expect(todo_titles).to_have_text(["Run CI smoke gate"])

    page.get_by_role("link", name="Completed").click()
    expect(todo_titles).to_have_text(["Review onboarding plan"])

    page.get_by_role("link", name="All").click()
    expect(todo_items).to_have_count(2)

    # Clear completed and confirm remaining active item
    page.get_by_role("button", name="Clear completed").click()
    expect(todo_items).to_have_count(1)
    expect(todo_titles).to_have_text(["Run CI smoke gate"])


@pytest.mark.essential
@pytest.mark.p1
def test_todo_persists_across_page_reload(page: Page) -> None:
    """Verify created todo items persist in SPA localStorage across full page reload."""
    page.goto("")

    new_todo_input = page.get_by_placeholder("What needs to be done?")
    new_todo_input.fill("Verify localStorage persistence")
    new_todo_input.press("Enter")

    page.reload()

    expect(page.get_by_test_id("todo-item")).to_have_count(1)
    expect(page.get_by_test_id("todo-title")).to_have_text(["Verify localStorage persistence"])
    expect(page.get_by_test_id("todo-count")).to_have_text("1 item left")
