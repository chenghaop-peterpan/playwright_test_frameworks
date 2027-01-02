# 01. Feature-Based Structure (`01-feature-based/`)

> 狀態：✅ Completed（Phase 1 — 已完成全部 8 個測試與 0 → 1 最小閉環驗證）

## 架構定位與設計理念

- **目標網站**：[Playwright TodoMVC](https://demo.playwright.dev/todomvc)
- **核心套件**：`pytest`, `pytest-playwright`
- **設計哲學**：**極簡起步、零過度設計（Zero Over-Engineering）**——依「使用者功能（Feature）」直接分檔撰寫測試，不提前引入 Page Object Model、不建 `conftest.py`、不包多餘抽象層。

### 解決的問題與優缺點
- **解決的問題**：在小型專案、POC 驗證或剛接手產品時，能在 10 分鐘內建立第一批穩定可執行的端對端（E2E）防護網。
- **核心優點**：
  - 目錄結構高度直覺（`tests/test_smoke.py` + `tests/todo/*.py`），任何人點開測試檔就能從頭到尾讀完流程，不需要在 4~5 個類別檔案間來回跳轉。
  - 學習曲線幾乎為零，非常適合用來專心打好 Playwright 定位器、Web-First Assertions 與 `pytest` 標記（markers）的基本功。
- **刻意不做的事（架構邊界）**：
  - ❌ 不建立 `src/pages/`（留待 `02-classic-pom`）
  - ❌ 不建立 `conftest.py` 自訂 Fixture（留待 `02-classic-pom`）
  - ❌ 不抽共用 helper 模組（保留各檔完全自給自足）

### 演進痛點：什麼時候該升級到 `02-classic-pom`？
當你閱讀本專案的程式碼時，可以直接觀察到兩個已經萌芽的維護痛點：
1. **Locator 與輔助邏輯散落重複**：`test_add_delete.py` 與 `test_filter_complete.py` 各自重複實作了 `_load_todos()`、`_add_todos()`，也各自重複寫了 `page.get_by_placeholder("What needs to be done?")` 與 `page.get_by_test_id("todo-item")`。一旦專案成長到 10+ 個測試檔、前端調整文案或 DOM 結構時，就必須全域搜尋修改。
2. **缺乏共用登入狀態與元件抽離**：TodoMVC 不需登入所以還沒痛感；一旦目標系統需要帳號登入（如 Phase 2 的 SauceDemo），若沒有 `conftest.py` + `storage_state` 登入態復用，每個測試都重複打登入流程會讓執行時間大幅膨脹。

> **判斷準則**：當同一個頁面的操作步驟在 **3 個以上測試檔**重複出現，或測試總數超過 **15~20 條**時，就是升級至 [`02-classic-pom`](../02-classic-pom/) 的最佳時機。

---

## 受測系統（SUT）導覽：Playwright TodoMVC 是什麼？

[Playwright TodoMVC](https://demo.playwright.dev/todomvc) 是 **Playwright 官方維護的標準 React 待辦事項（To-Do List）練習網站**，專門用來練習與示範現代網頁 UI 自動化測試。

### 網站技術特性（寫測試前必知）
- **純前端 SPA、免登入、無後端 API**：打開即用，沒有帳號鎖定或網路驗證碼干擾，非常適合專注練習定位器與狀態斷言。
- **資料存於 `localStorage`（key: `react-todos`）**：新增或修改待辦事項後，**重新整理頁面（`page.reload()`）資料仍會保留**；但由於 `pytest-playwright` 每個測試預設會建立全新的獨立 `BrowserContext`，不同測試之間天然隔離、不會互相污染。
- **語意化結構完善**：頁面同時提供標準 ARIA Roles 與 `data-testid` 屬性，是練習 Playwright 韌性定位器的最佳教材。

### 頁面功能與推薦 Locator 速查表

> 以下 11 個定位器皆已對即時網站驗證可用，寫測試時可直接參考使用：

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

---

## 測試案例規格表（Test Matrix）

本專案依功能面與風險分層切分為 4 支測試檔，共 **8 個自動化測試案例**（同時作為 [0 → 1 測試策略與 AI 工作流](../docs/test-strategy-and-ai-workflow.md) 的第一場閉環驗證，探勘地圖見 [sut-map.md](./sut-map.md)）：

| 狀態 | 檔案 | Markers | 測試名稱 | 具體測試步驟與驗收條件 | 對應風險 / 閘門 |
| :-: | :--- | :-: | :--- | :--- | :--- |
| ✅ | `tests/test_smoke.py` | `smoke`, `p0` | `test_todomvc_page_loads_with_title_and_input` | 開啟首頁 -> 驗證標題含 `TodoMVC`、`todos` 主標題可見、輸入框可見且可輸入 | Gate 1：站台基本可用性 |
| ✅ | `tests/todo/test_add_delete.py` | `todo`, `p0` | `test_add_complete_and_delete_todos` | 載入 `todos.json` 新增 3 筆 -> 勾選第 1 筆完成並驗證 `completed` 樣式與 `2 items left` -> `hover()` 第 2 筆點擊 `Delete` -> 驗證剩餘 2 筆與 `1 item left` | Gate 1：核心 CRUD、外部資料、`hover()` 互動 |
| ✅ | `tests/todo/test_filter_complete.py` | `todo`, `p0` | `test_filter_todos_by_all_active_and_completed` | 新增 3 筆並完成第 2 筆 -> 依序點擊 `Active`（2 筆）、`Completed`（1 筆）、`All`（3 筆）並驗證顯示文字 | Gate 1：狀態篩選與列表條件渲染 |
| ✅ | `tests/todo/test_add_delete.py` | `todo`, `p1`, `regression` | `test_blank_todo_is_ignored` | 在輸入框填入純空白 `"   "` 並按 `Enter` -> 驗證 `todo-item` 筆數維持 `0` | Gate 2：邊界輸入 / 前端 `trim()` 驗證 |
| ✅ | `tests/todo/test_add_delete.py` | `todo`, `p1`, `regression` | `test_edit_todo_and_cancel_with_escape` | 新增 1 筆 -> `dblclick()` 修改文字後按 `Escape` 驗證還原原文字 -> 再次 `dblclick()` 修改後按 `Enter` 驗證更新成功 | Gate 2：雙擊編輯與鍵盤互動（`Escape` / `Enter`） |
| ✅ | `tests/todo/test_filter_complete.py` | `todo`, `p1`, `regression` | `test_toggle_all_and_clear_completed` | 新增 3 筆 -> 驗證 `Clear completed` 初始隱藏 -> 勾選 `Mark all as complete` 驗證全完成與 `0 items left` -> 點擊 `Clear completed` 驗證清單清空且按鈕隱藏 | Gate 2：批次操作與條件顯示控制 |
| ✅ | `tests/todo/test_filter_complete.py` | `todo`, `p1`, `regression` | `test_todos_persist_after_page_reload` | 新增 3 筆並完成第 1 筆 -> 執行 `page.reload()` -> 驗證清單文字、完成樣式/勾選狀態與 `2 items left` 皆完整保留 | Gate 2：SPA `localStorage` 資料持久化 |
| ✅ | `tests/test_open_todomvc.py` | `p2`, `regression` | `test_open_todomvc_link_has_expected_href` | 開啟首頁 -> 驗證 `"real TodoMVC app."` 外連可見且 `href` 為 `https://todomvc.com/`（不跨站導航避免第三方站台抖動） | Gate 3：外部連結屬性驗證 |

> **圖例**：`✅` 已實作並通過驗證（全部 8 支測試已完成）

---

## 目錄結構

```text
01-feature-based/
├── tests/
│   ├── todo/
│   │   ├── test_add_delete.py       # CRUD、空白輸入邊界、雙擊編輯與取消
│   │   └── test_filter_complete.py  # 篩選、全選/清空已完成、重整持久化
│   ├── test_open_todomvc.py         # 外部連結屬性驗證（p2）
│   └── test_smoke.py                # 頁面可用性冒煙測試（smoke / p0）
├── test_data/
│   └── todos.json                   # 外部測試資料（待辦清單文字）
├── sut-map.md                       # Phase B 安全走迷宮探勘地圖標準範本
├── .python-version                  # 固定 Python 3.12（確保套件相容性）
├── pytest.ini                       # base-url、strict markers 與失敗診斷設定
├── pyproject.toml                   # 獨立子專案相依宣告
├── uv.lock                          # 鎖定的依賴版本
└── README.md
```

---

## 執行方式

```bash
cd 01-feature-based

# 1. 建立此子專案獨立虛擬環境並安裝依賴
uv sync

# 2. 安裝 Chromium 瀏覽器（首次執行需要）
uv run playwright install chromium

# 3. 執行全部測試案例（pytest.ini 已預設帶入 -v、--tb=short、--durations=5 與失敗產物留存）
uv run pytest

# 僅執行 smoke 標記測試（快速檢查網站是否存活）
uv run pytest -m smoke

# 僅執行 todo 功能測試（開啟瀏覽器視窗並放慢動作方便學習觀察）
uv run pytest -m todo --headed --slowmo 300

# 只跑單一新寫的測試函式（除錯最快）
uv run pytest -k "test_blank_todo_is_ignored" --headed --slowmo 500
```

---

## 除錯配置與常用指令速查

### 1. `pytest.ini` 內建除錯 `addopts`（CI-Safe 預設值）

以下參數已直接寫進 [pytest.ini](pytest.ini)，每次執行 `uv run pytest` 自動生效，同時保持無頭執行（Headless）以確保 CI 環境穩定：

| 參數 | 分類 | 除錯效益 |
| :--- | :-: | :--- |
| `--screenshot=only-on-failure` | Playwright | 測試失敗時自動擷取畫面，成功不產生檔案 |
| `--full-page-screenshot` | Playwright | 失敗截圖改截**整頁**（包含捲動區），避免關鍵資訊被截斷 |
| `--tracing=retain-on-failure` | Playwright | 失敗時保留完整操作軌跡 `trace.zip`（含 DOM 快照、網路與主控台記錄） |
| `--video=retain-on-failure` | Playwright | 失敗時保留 `.webm` 操作錄影，成功時自動刪除不佔空間 |
| `--output=test-results` | Playwright | 統一將截圖、Trace 與錄影輸出至 `test-results/`（已被 `.gitignore` 忽略） |
| `-v` | Pytest | 預設逐行顯示每個測試名稱與執行結果 |
| `--tb=short` | Pytest | 精簡錯誤堆疊，過濾掉 Playwright 冗長內部呼叫鏈，直指測試失敗行 |
| `-ra` | Pytest | 結尾彙整所有非通過狀態（failed / error / skipped / xfailed） |
| `--durations=5` | Pytest | 列出耗時最慢的前 5 個測試，及早發現效能瓶頸 |
| `--strict-markers` / `--strict-config` | Pytest | 標記名稱或 `pytest.ini` 設定拼錯字時立刻報錯，避免靜默失效 |

> [!WARNING]
> **以下參數雖然語法上都能寫進 `pytest.ini` 的 `addopts`，但 Note：不建議寫死於 `pytest.ini`（建議改在命令列臨時使用）**
> - `--headed`：**不建議寫死**——`pytest-playwright` 沒有 `--headless` 反開關可覆蓋，推上 Linux CI（GitHub Actions）或 Docker 無桌面環境時可能會直接因 `Missing X server or $DISPLAY` 報錯失敗。
> - `--slowmo=500`：**不建議寫死**——會強制拖慢所有測試的每個動作，導致回歸測試與 CI 執行時間暴增。
> - `--pdb` / `--playwright-debug=cli`：**不建議寫死**——失敗時會暫停並等待終端機人工輸入，在 CI 環境下可能會直接卡死直到 Job Timeout。
> - `-x`（`--exitfirst`）：**不建議寫死**——遇到第 1 個失敗就立刻中斷，會導致 CI 報告一次只能看到 1 個錯誤，掩蓋其他同時壞掉的功能。
>
> **Tip**：若本機開發真的不想每次重打 `--headed --slowmo 500`，可額外維護一份獨立設定檔（如 `pytest.debug.ini`），並透過 `uv run pytest -c pytest.debug.ini` 切換，不影響預設給 CI 用的 `pytest.ini`。

### 2. 本機互動式除錯指令（不寫死於 `pytest.ini`）

以下參數僅適合在本機開發時臨時加上（不寫死在 `pytest.ini`，避免 Linux CI 無畫面環境失敗或拖慢執行）：

```bash
# 開啟瀏覽器視窗並放慢每個操作 500ms（肉眼觀察流程）
uv run pytest --headed --slowmo 500

# 只跑單一指定測試（搭配有頭慢動作除錯最快）
uv run pytest -k "test_blank_todo_is_ignored" --headed --slowmo 500

# Fail Fast：遇到第一個失敗立刻停止，不用等整組跑完
uv run pytest -x

# Last Failed：只重跑上一次失敗的測試案例
uv run pytest --lf

# 失敗時自動中斷並進入 Python 互動除錯器（pdb）
uv run pytest --pdb

# 啟動 Playwright CLI 逐步除錯（需搭配 -s 關閉輸出擷取）
uv run pytest --playwright-debug=cli -s

# 開啟 Playwright Trace Viewer 逐格重播失敗測試（含網路、DOM、截圖）
uv run playwright show-trace test-results/<failed-test-folder>/trace.zip
```

---

## 本階段實戰檢核清單（Learning Checklist）

完成本子專案後，你可以用以下 5 點自我檢核是否真正吃透 Phase 1：

- [x] **獨立 `uv` 專案隔離**：理解為何每個子專案獨立維護 `pyproject.toml` + `uv.lock` + `.venv`。
- [x] **`pytest.ini` 基礎配置**：善用 `--base-url`（含子路徑 `/todomvc` 時以 `page.goto("")` 保留完整路徑）、`--strict-markers` 管理 `smoke` / `todo` 分組，以及失敗自動留存截圖與 Trace。
- [x] **韌性定位器（Resilient Locators）**：使用 `get_by_placeholder`、`get_by_role`、`get_by_label`、`get_by_test_id` 搭配 `.filter(has_text=...)` 與範圍限定（scoping），避開脆弱的 CSS 階層與 XPath。
- [x] **Web-First Assertions**：全面使用 `expect(...)`（如 `to_have_count`、`to_have_text`、`to_have_class`、`to_be_checked`、`to_be_hidden`）自動重試等待，徹底杜絕 `time.sleep()`。
- [x] **完成 4 個進階動手練習案例**：實作空白輸入、雙擊編輯/取消、全選清空、重整持久化並全數通過 `uv run pytest`（含三層閘門驗證）。

---

## 下一步演進（Next Step）

當你寫完這 8 個測試、親身感受到兩個測試檔重複維護 `_add_todos()` 與定位器的痛點後，就可以進入下一個架構階段：
👉 **[`02-classic-pom/`](../02-classic-pom/)** — 引入 Page Object Model、共用 UI Component（`navbar.py`）、`conftest.py` Fixture 注入，以及 `storage_state` 登入態復用！
