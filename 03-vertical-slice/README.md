# 03. Vertical Slice / Domain-Driven (`03-vertical-slice/`)

> 狀態：✅ Completed（Phase 3 — 已完成 `shared/` 平台層、`pytest_plugins` 註冊、`auth` / `pim` / `leave` 三個獨立業務切片與全部 9 個測試驗證）

---

## 架構定位與設計理念

- **目標網站**：[OrangeHRM Demo](https://opensource-demo.orangehrmlive.com)（OrangeHRM OS 5.9.1 多模組 HRM 系統）
- **核心套件**：`pytest`, `pytest-playwright`
- **設計哲學**：**高內聚、低耦合的業務垂直切片（Vertical Slice / DDD）**——打破傳統水平分層（所有 Page 擠在 `pages/`、所有測試擠在 `tests/`），改以業務領域（`modules/auth/`、`modules/pim/`、`modules/leave/`）各自封裝 Page、Data 與 Test，僅將真正跨模組的基底抽離至 `shared/` 並由 `conftest.py` 透過 `pytest_plugins` 載入。

### 為什麼這是「小團隊 + 多 AI Agent 員工」的核心王牌架構？
1. **明確的分權邊界（Human Owns `shared/`, Agents Own `modules/<domain>/`）**：
   - 人類架構師負責維護 `shared/`（共用側邊欄、認證 `storage_state`、同源健康監聽、導航與逾時策略）與根目錄 `conftest.py`。
   - 不同工程師或 AI Agent 員工各自指派單一業務 Slice（例如 Agent A 管 `modules/pim/`、Agent B 管 `modules/leave/`），彼此零跨模組匯入、Context Window 乾淨、大幅降低 Git Merge 衝突。
2. **`pytest_plugins` 宣告式載入共用 Fixture**：
   - 根目錄 `conftest.py` 僅註冊 `pytest_plugins = ["shared.fixtures.auth_fixtures"]`（並內建 `_SUBPROJECT_ROOT` `sys.path` 防呆），無需在各模組手動重複匯入 Fixture。
3. **實戰抗不穩定設計（公開共享 Demo 系統經驗）**：
   - **動態讀取首列 ID 取代寫死姓名**：OrangeHRM 公開 Demo 資料庫會被全球訪客隨時異動；`modules/pim/` 改為動態讀取表格首列現有 Employee ID 再執行查詢，並以合法長度內（≤10 字元，避開 422 驗證錯誤）的不存在 ID 驗證 `No Records Found`，達成 100% 確定性。
   - **慢速 SPA 導航與嚴格模式防呆**：採用 `wait_until="domcontentloaded"` 搭配 45 秒導航逾時與 15 秒 Web-First Assertion；對重複標題（`Leave` vs. `Leave List`）強制使用 `exact=True`。

---

## Test Strategy Summary（對齊 [`docs/specs/test-strategy-spec.md`](../docs/specs/test-strategy-spec.md)）

- **目標網址與環境**：`https://opensource-demo.orangehrmlive.com`（公開共享 Demo）
- **對應架構模板與策略 Profile**：`03-vertical-slice` / `modular-vertical-slice`
- **探勘地圖**：[`sut-map.md`](./sut-map.md)
- **In-Scope 核心路徑（Gate 1：`smoke` / `p0`）**：
  1. `auth`：登入頁載入可用性、`Admin` 登入成功並進入 Dashboard
  2. `pim`：透過共用側邊欄進入 PIM 驗證表格載入、動態取得首列 Employee ID 查詢並驗證符合資料列
  3. `leave`：透過共用側邊欄進入 Leave 驗證篩選面板與結果表格渲染
- **In-Scope 功能回歸（Gate 2：`p1` / `regression`）**：
  1. `auth`：參數化無效憑證（錯誤密碼、不存在帳號）顯示 `Invalid credentials` 警示
  2. `pim`：搜尋不存在之合法長度 Employee ID 顯示 `No Records Found` 與 0 列資料
  3. `leave`：切換 `Include Past Employees`、執行 `Search` 驗證摘要與表格、點擊 `Reset` 驗證核取方塊與狀態標籤清空
- **明確 Out-of-Scope**：修改或刪除共享 Demo 帳號／員工資料（避免污染公共環境）、第三方社群外連與 Upgrade 外部連結跳轉。
- **測試資料與認證策略**：各 Slice 自持領域資料（`auth_data.py` / `pim_data.py` / `leave_data.py`），認證由 `shared/fixtures/auth_fixtures.py` 單次登入存為 `.auth/admin_user.json`（`orangehrm` Cookie）跨 Slice 復用。
- **放行紅線（Exit Criteria）**：Gate 1 (`smoke or p0`) 100% 通過、0 Same-Origin `5xx` / `pageerror`。

---

## 測試案例規格表（Test Matrix）

| 狀態 | 業務 Slice | Markers | 測試名稱 | 驗證重點 | 對應閘門 |
| :-: | :--- | :-: | :--- | :--- | :--- |
| ✅ | `modules/auth/test_auth.py` | `smoke`, `auth`, `p0` | `test_login_page_renders_form_smoke` | 開啟登入頁，驗證 `OrangeHRM` 標題與表單就緒 | Gate 1 |
| ✅ | `modules/auth/test_auth.py` | `auth`, `p0` | `test_admin_login_succeeds_and_displays_dashboard` | `Admin` 登入成功，驗證 URL、Sidepanel 與 `Dashboard` 標題 | Gate 1 |
| ✅ | `modules/auth/test_auth.py` | `auth`, `p1`, `regression` | `test_invalid_credentials_display_alert`（×2 參數化） | 錯誤密碼與不存在帳號皆顯示 `Invalid credentials` Alert | Gate 2 |
| ✅ | `modules/pim/test_pim.py` | `smoke`, `pim`, `p0` | `test_pim_module_loads_employee_table_smoke` | 復用 `storage_state` 經側邊欄進入 PIM 並確認員工表格有資料 | Gate 1 |
| ✅ | `modules/pim/test_pim.py` | `pim`, `p0` | `test_search_existing_employee_by_id_renders_matching_row` | 動態擷取首列 Employee ID 查詢、驗證相符列渲染並重設篩選 | Gate 1 |
| ✅ | `modules/pim/test_pim.py` | `pim`, `p1`, `regression` | `test_search_nonexistent_employee_shows_no_records_found` | 查詢不存在之 Employee ID（`ZZZ999999`）驗證 `No Records Found` 與 0 列 | Gate 2 |
| ✅ | `modules/leave/test_leave.py` | `smoke`, `leave`, `p0` | `test_leave_module_renders_filter_interface_smoke` | 復用 `storage_state` 經側邊欄進入 Leave 驗證篩選面板與表格就緒 | Gate 1 |
| ✅ | `modules/leave/test_leave.py` | `leave`, `p1`, `regression` | `test_leave_filter_search_and_reset_controls` | 切換 `Include Past Employees`、執行 `Search` 並驗證 `Reset` 清空狀態 | Gate 2 |

---

## 目錄結構

```text
03-vertical-slice/
├── shared/                           # 人類架構師維護之共用層（Agent 禁止擅改）
│   ├── components/
│   │   └── sidebar.py                # 跨 12 模組共用 Sidepanel 導覽元件
│   ├── fixtures/
│   │   └── auth_fixtures.py          # Session storage_state、authenticated_page 與同源健康監聽
│   └── utils/
│       └── helpers.py                # 導航（domcontentloaded）、逾時設定與 URL 清洗
├── modules/                          # 業務垂直切片（可分派不同隊友／AI Agent 並行開發）
│   ├── auth/                         # 認證領域（auth_data.py, auth_page.py, test_auth.py）
│   ├── pim/                          # 員工管理領域（pim_data.py, pim_page.py, test_pim.py）
│   └── leave/                        # 請假管理領域（leave_data.py, leave_page.py, test_leave.py）
├── conftest.py                       # sys.path 防呆 + pytest_plugins 載入 shared fixtures
├── sut-map.md                        # OrangeHRM 實站探勘地圖與已驗證 Locator 速查表
├── .python-version                   # 固定 Python 3.12
├── pyproject.toml                    # 獨立相依宣告、testpaths=["modules"] 與 strict markers
├── uv.lock                           # 鎖定的依賴版本
└── README.md
```

---

## 執行方式

### 方式一：從 Monorepo 根目錄直接執行（免 `cd`，推薦）
```bash
# 全套 9 個測試（橫跨 auth / pim / leave）
uv run --directory 03-vertical-slice pytest

# 依閘門或單一業務 Slice 篩選執行
uv run --directory 03-vertical-slice pytest -m "smoke or p0"   # Gate 1（5 個測試）
uv run --directory 03-vertical-slice pytest -m auth            # 僅跑 Auth Slice
uv run --directory 03-vertical-slice pytest -m pim             # 僅跑 PIM Slice
uv run --directory 03-vertical-slice pytest -m leave           # 僅跑 Leave Slice
```

### 方式二：進入子專案目錄執行
```bash
cd 03-vertical-slice
uv sync
uv run playwright install chromium
uv run pytest
```

> **效能備註**：OrangeHRM 公開 Demo 伺服器偶發回應較慢（單次頁面載入約 5～15 秒），全套 9 個測試約需 2～3 分鐘；PR 階段建議只跑 `-m "smoke or p0"` 或單一變更模組（例如 `uv run --directory 03-vertical-slice pytest modules/pim`）。

---

## 下一步演進（Next Step）

當產品需要讓 PM、BA 或非技術利害關係人直接閱讀並簽核驗收規格（Living Documentation）時，可進入下一個階段體驗 BDD 的優勢與維護取捨：
👉 **[`04-bdd-pytest/`](../04-bdd-pytest/)** — 以 Gherkin `.feature` 描述業務行為，底層仍複用 POM 保持程式碼整潔！
