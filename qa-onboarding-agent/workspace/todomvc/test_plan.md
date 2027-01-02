# Stage 2b Test Plan (HITL Approved) — Playwright TodoMVC

- **Target URL**: `https://demo.playwright.dev/todomvc`
- **Discovery Report**: [`discovery_report.md`](./discovery_report.md)
- **Deterministic Routing Decision**: [`routing_decision.md`](./routing_decision.md)
- **Selected Strategy Profile**: `poc-light`
- **Selected Golden Blueprint**: `01-feature-based` (`specs/templates/tier1_feature_based.py` + `specs/templates/conftest_template.py`)
- **HITL Status**: ✅ Approved

---

## 1. Smoke Tests (`@pytest.mark.smoke`, `@pytest.mark.p0` — Read-Only)

| ID | Test Function | Verification Scope |
| :-: | :--- | :--- |
| S-1 | `test_todomvc_homepage_smoke` | Entry route returns HTTP `< 400`, `<title>` matches `TodoMVC`, `heading "todos"` and `"What needs to be done?"` textbox are visible & enabled, 0 same-origin `pageerror`/`5xx`. |

## 2. Essential Tests (`@pytest.mark.essential`, `@pytest.mark.p0` — 1–2 Core Journeys)

| ID | Test Function | Verification Scope |
| :-: | :--- | :--- |
| E-1 | `test_add_complete_filter_and_clear_todo_journey` | Add 2 todos, mark the first completed, verify counter (`1 item left`), filter `Active` / `Completed` / `All`, click `Clear completed` and confirm only active item remains. |
| E-2 | `test_todo_persists_across_page_reload` | Add a todo, reload the page, and assert SPA `localStorage` preserves the item and counter. |

## 3. Explicit Out-of-Scope
- Cross-site navigation to external `https://todomvc.com/` link (excluded from Gate 1 to prevent third-party flakiness).
