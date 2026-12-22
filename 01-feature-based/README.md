# 01. Feature-Based Structure (`01-feature-based/`)

> 狀態：✅ Completed（Phase 1）

## 架構定位
- **目標網站**：[Playwright TodoMVC](https://demo.playwright.dev/todomvc)
- **設計目標**：極簡功能導向架構，適合小型專案、POC 驗證或快速 Smoke Test，刻意不建立 `conftest.py` 與 Page Object，避免過早過度設計。
- **核心套件**：`pytest`, `pytest-playwright`

---

## 受測系統（SUT）導覽：Playwright TodoMVC 是什麼？

[Playwright TodoMVC](https://demo.playwright.dev/todomvc) 是 **Playwright 官方維護的標準 React 待辦事項（To-Do List）練習網站**，專門用來練習與示範現代網頁 UI 自動化測試。

### 網站技術特性（寫測試前必知）
- **純前端 SPA、免登入、無後端 API**：打開即用，不會有帳號鎖定或網路驗證碼問題，非常適合練習 UI 定位器與狀態斷言。
- **資料存於 `localStorage`（key: `react-todos`）**：新增或修改待辦事項後，**重新整理頁面（`page.reload()`）資料仍會保留**；但由於 `pytest-playwright` 每個測試預設會建立全新的獨立 `BrowserContext`，不同測試之間天然隔離、不會互相污染。
- **語意化結構完善**：頁面同時提供標準 ARIA Roles 與 `data-testid` 屬性，是練習 Playwright 韌性定位器的最佳教材。

### 頁面功能與推薦 Locator 速查表

> 以下所有定位器皆已對即時網站驗證可用，方便你直接構思並撰寫新測試案例：

| 頁面區塊 / 功能 | 使用者操作行為 | 推薦 Playwright Locator |
| :--- | :--- | :--- |
| **頁面主標題** | 確認頁面正常渲染（標題為 `React • TodoMVC`） | `page.get_by_role("heading", name="todos")` |
| **新增待辦輸入框** | 輸入文字後按 `Enter` 新增待辦 | `page.get_by_placeholder("What needs to be done?")` |
| **待辦項目列（單筆）** | 每筆待辦的容器（完成時會加上 `completed` class） | `page.get_by_test_id("todo-item")` |
| **待辦項目文字** | 讀取或斷言每筆待辦的顯示文字 | `page.get_by_test_id("todo-title")` |
| **單筆完成勾選框** | 勾選 / 取消勾選單筆待辦 | `todo_item.get_by_role("checkbox")` |
| **單筆刪除按鈕** | 需先對該列 `hover()` 才會顯示，點擊後刪除 | `todo_item.get_by_role("button", name="Delete")` |
| **雙擊編輯輸入框** | 對待辦項目 `dblclick()` 開啟，`Enter` 儲存、`Escape` 取消 | `page.get_by_role("textbox", name="Edit")` |
| **全選切換框** | 一鍵將所有待辦切換為「全部完成 / 全部未完成」 | `page.get_by_label("Mark all as complete")` |
| **剩餘計數器** | 顯示剩餘未完成數量（`1 item left` / `N items left`） | `page.get_by_test_id("todo-count")` |
| **狀態篩選連結** | 切換顯示全部、進行中或已完成清單 | `page.get_by_role("link", name="All" \| "Active" \| "Completed")` |
| **清除已完成按鈕** | 至少有 1 筆已完成項目時出現，點擊一次清空已完成項 | `page.get_by_role("button", name="Clear completed")` |

### 測試案例發想切入點（給自己出題用）
除了目前已實作的基礎 Smoke / 新增刪除 / 篩選外，你也可以從以上功能延伸思考：
- **雙擊編輯**：修改文字後按 `Enter` 儲存、按 `Escape` 取消編輯、清空文字後儲存會發生什麼？
- **批次操作**：`Mark all as complete` 全選與反選、`Clear completed` 按鈕的顯示/隱藏與清除效果。
- **狀態持久化**：新增並勾選項目後執行 `page.reload()`，驗證狀態是否正確保留。
- **邊界輸入**：輸入純空白字元按 `Enter` 是否會被忽略？

---

## 目錄結構

```text
01-feature-based/
├── tests/
│   ├── todo/
│   │   ├── test_add_delete.py       # 新增多筆、勾選完成、驗證計數與刪除
│   │   └── test_filter_complete.py  # All / Active / Completed 篩選驗證
│   └── test_smoke.py                # 頁面標題與輸入框可見性冒煙測試
├── test_data/
│   └── todos.json                   # 外部測試資料
├── .python-version
├── pytest.ini                       # base-url、markers 與失敗截圖/Trace 設定
├── pyproject.toml
├── uv.lock
└── README.md
```

---

## 執行方式

```bash
cd 01-feature-based

# 1. 同步此子專案獨立環境
uv sync

# 2. 安裝 Chromium 瀏覽器（首次執行需要）
uv run playwright install chromium

# 3. 執行全部測試
uv run pytest -v

# 僅執行 smoke 標記測試
uv run pytest -m smoke -v

# 僅執行 todo 功能測試（並開啟瀏覽器視窗觀察）
uv run pytest -m todo --headed --slowmo 300
```

---

## 本階段學習重點
1. **`pytest.ini` 基礎配置**：透過 `--base-url` 集中管理測試網址（當 `base-url` 含子路徑 `/todomvc` 時，測試內用 `page.goto("")` 即可完整保留子路徑），搭配 `--strict-markers` 管理 `smoke` / `todo` 分組，並在失敗時自動保留截圖與 Trace。
2. **韌性定位器（Resilient Locators）**：全程使用 `get_by_placeholder`、`get_by_role`、`get_by_label`、`get_by_test_id`，不依賴脆弱的 CSS 階層或 XPath。
3. **Web-First Assertions**：全面使用 `expect(...)` 自動等待元素狀態穩定，杜絕 `time.sleep()`。
4. **觀察演進痛點**：注意 `_load_todos()` 與 `_add_todos()` 在兩個測試檔中重複出現——這正是下一個階段 `02-classic-pom` 引入 `conftest.py` 與 Page Object Model 的動機！
