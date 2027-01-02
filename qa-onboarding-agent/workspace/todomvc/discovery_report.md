# SUT Discovery Report — `https://demo.playwright.dev/todomvc`

## 1. Summary & Guardrail Status

| Metric | Value |
| :--- | :--- |
| Target URL | `https://demo.playwright.dev/todomvc` |
| Discovery Profile | `public-spa` (requested: `auto`) |
| Pre-authenticated `storage_state` | `False` |
| CAPTCHA / Anti-Bot Detected | `False` |
| Unauthenticated Auth Wall | `False` |
| Pages Discovered | `1` |
| Distinct Nav Modules | `0` |
| Observed API Endpoints (XHR/Fetch) | `0` |
| Same-Origin Errors | `0` |
| Third-Party / Console Warnings | `0` |

## 2. Discovered Routes

| Depth | Route Pattern | HTTP | Title | Same-Origin Errors |
| :-: | :--- | :-: | :--- | :-: |
| 0 | `/todomvc` | 200 | React • TodoMVC | 0 |

## 3. Observed API Endpoints (Query-Stripped)

_No XHR/Fetch API requests observed during exploration._

## 4. Per-Page ARIA Accessibility Tree Snapshots

### 4.1 `/todomvc` — React • TodoMVC

```yaml
- text: This is just a demo of TodoMVC for testing, not the
- link "real TodoMVC app.":
  - /url: https://todomvc.com/
- heading "todos" [level=1]
- textbox "What needs to be done?"
- contentinfo:
  - paragraph: Double-click to edit a todo
  - paragraph:
    - text: Created by
    - link "Remo H. Jansen":
      - /url: http://github.com/remojansen/
  - paragraph:
    - text: Part of
    - link "TodoMVC":
      - /url: http://todomvc.com
```
