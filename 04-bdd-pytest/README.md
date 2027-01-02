# 04. BDD Behavior-Driven Development (`04-bdd-pytest/`)

> 狀態：✅ Completed（Phase 4 — 已完成 Gherkin `.feature` 活文件、薄層 Step Definitions、底層 POM 解耦、`storage_state` 復用與全部 6 個 BDD 場景驗證）

---

## 架構定位與設計理念

- **目標網站**：[SauceDemo](https://www.saucedemo.com)（Swag Labs — 與 `02-classic-pom` 相同網站，方便直接對比「純 POM」vs.「BDD + POM」的維護取捨）
- **核心套件**：`pytest`, `pytest-playwright`, `pytest-bdd`
- **設計哲學**：**活文件（Living Documentation）與底層實作徹底分離**——由 `.feature`（Gherkin `Given / When / Then`）描述商業驗收行為，讓 PM / BA / QA 能直接閱讀與簽核；Step Definitions（`step_defs/`）保持極度薄層，所有定位器與等待邏輯完全委派給底層 `pages/`（POM）。

### 實戰導入取捨（什麼時候該用 BDD？什麼時候不該用？）
- **適合導入的條件**：團隊中確實有 PM / BA / 客戶會閱讀或共同撰寫 `.feature` 驗收規格（ATDD / BDD 跨職能協作）。
- **刻意不盲用的原因**：與 `02-classic-pom` 對比可明顯看出，BDD 多了一層 `.feature` ⇄ `step_defs/` 膠水程式碼維護成本；若是純工程師＋AI Agent 團隊，直接用 Markdown Test Matrix + `02`/`03` 往往更省力。
- **本階段關鍵實踐**：
  1. **Gherkin `@tag` 無縫對接 `--strict-markers`**：在 `.feature` 上標註 `@smoke @auth @p0`、`@cart @p1 @regression`，可直接用 `pytest -m "smoke or p0"` 篩選執行，並受 `--strict-markers` 防呆保護。
  2. **薄層 Step Definitions 鐵律**：`step_defs/*.py` 嚴禁直接寫裸 `page.locator(...)` 或複雜流程控制，每一步驟都僅做參數轉傳並呼叫 `LoginPage` / `CartPage`。
  3. **`pytest_bdd_step_error` 結構化可觀測性**：在 `conftest.py` 掛上 Hook，任何步驟失敗時自動在 Log 印出 `Feature / Scenario / Step` 名稱，搭配 Playwright Trace 快速定位問題。
  4. **`Background` + `storage_state` 加速**：`shopping_cart.feature` 的 `Background: Given the user is signed in as "standard_user"` 直接復用 Session 級 `.auth/standard_user.json`，免去每個場景重打登入表單。

---

## Test Strategy Summary（對齊 [`docs/specs/test-strategy-spec.md`](../docs/specs/test-strategy-spec.md)）

- **目標網址與環境**：`https://www.saucedemo.com`（公開 Demo 環境）
- **對應架構模板與策略 Profile**：`04-bdd-pytest` / `bdd-living-spec`
- **In-Scope 核心場景（Gate 1：`@smoke` / `@p0`）**：
  1. `login.feature`：`standard_user` 正常登入並進入商品列表
  2. `shopping_cart.feature`：加入 2 件商品並驗證購物車徽章與內容、單筆商品端對端結帳完成並清空購物車
- **In-Scope 功能回歸（Gate 2：`@p1` / `@regression`）**：
  1. `login.feature`（Scenario Outline）：`locked_out_user` 與錯誤密碼顯示對應錯誤橫幅
  2. `shopping_cart.feature`：於購物車移除商品並驗證徽章與剩餘項目更新
- **明確 Out-of-Scope**：跨站第三方社群外連、重覆性商品排序（已於 `02-classic-pom` 覆蓋）。
- **放行紅線（Exit Criteria）**：Gate 1 (`smoke or p0`) 100% 通過、0 Same-Origin `5xx` / `pageerror`。

---

## BDD 場景規格表（Test Matrix）

| 狀態 | Feature 檔案 | Gherkin Tags | Scenario 摘要 | 對應閘門 |
| :-: | :--- | :-: | :--- | :--- |
| ✅ | `features/login.feature` | `@smoke`, `@auth`, `@p0` | Standard user logs in successfully | Gate 1 |
| ✅ | `features/login.feature` | `@auth`, `@p1`, `@regression` | Unsuccessful login shows a clear error message（Scenario Outline ×2：`locked_out_user` / `wrong_password`） | Gate 2 |
| ✅ | `features/shopping_cart.feature` | `@smoke`, `@cart`, `@p0` | Add two products to cart and verify cart badge and contents | Gate 1 |
| ✅ | `features/shopping_cart.feature` | `@cart`, `@p1`, `@regression` | Remove an item from the shopping cart updates the cart badge | Gate 2 |
| ✅ | `features/shopping_cart.feature` | `@cart`, `@p0` | Complete end-to-end checkout for a selected product | Gate 1 |

---

## 目錄結構

```text
04-bdd-pytest/
├── features/                         # Gherkin 活文件規格（非技術人員可直接審閱）
│   ├── login.feature                 # 認證場景（含 Scenario Outline）
│   └── shopping_cart.feature         # 購物車與結帳場景（含 Background）
├── pages/                            # 底層 Page Objects（集中管理所有定位器與等待）
│   ├── login_page.py
│   └── cart_page.py
├── step_defs/                        # 極薄層 Step Definitions（只委派給 POM）
│   ├── test_login_steps.py
│   └── test_cart_steps.py
├── conftest.py                       # sys.path 防呆、data-test 設定、storage_state 與 pytest_bdd_step_error
├── .python-version                   # 固定 Python 3.12
├── pyproject.toml                    # bdd_features_base_dir="features" 與 strict markers
├── uv.lock
└── README.md
```

---

## 執行方式

### 方式一：從 Monorepo 根目錄直接執行（免 `cd`，推薦）
```bash
# 全套 6 個 BDD 場景
uv run --directory 04-bdd-pytest pytest

# 依 Gherkin Tag / 策略閘門篩選執行
uv run --directory 04-bdd-pytest pytest -m "smoke or p0"   # Gate 1（3 個場景）
uv run --directory 04-bdd-pytest pytest -m p1              # Gate 2（3 個場景）
uv run --directory 04-bdd-pytest pytest -m auth            # 僅跑認證場景
uv run --directory 04-bdd-pytest pytest -m cart            # 僅跑購物車與結帳場景
```

### 方式二：進入子專案目錄執行
```bash
cd 04-bdd-pytest
uv sync
uv run playwright install chromium
uv run pytest
```

---

## 下一步演進（Next Step）

完成 `01`～`04` 的純 UI 架構演進後，最後進入真正能撐起高頻 CI/CD 與企業級品質防護的終極多層架構：
👉 **[`05-enterprise-multilayer/`](../05-enterprise-multilayer/)** — 完整測試金字塔（Headless API `APIRequestContext`、Route-Mocked UI `page.route()`、精簡 E2E、Visual Regression、`pydantic-settings` 多環境組態與 `Faker` 動態資料工廠）！
