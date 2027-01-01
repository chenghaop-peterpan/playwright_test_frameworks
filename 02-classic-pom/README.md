# 02. Classic POM + Fixtures (`02-classic-pom/`)

> 狀態：✅ Completed（Phase 2 — 已完成 POM、共用 Navbar Component、`storage_state` 登入態復用、同源健康監聽與全部 9 個測試驗證）

---

## 架構定位與設計理念

- **目標網站**：[SauceDemo](https://www.saucedemo.com)（Swag Labs 電商示範站）
- **核心套件**：`pytest`, `pytest-playwright`
- **設計哲學**：**業界黃金基準（Classic Page Object Model + Composition + Auth State Reuse）**——解決 `01-feature-based` 出現的「Locator 散落多檔重複維護」與「每個測試重複走登入流程耗時」兩大痛點。

### 本階段關鍵工程設計
1. **Page Object + Component 組合（Composition）**：
   - `BasePage` 統一處理導覽與 URL/Title 斷言。
   - 跨頁共用的頂部欄抽離為 `src/components/navbar.py`（購物車徽章、開關選單、登出與區段標題），由 `InventoryPage` 與 `CartPage` 組合使用。
   - 測試檔（`test_login.py`、`test_checkout.py`）**零裸 `page.locator(...)`**，全面專注於業務流程與斷言。
2. **Session 級 `storage_state` 登入態復用 + 未登入隔離**：
   - `conftest.py` 的 `auth_storage_state` Fixture 整個 Session 只登入一次並存成 `.auth/standard_user.json`（已納入 `.gitignore`）。
   - `test_checkout.py` 透過 `authenticated_page` 直接帶著 Cookie `session-username` 進入 `/inventory.html`，大幅縮短耗時；`test_login.py` 則明確使用乾淨未登入的 `login_page`（空 Context）驗證登入與錯誤訊息。
3. **全域自訂 Test ID 屬性對齊**：
   - SauceDemo 使用 `data-test="..."` 而非預設 `data-testid`，於 `conftest.py` 啟動時呼叫 `playwright.selectors.set_test_id_attribute("data-test")`，即可統一使用 `get_by_test_id(...)`。
4. **Same-Origin 瀏覽器健康監聽**：
   - 遵循 [`docs/logging-best-practices.md`](../docs/logging-best-practices.md) 與 [`docs/specs/test-strategy-spec.md`](../docs/specs/test-strategy-spec.md)，自動監聽 `pageerror` 與同源 `5xx`，並剝離 URL Query String 防機密外洩。
5. **實戰經驗（靜態 SPA 深層路由 404 Fallback）**：
   - 靜態託管的 React SPA 直接 `GET /inventory.html` 會先回傳 HTTP `404` 外殼再由前端 Router 接管渲染；因此 `BasePage.navigate(..., check_http_ok=False)` 允許 SPA 深層直連並立即交由 `InventoryPage.expect_loaded()` 的 Web-First Assertions 確認真實畫面載入。

---

## Test Strategy Summary（對齊 [`docs/specs/test-strategy-spec.md`](../docs/specs/test-strategy-spec.md)）

- **目標網址與環境**：`https://www.saucedemo.com`（公開 Demo 環境）
- **對應架構模板與策略 Profile**：`02-classic-pom` / `saas-core-e2e`
- **探勘地圖**：[`sut-map.md`](./sut-map.md)
- **In-Scope 核心路徑（Gate 1：`smoke` / `p0`）**：
  1. 登入頁載入可用性、`standard_user` 登入與登出主流程
  2. `storage_state` 直連商品頁載入（6 件商品、購物車初始為空）
  3. 排序 → 加入 2 件商品 → 驗證 Navbar 徽章計數 → 3 步驟結帳與金額小計／總計核對
- **In-Scope 功能回歸（Gate 2：`p1` / `regression`）**：
  1. 參數化登入錯誤驗證（`locked_out_user` 帳號鎖定、`invalid_password` 密碼錯誤）
  2. 參數化商品排序驗證（價格低到高 `lohi`、高到低 `hilo`、名稱 Z 到 A `za`）
- **明確 Out-of-Scope**：頁尾第三方社群外連跨站導航（X / Facebook / LinkedIn）、刻意含缺陷之示範帳號（`problem_user` / `error_user`）。
- **測試資料與認證策略**：靜態角色帳密檔 `test_data/accounts.json` ＋ `.auth/standard_user.json`（`storage_state` 復用）。
- **放行紅線（Exit Criteria）**：Gate 1 (`smoke or p0`) 100% 通過、0 Same-Origin `5xx` / `pageerror`。

---

## 測試案例規格表（Test Matrix）

| 狀態 | 檔案 | Markers | 測試名稱 | 驗證重點 | 對應閘門 |
| :-: | :--- | :-: | :--- | :--- | :--- |
| ✅ | `tests/test_login.py` | `smoke`, `auth`, `p0` | `test_login_page_loads_with_form_controls` | 開啟登入頁，驗證 `Swag Labs` 標題與登入表單互動元件就緒 | Gate 1 |
| ✅ | `tests/test_login.py` | `auth`, `p0` | `test_standard_user_can_login_and_logout` | 正常登入至 `Products`，再透過側邊選單登出回到登入頁 | Gate 1 |
| ✅ | `tests/test_login.py` | `auth`, `p1`, `regression` | `test_invalid_login_shows_expected_error`（×2 參數化） | 驗證 `locked_out_user` 與錯誤密碼顯示對應錯誤提示橫幅 | Gate 2 |
| ✅ | `tests/test_checkout.py` | `smoke`, `checkout`, `p0` | `test_authenticated_inventory_loads_via_storage_state` | 復用 `.auth/standard_user.json` 跳過登入直接載入 6 件商品與空購物車 | Gate 1 |
| ✅ | `tests/test_checkout.py` | `checkout`, `p1`, `regression` | `test_sort_products_updates_inventory_order`（×3 參數化） | 驗證 `lohi`、`hilo`、`za` 排序後的價格與商品名稱順序完全正確 | Gate 2 |
| ✅ | `tests/test_checkout.py` | `checkout`, `p0` | `test_add_two_items_and_complete_checkout` | 排序後加入 2 件商品、驗證 Navbar 徽章 `1 → 2`、完成 3 步驟結帳並核對小計／總計與訂單完成頁 | Gate 1 |

---

## 目錄結構

```text
02-classic-pom/
├── src/
│   ├── components/
│   │   └── navbar.py                # 跨頁共用頂部導覽列、購物車徽章與登出選單
│   ├── pages/
│   │   ├── base_page.py             # 共用導覽、SPA 404 Fallback 支援與基礎斷言
│   │   ├── login_page.py            # 登入表單與錯誤訊息封裝
│   │   ├── inventory_page.py        # 商品列表、排序與加入／移除購物車
│   │   └── cart_page.py             # 購物車與 3 步驟結帳（含金額核對）
│   └── utils/
│       └── helpers.py               # JSON 載入、價格解析與 URL Query 清洗
├── test_data/
│   └── accounts.json                # 測試帳號、結帳商品與客戶資料
├── tests/
│   ├── conftest.py                  # data-test 屬性設定、storage_state 與健康監聽 Fixtures
│   ├── test_login.py                # 未登入 Context 認證測試（正向 + 參數化負向）
│   └── test_checkout.py             # 復用 storage_state 之排序與結帳 E2E 測試
├── sut-map.md                       # SauceDemo 實站探勘地圖與已驗證 Locator 速查表
├── .python-version                  # 固定 Python 3.12
├── pyproject.toml                   # 獨立相依宣告、strict markers 與 logging 設定
├── uv.lock                          # 鎖定的依賴版本
└── README.md
```

---

## 執行方式

### 方式一：進入子專案目錄執行（推薦）
```bash
cd 02-classic-pom

# 1. 建立獨立虛擬環境並安裝依賴
uv sync

# 2. 安裝 Chromium 瀏覽器（首次執行需要）
uv run playwright install chromium

# 3. 執行全套測試（共 9 個案例）
uv run pytest

# 依三層策略閘門篩選執行
uv run pytest -m "smoke or p0"       # Gate 1：PR / 部署快篩（4 個測試）
uv run pytest -m p1                  # Gate 2：參數化回歸（5 個測試）
uv run pytest -m auth                # 僅跑認證測試
uv run pytest -m checkout            # 僅跑購物車與結帳測試

# 本機觀察執行過程
uv run pytest -k "complete_checkout" --headed --slowmo 300
```

### 方式二：從 Monorepo 根目錄直接執行（免 `cd`，自動載入子專案設定）
```bash
# 透過 --directory 自動切換至 02-classic-pom 並載入其獨立 .venv 與 pyproject.toml
uv run --directory 02-classic-pom pytest
uv run --directory 02-classic-pom pytest -m "smoke or p0"
```

> [!WARNING]
> **常見踩坑：`ModuleNotFoundError: No module named 'src'` 或找不到 `--base-url`**
> - 請**勿**在 Monorepo 根目錄直接執行 `pytest 02-classic-pom/tests`，否則 Pytest 不會讀取 `02-classic-pom/pyproject.toml`（內含 `pythonpath = ["."]`、`--base-url=https://www.saucedemo.com` 與註冊 Markers）。
> - 雖然 `tests/conftest.py` 已加上防禦性路徑註冊避免 Collection 報錯，本地端與 CI 一律建議使用 `cd 02-classic-pom && uv run pytest` 或 `uv run --directory 02-classic-pom pytest`。
> - 若使用 **VS Code Test Explorer**，請確認 `.vscode/settings.json` 的 `python.testing.pytestArgs` 指向目前要測的子專案（或以子專案資料夾開啟工作區）。

---

## 下一步演進（Next Step）

當產品成長為多模組企業後台、且有多位工程師與 AI Agent 同時維護時，單一 `src/pages/` 與 `tests/` 目錄開始成為 Git 衝突熱點——這就是推進至下一個階段的時機：
👉 **[`03-vertical-slice/`](../03-vertical-slice/)** — 以業務領域垂直切分（`modules/auth`、`modules/pim`、`modules/leave`）並建立「人管 `shared/`、Agent 管 Slice」的多人並行協作架構！
