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
def test_add_complete_and_delete_todos(page: Page) -> None:
    """Add todos from JSON, mark one completed, verify counts, and delete a todo."""
    todos = _load_todos()
    page.goto("")

    _add_todos(page, todos)

    todo_items = page.get_by_test_id("todo-item")
    todo_titles = page.get_by_test_id("todo-title")
    todo_count = page.get_by_test_id("todo-count")

    expect(todo_items).to_have_count(len(todos))
    expect(todo_titles).to_have_text(todos)
    expect(todo_count).to_have_text(f"{len(todos)} items left")

    # Mark the first todo as completed and verify active / completed counts
    first_todo = todo_items.nth(0)
    first_todo.get_by_role("checkbox").check()

    expect(first_todo).to_have_class(re.compile(r"completed"))
    expect(todo_items.get_by_role("checkbox", checked=True)).to_have_count(1)
    expect(todo_items.get_by_role("checkbox", checked=False)).to_have_count(len(todos) - 1)
    expect(todo_count).to_have_text(f"{len(todos) - 1} items left")

    # Delete the second todo item and verify the remaining list
    item_to_delete = todo_items.filter(has_text=todos[1])
    item_to_delete.hover()
    item_to_delete.get_by_role("button", name="Delete").click()

    expected_remaining = [todos[0], todos[2]]
    expect(todo_items).to_have_count(len(expected_remaining))
    expect(todo_titles).to_have_text(expected_remaining)
    expect(todo_count).to_have_text("1 item left")
