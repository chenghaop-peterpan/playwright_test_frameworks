import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import Page, expect

DATA_FILE = Path(__file__).resolve().parents[2] / "test_data" / "todos.json"


def _load_todos() -> list[str]:
    return json.loads(DATA_FILE.read_text(encoding="utf-8"))["items"]


def _add_todos(page: Page, items: list[str]) -> None:
    new_todo_input = page.get_by_placeholder("What needs to be done?")
    for item in items:
        new_todo_input.fill(item)
        new_todo_input.press("Enter")


@pytest.mark.todo
@pytest.mark.p0
def test_filter_todos_by_all_active_and_completed(page: Page) -> None:
    """Verify All, Active, and Completed filters display the expected todo items."""
    todos = _load_todos()
    page.goto("")

    _add_todos(page, todos)

    todo_items = page.get_by_test_id("todo-item")
    todo_titles = page.get_by_test_id("todo-title")

    # Complete the second todo item
    completed_item = todos[1]
    active_items = [todos[0], todos[2]]
    todo_items.filter(has_text=completed_item).get_by_role("checkbox").check()

    # Filter: Active
    page.get_by_role("link", name="Active").click()
    expect(todo_items).to_have_count(len(active_items))
    expect(todo_titles).to_have_text(active_items)

    # Filter: Completed
    page.get_by_role("link", name="Completed").click()
    expect(todo_items).to_have_count(1)
    expect(todo_titles).to_have_text([completed_item])

    # Filter: All
    page.get_by_role("link", name="All").click()
    expect(todo_items).to_have_count(len(todos))
    expect(todo_titles).to_have_text(todos)


@pytest.mark.todo
@pytest.mark.p1
@pytest.mark.regression
def test_toggle_all_and_clear_completed(page: Page) -> None:
    """Verify Mark all as complete toggles all items and Clear completed empties the list."""
    todos = _load_todos()
    page.goto("")
    _add_todos(page, todos)

    todo_items = page.get_by_test_id("todo-item")
    todo_count = page.get_by_test_id("todo-count")
    clear_completed_btn = page.get_by_role("button", name="Clear completed")

    # Initially no items are completed, so Clear completed is hidden
    expect(clear_completed_btn).to_be_hidden()

    # Mark all items as complete
    page.get_by_label("Mark all as complete").check()

    expect(todo_items.get_by_role("checkbox", checked=True)).to_have_count(len(todos))
    expect(todo_count).to_have_text("0 items left")
    expect(clear_completed_btn).to_be_visible()

    # Clear all completed items and verify empty state
    clear_completed_btn.click()

    expect(todo_items).to_have_count(0)
    expect(clear_completed_btn).to_be_hidden()


@pytest.mark.todo
@pytest.mark.p1
@pytest.mark.regression
def test_todos_persist_after_page_reload(page: Page) -> None:
    """Verify todo texts, completed state, and counter survive a full page reload."""
    todos = _load_todos()
    page.goto("")
    _add_todos(page, todos)

    todo_items = page.get_by_test_id("todo-item")
    todo_items.nth(0).get_by_role("checkbox").check()

    page.reload()

    todo_items = page.get_by_test_id("todo-item")
    todo_titles = page.get_by_test_id("todo-title")
    todo_count = page.get_by_test_id("todo-count")

    expect(todo_items).to_have_count(len(todos))
    expect(todo_titles).to_have_text(todos)
    expect(todo_items.nth(0)).to_have_class(re.compile(r"completed"))
    expect(todo_items.nth(0).get_by_role("checkbox")).to_be_checked()
    expect(todo_items.nth(1).get_by_role("checkbox")).not_to_be_checked()
    expect(todo_items.nth(2).get_by_role("checkbox")).not_to_be_checked()
    expect(todo_count).to_have_text(f"{len(todos) - 1} items left")
