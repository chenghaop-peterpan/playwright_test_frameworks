import json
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
