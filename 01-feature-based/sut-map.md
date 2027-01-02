# SUT Discovery Map — Playwright TodoMVC (`01-feature-based`)

> 本文件為「AI QA 0 → 1 快速部署管線」Phase B（安全走迷宮探勘）之**標準輸出範本**，供 Phase C 策略選型與 `qa-onboarding-agent`（`tools/explorer.py`）作為輸出 Schema 基準。

---

## 1. SUT 基本檔案

| 欄位 | 探勘結果 |
| :--- | :--- |
| **目標網址（Base URL）** | `https://demo.playwright.dev/todomvc` |
| **套用探勘劇本（Discovery Profile）** | `Public SPA Profile` |
| **應用程式類型** | 純前端 React Single Page Application（SPA） |
| **認證機制** | 無需登入（公開存取，不需 `storage_state`） |
| **資料儲存機制** | 瀏覽器 `localStorage`（key: `react-todos`），重整頁面後資料保留；跨 `BrowserContext` 天然隔離 |
| **後端 API 依賴** | 無 XHR / REST API 呼叫（完全離線狀態操作） |

---

## 2. 主介面路由與狀態視圖

| 路徑 / 狀態 | 視圖用途 | 前置條件 |
| :--- | :--- | :--- |
| `/`（或 `#/`） | 顯示全部待辦清單（All）與新增輸入框 | 無 |
| `#/active` | 僅顯示未完成待辦事項 | 至少存在 1 筆待辦時顯示底部篩選列 |
| `#/completed` | 僅顯示已完成待辦事項 | 至少存在 1 筆待辦時顯示底部篩選列 |

---

## 3. 已驗證韌性 Locator 速查表

> 所有 Locator 皆遵循 [`AGENTS.md`](../AGENTS.md) 優先序（`role` → `label/placeholder` → `data-testid`）並經即時頁面驗證可用：

| 頁面區塊 / 功能 | 互動方式 | 推薦 Playwright Locator |
| :--- | :--- | :--- |
| 頁面主標題 | 確認頁面渲染完成（`<title>` 含 `TodoMVC`） | `page.get_by_role("heading", name="todos")` |
| 新增待辦輸入框 | `fill()` 文字後 `press("Enter")` | `page.get_by_placeholder("What needs to be done?")` |
| 待辦項目列（單筆） | 列表容器；完成時具 `completed` class | `page.get_by_test_id("todo-item")` |
| 待辦項目文字 | 驗證每筆待辦顯示內容 | `page.get_by_test_id("todo-title")` |
| 單筆完成勾選框 | `check()` / `uncheck()` | `todo_item.get_by_role("checkbox")` |
| 單筆刪除按鈕 | 需先對該列 `hover()` 才會顯示 | `todo_item.get_by_role("button", name="Delete")` |
| 雙擊編輯輸入框 | 對待辦列 `dblclick()` 進入編輯，`Enter` 儲存、`Escape` 取消 | `page.get_by_role("textbox", name="Edit")` |
| 全選切換框 | 一鍵切換全部完成／全部未完成 | `page.get_by_label("Mark all as complete")` |
| 剩餘計數器 | 顯示 `1 item left` / `N items left` | `page.get_by_test_id("todo-count")` |
| 狀態篩選連結 | 切換 `All` / `Active` / `Completed` | `page.get_by_role("link", name="All" \| "Active" \| "Completed")` |
| 清除已完成按鈕 | 至少有 1 筆已完成時可見，點擊清空已完成項目 | `page.get_by_role("button", name="Clear completed")` |
| 官方網站外連 | 頁首說明區連結至官方 TodoMVC 站台 | `page.get_by_role("link", name="real TodoMVC app.")` |

---

## 4. 系統觀察與風險點

1. **純空白輸入處理**：前端會 `trim()` 輸入文字，輸入純空白 `"   "` 按 `Enter` 不應建立待辦項目（已納入 `p1` 邊界測試）。
2. **條件式 UI 顯示**：清單為空時底部篩選列與 `Clear completed` 皆隱藏；至少 1 筆完成後 `Clear completed` 才顯示，清空後再度隱藏（已納入 `p1` 批次操作測試）。
3. **外部連結依賴風險**：`"real TodoMVC app."` 連結指向第三方站台 `https://todomvc.com/`；依測試策略不應於 PR 閘門跨站跳轉，改驗證元素可見且 `href` 正確並歸入 `p2` / `regression`。
4. **無 Console / Network 異常**：預設操作流程無未捕獲 JS 例外或失敗請求。

---

## 5. 架構模板選型建議（Phase C 輸入）

- **推薦模板**：`01-feature-based`
- **選型理由**：單一頁面 SPA、無登入流程、無後端 API、預估測試案例少於 15 條；直接依功能分檔即可在最短時間內建立穩定防線，避免過早引入 POM 或多層抽象造成維護負擔。
- **後續演進觸發條件**：若未來擴增至 3 個以上獨立頁面或 15+ 測試檔重複使用相同 Locator，即升級至 `02-classic-pom`。
