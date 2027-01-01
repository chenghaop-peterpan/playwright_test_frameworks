# SUT Discovery Map — OrangeHRM Demo (`03-vertical-slice`)

> 本文件依 [`docs/test-strategy-and-ai-workflow.md`](../docs/test-strategy-and-ai-workflow.md) Phase B 規範，透過 Playwright 實站探勘 `https://opensource-demo.orangehrmlive.com`（OrangeHRM OS 5.9.1）之真實 ARIA Tree、12 模組側邊欄與認證機制產出。

---

## 1. SUT 基本檔案

| 欄位 | 探勘結果 |
| :--- | :--- |
| **目標網址（Base URL）** | `https://opensource-demo.orangehrmlive.com`（Title: `OrangeHRM`） |
| **套用探勘劇本（Discovery Profile）** | `Auth-Gated App Profile` |
| **應用程式類型** | 多模組 Vue.js 企業 HRM 後台（共 12 個側邊欄主模組） |
| **認證機制** | 登入後由後端核發 Session Cookie `orangehrm`；支援透過 Playwright `storage_state` 存為 `.auth/admin_user.json` 跨 Slice 復用 |
| **公開 Demo 帳號** | `Admin` / `admin123`（頁面明文顯示） |

---

## 2. 主介面路由與 12 個側邊欄模組

| 模組（Slice） | 路由路徑 | 頂部麵包屑標題 | 對應本專案 Slice |
| :--- | :--- | :--- | :--- |
| **Auth** | `/web/index.php/auth/login` | `Login`（`level=5`） | `modules/auth/` |
| **Dashboard** | `/web/index.php/dashboard/index` | `Dashboard` | 登入後預設入口 |
| **PIM** | `/web/index.php/pim/viewEmployeeList` | `PIM` + `Employee Information` | `modules/pim/` |
| **Leave** | `/web/index.php/leave/viewLeaveList` | `Leave` + `Leave List` | `modules/leave/` |
| 其他 9 個模組 | `Admin`、`Time`、`Recruitment`、`My Info`、`Performance`、`Directory`、`Maintenance`、`Claim`、`Buzz` | — | 保留擴充空間（`nav_modules_count = 12 >= 4`） |

---

## 3. 已驗證韌性 Locator 速查表

| 模組 / 元件 | 元素用途 | 推薦 Playwright Locator |
| :--- | :--- | :--- |
| **Sidebar (`shared/`)** | 側邊欄導覽容器 | `page.get_by_role("navigation", name="Sidepanel")` |
| **Sidebar (`shared/`)** | 模組快速搜尋框 | `sidepanel.get_by_placeholder("Search")` |
| **Sidebar (`shared/`)** | 指定模組連結 | `sidepanel.get_by_role("link", name="<Module>", exact=True)` |
| **Auth (`modules/auth/`)** | 帳密輸入框與登入按鈕 | `get_by_placeholder("Username" \| "Password")`、`get_by_role("button", name="Login")` |
| **Auth (`modules/auth/`)** | 登入失敗警示訊息 | `page.get_by_role("alert")`（內含 `Invalid credentials`） |
| **PIM (`modules/pim/`)** | 區段標題 | `page.get_by_role("heading", name="Employee Information", exact=True)` |
| **PIM (`modules/pim/`)** | Employee Id 篩選框 | `page.locator(".oxd-input-group").filter(has_text="Employee Id").get_by_role("textbox")` |
| **PIM (`modules/pim/`)** | 查詢 / 重設按鈕與結果表格 | `get_by_role("button", name="Search" \| "Reset")`、`get_by_role("table")` |
| **Leave (`modules/leave/`)** | 區段標題（注意 `exact=True`！） | `page.get_by_role("heading", name="Leave", exact=True)` 與 `name="Leave List", exact=True` |
| **Leave (`modules/leave/`)** | 日期範圍與 `Include Past Employees` | `get_by_placeholder("yyyy-dd-mm")`、`get_by_role("checkbox")`、`get_by_role("button", name="Search" \| "Reset")` |

---

## 4. 實站觀察與抗不穩定設計要點

1. **Strict Mode 標題衝突防呆**：Leave 頁面同時存在 `<h6>Leave</h6>` 與 `<h5>Leave List</h5>`，若未加 `exact=True` 會觸發 Playwright Strict Mode 錯誤。
2. **公開 Demo 站台載入延遲**：`opensource-demo.orangehrmlive.com` 偶發載入慢於 10 秒；導航一律採用 `wait_until="domcontentloaded"` 搭配 `default_navigation_timeout = 45_000` 及 Web-First Assertions 等待 Vue 畫面掛載，大幅降低超時誤報。
3. **共享公開資料庫抗污染設計**：OrangeHRM 公開 Demo 的員工列表會被全球訪客即時修改／刪除；PIM 搜尋測試**嚴禁寫死特定員工姓名**，改為動態讀取表格第 1 列現有 Employee ID 再執行精準查詢，並搭配不存在 ID 驗證 `No Records Found`，達成 100% 確定性。

---

## 5. 架構模板選型依據

- **選定架構**：`03-vertical-slice`（策略 Profile：`modular-vertical-slice`）
- **原因**：具備 12 個獨立業務模組（`nav_modules_count = 12 >= 4`），最能展現「**人管 `shared/`（側邊欄＋認證 Fixture）、不同團隊或 AI Agent 各自並行維護 `modules/<domain>/`**」的高內聚低耦合優勢。
