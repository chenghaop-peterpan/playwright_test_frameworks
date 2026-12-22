# 01. Feature-Based Structure (`01-feature-based/`)

> 狀態：🚧 Planned（Phase 1）

## 架構定位
- **目標網站**：[Playwright TodoMVC](https://demo.playwright.dev/todomvc)
- **設計目標**：極簡架構，適合小型專案、POC 驗證或 Smoke Test，避免過度設計。
- **核心套件**：`pytest`, `pytest-playwright`

## 預計實作內容
- Smoke test：頁面載入標題與輸入框可見性驗證。
- 新增與刪除：從 `test_data/todos.json` 載入多筆待辦事項，完成勾選、計數驗證與刪除。
- 篩選功能：驗證 `All` / `Active` / `Completed` 切換結果。

