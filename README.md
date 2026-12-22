# Playwright Architecture Patterns (Python)

本專案是一個展示 **Playwright (Python) 自動化測試架構演進** 的 Monorepo，完整示範 5 種業界常見的測試框架設計模式——從極簡的 Feature-Based 測試腳本，一路演進至具備測試金字塔與多環境設定的企業級多層測試平台。

每個子專案皆採用 **Strategy A（依架構複雜度匹配對應的示範網站）**，並嚴格落實 **環境隔離**：各子專案擁有獨立的 `pyproject.toml` 與 `uv.lock`，彼此不共用虛擬環境與相依套件。

---

## 架構演進對比表

| 編號 | 架構模式 | 目標示範網站 | 核心設計重點 | 主要套件 | 適用場景 (When to Use) | 狀態 |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: |
| `01` | **Feature-Based**<br/>([01-feature-based](./01-feature-based/)) | [Playwright TodoMVC](https://demo.playwright.dev/todomvc) | 依功能分類測試、外部 JSON 測試資料、零過度設計 | `pytest`, `pytest-playwright` | 小型專案、POC 驗證、快速 Smoke Test、單人維護 | 🚧 Planned |
| `02` | **Classic POM + Fixtures**<br/>([02-classic-pom](./02-classic-pom/)) | [SauceDemo](https://www.saucedemo.com) | 標準 Page Object Model、可重用 UI Component、`conftest.py` 注入、`storage_state` 登入態復用 | `pytest`, `pytest-playwright` | 中型電商/SaaS 專案、多頁面共用元件、需加速登入流程 | 🚧 Planned |
| `03` | **Vertical Slice / DDD**<br/>([03-vertical-slice](./03-vertical-slice/)) | [OrangeHRM Demo](https://opensource-demo.orangehrmlive.com) | 依業務領域（Auth / PIM / Leave）高內聚封裝 Page、Test 與 Data，透過 `pytest_plugins` 載入共用 Fixture | `pytest`, `pytest-playwright` | 多團隊協作、大型模組化後台系統（ERP / HRM / CRM） | 🚧 Planned |
| `04` | **BDD (pytest-bdd)**<br/>([04-bdd-pytest](./04-bdd-pytest/)) | [SauceDemo](https://www.saucedemo.com) | Gherkin `.feature` 活文件（Living Documentation）、Step Definitions 與底層 POM 分離 | `pytest`, `pytest-playwright`, `pytest-bdd` | 需與 PM / QA / 非技術利害關係人對齊驗收標準（ATDD / BDD） | 🚧 Planned |
| `05` | **Enterprise Multi-Layer**<br/>([05-enterprise-multilayer](./05-enterprise-multilayer/)) | [Practice Software Testing](https://practicesoftwaretesting.com) & [REST API](https://api.practicesoftwaretesting.com) | 完整測試金字塔：API (`APIRequestContext`)、Mocked UI (`page.route`)、E2E、Visual Regression、多環境設定與 Faker 動態資料工廠 | `pytest`, `pytest-playwright`, `pydantic-settings`, `faker` | 企業級產品、高頻 CI/CD、需要前後端解耦測試與視覺回歸保護 | 🚧 Planned |

---

## Monorepo 目錄結構

```text
playwright-architecture-patterns/
├── .github/
│   └── workflows/               # 每個子專案獨立 CI workflow（使用 paths: 過濾觸發）
├── 01-feature-based/            # 極簡功能導向結構 (TodoMVC)
├── 02-classic-pom/              # 經典 POM + Fixtures + storage_state (SauceDemo)
├── 03-vertical-slice/           # 領域驅動垂直切片結構 (OrangeHRM)
├── 04-bdd-pytest/               # Gherkin BDD + POM (SauceDemo)
├── 05-enterprise-multilayer/    # 企業級多層測試平台 (Practice Software Testing)
├── .gitignore
└── README.md
```

---

## 工程規範與設計原則

1. **嚴格環境隔離（Strict Environment Isolation）**：
   - 根目錄**不建立**共用虛擬環境或 `pyproject.toml`。
   - 每個子專案皆為獨立 `uv` 專案（`Python >= 3.11`），擁有各自的 `pyproject.toml` 與 `uv.lock`。
2. **現代 Playwright 最佳實踐**：
   - 全面採用高韌性定位器：`get_by_role`、`get_by_label`、`get_by_placeholder`、`get_by_test_id`。
   - 全面採用 Web-First Assertions（`expect(...)`），嚴禁使用 `time.sleep()`。
3. **語言規範**：
   - 程式碼、識別字、日誌與錯誤訊息統一使用 **英文**。
   - 專案說明文件（`README.md`）統一使用 **繁體中文**。
4. **漸進式驗證流程**：
   - 嚴格依照 `Root -> 01 -> 02 -> 03 -> 04 -> 05` 順序逐一建置。
   - 每個子專案皆須執行 `uv sync` 與 `uv run pytest` 驗證全數通過，再推進至下一個階段。

---

## 環境前置條件與執行方式

### 前置需求
- Python `>= 3.11`（建議使用 `3.12` 以獲得最佳套件相容性）
- [uv](https://docs.astral.sh/uv/) 套件管理工具

### 執行任一子專案
請進入目標子專案目錄後，在該專案的獨立環境中同步相依套件、安裝瀏覽器並執行測試：

```bash
# 以 01-feature-based 為例（其他子專案將目錄名稱替換即可）
cd 01-feature-based

# 1. 建立該子專案獨立虛擬環境並安裝依賴
uv sync

# 2. 安裝 Playwright Chromium 瀏覽器（首次執行或跨環境時需要）
uv run playwright install chromium

# 3. 執行測試
uv run pytest

# （選用）開啟有頭模式觀察執行過程
uv run pytest --headed
```

> **關於 `05-enterprise-multilayer` 視覺回歸（Visual Regression）Baseline**：
> 首次於本機或新作業系統環境執行 `tests/visual/` 時，需先產生截圖基準（Baseline），後續比對才會以該基準圖驗證（實際參數與指令將於 Phase 5 實作完成後補充於此與子專案 README）。

---

## Commit 規範

本專案的漸進式提交遵循以下統一格式，方便檢視每個架構資料夾的演進歷程：

```text
<type>(<folder>) : <description>
```

- **常用 `<type>`**：
  - `add`：新增資料夾骨架、設定檔、Page Object、Fixture、測試案例或 CI Workflow
  - `docs`：撰寫或更新文件（如 `README.md`）
  - `fix`：修正測試不穩定、Locator 或設定錯誤
  - `refactor`：重構架構程式碼（不改變測試行為）
- **常用 `<folder>`**：`root`、`01-feature-based`、`02-classic-pom`、`03-vertical-slice`、`04-bdd-pytest`、`05-enterprise-multilayer`、`.github/workflows`

範例：
```text
add(01-feature-based) : scaffold uv project config and TodoMVC test data
add(02-classic-pom) : add SauceDemo page objects and storage_state auth fixtures
add(.github/workflows) : add path-filtered CI workflow for 01-feature-based
```

---

## 分階段 Commit 開發計畫（Incremental Commit Roadmap）

以下將整體建置拆分為 **28 筆原子 Commit（Phase 0 ~ Phase 6）**，確保每筆提交範圍聚焦、每個資料夾獨立追蹤，且每個子專案完成時皆通過本地測試驗證與 CI 設定。

### Phase 0: Monorepo Root & Skeleton
- [ ] **#01** `docs(root) : initialize root README with architecture overview and commit roadmap`
  - 檔案：`README.md`
- [ ] **#02** `add(root) : add root .gitignore for isolated python and playwright artifacts`
  - 檔案：`.gitignore`
- [ ] **#03** `add(01-feature-based) : initialize folder with placeholder README`
  - 檔案：`01-feature-based/README.md`
- [ ] **#04** `add(02-classic-pom) : initialize folder with placeholder README`
  - 檔案：`02-classic-pom/README.md`
- [ ] **#05** `add(03-vertical-slice) : initialize folder with placeholder README`
  - 檔案：`03-vertical-slice/README.md`
- [ ] **#06** `add(04-bdd-pytest) : initialize folder with placeholder README`
  - 檔案：`04-bdd-pytest/README.md`
- [ ] **#07** `add(05-enterprise-multilayer) : initialize folder with placeholder README`
  - 檔案：`05-enterprise-multilayer/README.md`

### Phase 1: `01-feature-based` — Playwright TodoMVC
- [ ] **#08** `add(01-feature-based) : scaffold uv project config and TodoMVC test data`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `pytest.ini`, `test_data/todos.json`
- [ ] **#09** `add(01-feature-based) : add smoke test and TodoMVC feature tests`
  - 檔案：`tests/test_smoke.py`, `tests/todo/test_add_delete.py`, `tests/todo/test_filter_complete.py`
  - 驗證：`uv sync && uv run pytest` 全數通過
- [ ] **#10** `add(.github/workflows) : add path-filtered CI workflow for 01-feature-based`
  - 檔案：`.github/workflows/01-feature-based.yml`

### Phase 2: `02-classic-pom` — SauceDemo
- [ ] **#11** `add(02-classic-pom) : scaffold uv project with base page, navbar component, and helpers`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `test_data/accounts.json`, `src/pages/base_page.py`, `src/components/navbar.py`, `src/utils/helpers.py`
- [ ] **#12** `add(02-classic-pom) : add SauceDemo page objects and storage_state auth fixtures`
  - 檔案：`src/pages/login_page.py`, `src/pages/inventory_page.py`, `src/pages/cart_page.py`, `tests/conftest.py`
- [ ] **#13** `add(02-classic-pom) : add parametrized login and checkout E2E tests`
  - 檔案：`tests/test_login.py`, `tests/test_checkout.py`
  - 驗證：`uv sync && uv run pytest` 全數通過
- [ ] **#14** `add(.github/workflows) : add path-filtered CI workflow for 02-classic-pom`
  - 檔案：`.github/workflows/02-classic-pom.yml`

### Phase 3: `03-vertical-slice` — OrangeHRM Demo
- [ ] **#15** `add(03-vertical-slice) : scaffold uv project with shared sidebar and auth fixtures`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `conftest.py`, `shared/components/sidebar.py`, `shared/fixtures/auth_fixtures.py`, `shared/utils/`
- [ ] **#16** `add(03-vertical-slice) : add auth domain slice (page, data, tests)`
  - 檔案：`modules/auth/__init__.py`, `modules/auth/auth_page.py`, `modules/auth/auth_data.py`, `modules/auth/test_auth.py`
- [ ] **#17** `add(03-vertical-slice) : add pim and leave domain slices`
  - 檔案：`modules/pim/*`, `modules/leave/*`
  - 驗證：`uv sync && uv run pytest` 全數通過
- [ ] **#18** `add(.github/workflows) : add path-filtered CI workflow for 03-vertical-slice`
  - 檔案：`.github/workflows/03-vertical-slice.yml`

### Phase 4: `04-bdd-pytest` — SauceDemo (pytest-bdd)
- [ ] **#19** `add(04-bdd-pytest) : scaffold uv project with Gherkin feature files`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `features/login.feature`, `features/shopping_cart.feature`
- [ ] **#20** `add(04-bdd-pytest) : add underlying POM pages and shared pytest-bdd hooks`
  - 檔案：`pages/__init__.py`, `pages/login_page.py`, `pages/cart_page.py`, `conftest.py`
- [ ] **#21** `add(04-bdd-pytest) : add login and shopping cart step definitions`
  - 檔案：`step_defs/test_login_steps.py`, `step_defs/test_cart_steps.py`
  - 驗證：`uv sync && uv run pytest` 全數通過
- [ ] **#22** `add(.github/workflows) : add path-filtered CI workflow for 04-bdd-pytest`
  - 檔案：`.github/workflows/04-bdd-pytest.yml`

### Phase 5: `05-enterprise-multilayer` — Practice Software Testing
- [ ] **#23** `add(05-enterprise-multilayer) : scaffold uv project with pydantic-settings and Faker data factory`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `config/settings.py`, `config/.env.example`, `config/.env.dev`, `test_data/user_factory.py`
- [ ] **#24** `add(05-enterprise-multilayer) : add core API clients, page objects, and layered fixtures`
  - 檔案：`core/api_clients/*`, `core/pages/home_page.py`, `core/components/*`, `core/fixtures/*`, `tests/conftest.py`
- [ ] **#25** `add(05-enterprise-multilayer) : add headless API tests and route-mocked UI tests`
  - 檔案：`tests/api/*`, `tests/ui/*`
- [ ] **#26** `add(05-enterprise-multilayer) : add E2E happy path and visual regression tests`
  - 檔案：`tests/e2e/*`, `tests/visual/*`
  - 驗證：`uv sync && uv run pytest` 全數通過
- [ ] **#27** `add(.github/workflows) : add path-filtered CI workflow for 05-enterprise-multilayer`
  - 檔案：`.github/workflows/05-enterprise-multilayer.yml`

### Phase 6: Final Polish
- [ ] **#28** `docs(root) : finalize README progress checklist and visual regression notes`
  - 檔案：`README.md`
