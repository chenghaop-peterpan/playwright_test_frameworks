# Playwright Architecture Patterns (Python)

本專案同時承載兩大核心定位：
1. **Playwright (Python) 自動化測試架構演進參考**：完整示範 5 種業界常見的測試框架設計模式——從極簡的 Feature-Based 測試腳本，一路演進至具備測試金字塔與多環境設定的企業級多層測試平台。
2. **AI QA 0 → 1 快速部署引擎的「架構模板庫與實戰考場」**：為「小團隊 + AI Agent 員工」提供統一的測試策略、執行護欄與可選架構模板（`01` ~ `05`），目標是在面對任意未知待測系統（SUT）時，能於**數小時內完成從 0 → 1 的自動化測試系統建置與部署**。

每個子專案皆採用 **Strategy A（依架構複雜度匹配對應的示範網站）**，並嚴格落實 **環境隔離**：各子專案擁有獨立的 `pyproject.toml` 與 `uv.lock`，彼此不共用虛擬環境與相依套件。

---

## AI QA 0 → 1 快速部署引擎總覽

針對未知 SUT 的快速測試導入，本專案將「**探勘（怎麼摸清系統）**」與「**測試策略（怎麼設計長期防線）**」解耦，並以本 Monorepo 的 `01` ~ `05` 作為可選架構模板庫：

```mermaid
flowchart LR
    PA["Phase A：快速偵察 (15m)<br/>識別 SUT 類型<br/>挑選探勘劇本"] --> PB["Phase B：安全走迷宮 (30~60m)<br/>Read-Only 優先、有界探索<br/>產出標準 sut-map.md"]
    PB --> PC["Phase C：策略選型＋Human Gate (15m)<br/>選模板 (01/02/03/05)＋拍板 Test Matrix"]
    PC --> PD["Phase D：一鍵佈署＋批次產測 (1~2h)<br/>依 AGENTS.md 寫碼＋自跑 pytest 至全綠"]
```

### 規劃中的 3 顆可組裝 Agent Skills（Phase 8 Blueprint）

| Skill 名稱 | 定位 | 標準輸入 | 標準產出 |
| :--- | :--- | :--- | :--- |
| **`sut-explorer`** | 安全走迷宮探勘器 | SUT URL（＋選填帳號／Repo 路徑） | `sut-map.md`（頁面路由、已驗證 Locator、API 與風險點） |
| **`test-strategy-planner`** | 策略與架構決策器 | `sut-map.md`＋團隊規模（Solo / 小團隊+Agent） | 推薦架構模板（`01`/`02`/`03`/`05`）與待審 `test-matrix` |
| **`playwright-bootstrapper`** | 0 → 1 佈署與批次產測器 | 核准後的 `test-matrix`＋選定架構模板 | 獨立 `uv` 專案骨架、CI Workflow 與全綠 `pytest` 測試套件 |

> 👉 完整測試策略規格、工作流、AI 護欄與規劃紀錄，請參閱（採單一真理來源 SSOT 分工）：
> - [**docs/specs/test-strategy-spec.md**](./docs/specs/test-strategy-spec.md)（**SSOT 正式測試策略規格書**：測試範圍契約、測試類型矩陣、Entry/Exit Criteria、資料策略與 Flaky SLA）
> - [**docs/test-strategy-and-ai-workflow.md**](./docs/test-strategy-and-ai-workflow.md)（0 → 1 工作流標準與小團隊＋Agent 協作治理）
> - [**AGENTS.md**](./AGENTS.md)（給 AI Agent 員工的硬性執行護欄）
> - [**qa-onboarding-agent/**](./qa-onboarding-agent/)（Autonomous QA Onboarding Agent 規格與雙模式 YAML 路由骨架）
> - [**docs/plan/2027-01-01-autonomous-qa-onboarding-agent-spec.md**](./docs/plan/2027-01-01-autonomous-qa-onboarding-agent-spec.md)（Autonomous QA Onboarding Agent 規格書與開源生態差異化定位）
> - [**docs/plan/2027-01-01-ai-qa-0-to-1-bootstrap-plan.md**](./docs/plan/2027-01-01-ai-qa-0-to-1-bootstrap-plan.md)（架構規劃會議決策紀錄）

---

## 架構演進對比表

| 編號 | 架構模式 | 目標示範網站 | 核心設計重點 | 主要套件 | 適用場景 (When to Use) | 狀態 |
| :-: | :--- | :--- | :--- | :--- | :--- | :-: |
| `01` | **Feature-Based**<br/>([01-feature-based](./01-feature-based/)) | [Playwright TodoMVC](https://demo.playwright.dev/todomvc) | 依功能分類測試、外部 JSON 測試資料、`sut-map.md` 探勘範本、零過度設計 | `pytest`, `pytest-playwright` | 小型專案、POC 驗證、快速 Smoke Test、單人維護 | ✅ Completed |
| `02` | **Classic POM + Fixtures**<br/>([02-classic-pom](./02-classic-pom/)) | [SauceDemo](https://www.saucedemo.com) | 標準 Page Object Model、可重用 UI Component、`conftest.py` 注入、`storage_state` 登入態復用 | `pytest`, `pytest-playwright` | 中型電商/SaaS 專案、多頁面共用元件、需加速登入流程 | ✅ Completed |
| `03` | **Vertical Slice / DDD**<br/>([03-vertical-slice](./03-vertical-slice/)) | [OrangeHRM Demo](https://opensource-demo.orangehrmlive.com) | 依業務領域（Auth / PIM / Leave）高內聚封裝 Page、Test 與 Data，透過 `pytest_plugins` 載入共用 Fixture | `pytest`, `pytest-playwright` | 多團隊協作、小團隊＋多 Agent 並行、大型模組化後台系統（ERP / HRM / CRM） | ✅ Completed |
| `04` | **BDD (pytest-bdd)**<br/>([04-bdd-pytest](./04-bdd-pytest/)) | [SauceDemo](https://www.saucedemo.com) | Gherkin `.feature` 活文件（Living Documentation）、Step Definitions 與底層 POM 分離 | `pytest`, `pytest-playwright`, `pytest-bdd` | 需與 PM / QA / 非技術利害關係人對齊驗收標準（ATDD / BDD） | ✅ Completed |
| `05` | **Enterprise Multi-Layer**<br/>([05-enterprise-multilayer](./05-enterprise-multilayer/)) | [Practice Software Testing](https://practicesoftwaretesting.com) & [REST API](https://api.practicesoftwaretesting.com) | 完整測試金字塔：API (`APIRequestContext`)、Mocked UI (`page.route`)、E2E、Visual Regression、多環境設定與 Faker 動態資料工廠 | `pytest`, `pytest-playwright`, `pydantic-settings`, `faker`, `pillow` | 企業級產品、高頻 CI/CD、需要前後端解耦測試與視覺回歸保護 | ✅ Completed |

---

## 測試策略與架構選型決策圖（Strategy-First Decision Tree）

遵循「**測試策略 ＞ 框架架構 ＞ 工具語法**」原則：團隊準備啟動 Playwright 自動化測試時，應先依 SUT 探勘訊號決定 **Test Strategy Profile**，再對應選出最合適的架構模板，最後統一套用三層執行閘門（避免過早過度設計，也避免規則與實作脫鉤）：

```mermaid
flowchart TD
    Start["開始：完成 SUT 快速探勘（sut-map.md / discovery_signals.json）"] --> Q0{"是否遇到 CAPTCHA / 反爬牆，或無登入態之 Auth Wall？"}
    Q0 -- "是（80/20 防呆降級）" --> S0["策略：public-smoke-only（或主動暫停回報）<br/>架構：01-feature-based｜僅測公開頁 Smoke"]
    Q0 -- "否" --> Q1{"是否僅為小型專案、免登入 SPA 或快速 POC（頁面 ≤ 3）？"}
    Q1 -- "是" --> A1["策略：poc-light（Smoke + 1~2 條 Essential）<br/>架構：01-feature-based（極簡功能導向）"]
    Q1 -- "否" --> Q2{"是否需要讓 PM / 非技術人員直接閱讀或簽核驗收規格？"}
    Q2 -- "是" --> A4["策略：bdd-living-spec（Gherkin 活文件 + POM）<br/>架構：04-bdd-pytest（Gherkin BDD + POM）"]
    Q2 -- "否" --> Q3{"是否為 API 密集（≥ 5 端點）或需測試金字塔（API / Mock / E2E / Visual）？"}
    Q3 -- "是" --> A5["策略：api-plus-e2e（邏輯下沉 API / Mock，E2E 只保主線）<br/>架構：05-enterprise-multilayer（企業級多層平台）"]
    Q3 -- "否" --> Q4{"是否為多團隊／小團隊＋多 Agent 並行之多模組後台（模組 ≥ 4）？"}
    Q4 -- "是" --> A3["策略：modular-vertical-slice（人管 shared/、Agent 管 Slice）<br/>架構：03-vertical-slice（領域驅動垂直切片）"]
    Q4 -- "否" --> A2["策略：saas-core-e2e（POM + storage_state + 2~3 Essential）<br/>架構：02-classic-pom（經典 POM + Fixtures）"]

    S0 & A1 & A2 & A3 & A4 & A5 --> Gate["統一套用三層執行閘門與護欄（AGENTS.md）<br/>Gate 1: smoke/p0 (PR) ｜ Gate 2: p1 (main) ｜ Gate 3: p2/regression (排程)"]
```

---

## 為什麼需要演進？5 大架構痛點與優缺點解析

自動化測試架構沒有「唯一最佳解」，只有**當下最適合團隊與系統複雜度的解**。以下整理各階段的演進動機與取捨：

### 01. Feature-Based Structure（極簡起步）
- **解決的問題**：快速建立第一批端對端防護網，10 分鐘內即可上線執行。
- **優點**：目錄直覺、學習曲線近乎零、無多餘抽象層。
- **演進痛點（何時該升級）**：當相同頁面的 Locator 散落在 10+ 個測試檔中，只要前端改一個按鈕文案或結構，就必須全域搜尋修改；且每個測試重複執行登入流程導致執行時間大幅膨脹。

### 02. Classic POM + Fixtures（業界黃金基準）
- **解決的問題**：透過 Page Object 與共用 Component（如 `navbar.py`）集中管理頁面定位器與操作邏輯，並藉由 `storage_state` 重用登入狀態大幅縮短測試耗時。
- **優點**：維護成本低、語意清晰、透過 `conftest.py` 注入 Page Object 讓測試案例專注於業務斷言。
- **演進痛點（何時該升級）**：當系統擴大到數十個業務模組、多個團隊同時開發時，所有 Page Object 擠在單一 `pages/` 目錄、所有測試擠在單一 `tests/` 目錄，容易產生命名衝突與頻繁的 Git Merge 衝突。

### 03. Vertical Slice / Domain-Driven（多團隊擴展）
- **解決的問題**：打破水平分層（`pages/`、`tests/`、`data/`），改以業務領域（`auth/`、`pim/`、`leave/`）垂直切分，每個領域自給自足，僅將真正跨模組的元件與 Fixture 抽離至 `shared/` 並透過 `pytest_plugins` 載入。
- **優點**：高內聚、低耦合；不同團隊可各自負責專屬資料夾（甚至搭配 `CODEOWNERS`），刪除或重構單一業務模組時影響範圍極度明確。
- **取捨**：初期規範成本較高，需要明確界定「何時該放 `shared/`、何時該留在模組內」，避免 `shared/` 淪為新的大雜燴。

### 04. BDD Behavior-Driven Development（跨職能協作）
- **解決的問題**：當測試案例同時承擔「規格溝通文件（Living Documentation）」角色時，純 Python 程式碼對 PM / BA / 領域專家不友善。
- **優點**：以 `Given / When / Then` 描述系統行為，底層仍複用 POM 保持程式碼整潔，讓規格與自動化測試永遠同步。
- **取捨**：額外多了一層 `.feature` 與 Step Definitions 的維護與膠水程式碼成本；若團隊內部沒有非技術人員閱讀 `.feature`，導入 BDD 反而會增加開發負擔。

### 05. Enterprise Multi-Layer Platform（完整測試金字塔）
- **解決的問題**：純 E2E UI 測試速度慢、易受後端不穩定或測試資料污染影響，且難以驗證邊界錯誤狀態（如 500 Internal Server Error、空狀態）與視覺跑版。
- **優點**：
  - **API 層（`APIRequestContext`）**：毫秒級驗證合約與後端狀態。
  - **Mocked UI 層（`page.route()`）**：免依賴後端即可穩定測試錯誤處理與極端 UI 狀態。
  - **E2E 層**：只保留核心關鍵路徑（Happy Path），兼顧信心與速度。
  - **Visual 層**：捕捉 CSS 跑版與視覺回歸。
  - **基礎設施**：導入 `pydantic-settings` 強型別環境組態與 `Faker` 動態資料工廠。
- **取捨**：架構複雜度最高，適合中大型團隊與高頻部署的成熟產品。

---

## Monorepo 目錄結構

```text
playwright-architecture-patterns/
├── .github/
│   └── workflows/               # 每個子專案獨立 CI workflow（使用 paths: 過濾觸發）
├── docs/
│   ├── plan/                    # 架構演進與系統規劃會議決策紀錄
│   ├── specs/
│   │   └── test-strategy-spec.md        # SSOT 正式測試策略規格書（範圍、矩陣、Entry/Exit、Flaky SLA）
│   ├── logging-best-practices.md        # 跨專案日誌與可觀測性指南
│   └── test-strategy-and-ai-workflow.md # 測試策略與 AI QA 0 → 1 快速部署工作流
├── 01-feature-based/            # 極簡功能導向結構 + sut-map.md 範本 (TodoMVC)
├── 02-classic-pom/              # 經典 POM + Fixtures + storage_state (SauceDemo)
├── 03-vertical-slice/           # 領域驅動垂直切片結構，小團隊 + Agent 並行王牌 (OrangeHRM)
├── 04-bdd-pytest/               # Gherkin BDD + POM (SauceDemo)
├── 05-enterprise-multilayer/    # 企業級多層測試平台 (Practice Software Testing)
├── qa-onboarding-agent/         # Autonomous QA Onboarding Agent POC（0→1 探勘、路由、黃金範本與 Skill）
├── AGENTS.md                    # 給 AI Agent 員工的硬性執行護欄
├── Dockerfile                   # 參數化 Playwright + uv 隔離映像（依 ARG PROJECT_DIR 建置）
├── docker-compose.yml           # 01 ~ 05 獨立容器服務（含 ipc: host / shm_size / Volume 掛載）
├── .dockerignore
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

## Monorepo CI/CD 策略

本專案針對 5 個子專案規劃各自獨立的 GitHub Actions Workflow（`.github/workflows/01-*.yml` ~ `05-*.yml`），遵循以下原則：
- **路徑過濾（`paths:` Filtering）**：僅當對應子專案目錄（或該 workflow 本身）發生變更時才觸發，避免修改 `01-feature-based` 卻重跑 `05-enterprise-multilayer`。
- **獨立環境與快取**：每個 workflow 以 `working-directory` 進入各自子專案執行 `uv sync --frozen`，並針對各自的 `uv.lock` 快取套件。
- **失敗診斷產物**：測試失敗時自動上傳 Playwright Trace / 截圖作為 Artifacts，方便事後透過 Trace Viewer 除錯。

---

## Docker 容器化部署與執行指南（Completed ✅）

為了讓 `01` ~ `05` 五套測試架構在任何作業系統與 CI/CD 環境下都能擁有一致的執行結果，本專案已透過參數化 [`Dockerfile`](./Dockerfile)（基於官方 `mcr.microsoft.com/playwright/python:v1.66.1-noble` + `uv sync --frozen`）與 [`docker-compose.yml`](./docker-compose.yml) 完成完全隔離的容器化執行：

- **核心價值**：
  - **跨平台視覺回歸一致性**：統一在 Linux 容器內執行，消除 Windows / macOS / Linux 字體渲染差異，確保 `05-enterprise-multilayer` 的截圖比對（Visual Regression）在本機 Docker 與 GitHub Actions CI 100% 一致。
  - **零系統依賴摩擦**：基底映像已預載 Playwright `1.66.1` 與所有瀏覽器／Linux 相依函式庫，與各子專案 `uv.lock` 完全對齊。
  - **嚴格環境隔離**：透過 `ARG PROJECT_DIR` 為 `01` ~ `05` 建立各自獨立的 Image 與 `.venv`，搭配 `ipc: host`、`shm_size: "2gb"`、`init: true` 防止 Chromium 記憶體崩潰，並掛載各子專案 `test-results/`（以及 `05` 的 `tests/visual/baselines/`）至本機。

### 常用 Docker Compose 執行指令
```bash
# 獨立執行任一架構的全套容器化測試（支援直接附加任何 pytest 參數）
docker compose run --rm 01-feature-based
docker compose run --rm 02-classic-pom -m "smoke or p0"
docker compose run --rm 03-vertical-slice -m pim
docker compose run --rm 04-bdd-pytest
docker compose run --rm 05-enterprise-multilayer

# 於 Linux 容器內更新並驗證 05 視覺回歸基準圖（直接寫回本機 baselines/）
docker compose run --rm 05-enterprise-multilayer -m visual --update-snapshots
docker compose run --rm 05-enterprise-multilayer -m visual
```

---

## 環境前置條件與常用執行速查

### 前置需求
- Python `>= 3.11`（建議透過 `.python-version` 使用 `3.12` 以獲得最佳套件相容性）
- [uv](https://docs.astral.sh/uv/) 套件管理工具

### 基本執行流程
由於各子專案嚴格隔離（獨立 `.venv` 與 `pyproject.toml` / `pytest.ini`），請透過以下**兩種正確路徑方式**擇一執行（**切勿**在根目錄直接跑裸 `pytest 02-classic-pom/tests`，否則會因漏載子專案設定檔而發生 `ModuleNotFoundError: No module named 'src'` 或遺失 `--base-url`）：

```bash
# 方式一：先進入目標子專案目錄（以 02-classic-pom 為例，其他子專案替換目錄名即可）
cd 02-classic-pom

# 1. 建立該子專案獨立虛擬環境並安裝依賴
uv sync

# 2. 安裝 Playwright Chromium 瀏覽器（首次執行或跨環境時需要）
uv run playwright install chromium

# 3. 執行該子專案全部測試
uv run pytest
```

```bash
# 方式二：留在 Monorepo 根目錄直接指定子專案執行（推薦快捷指令）
uv run --directory 01-feature-based pytest
uv run --directory 02-classic-pom pytest
uv run --directory 02-classic-pom pytest -m "smoke or p0"
```

### 常用 `pytest-playwright` 除錯與篩選指令

```bash
# 開啟瀏覽器視窗並放慢操作（方便觀察流程）
uv run pytest --headed --slowmo 300

# 失敗時保留 Playwright Trace（事後可用 playwright show-trace 檢視）
uv run pytest --tracing=retain-on-failure

# 切換瀏覽器引擎（chromium / firefox / webkit）
uv run pytest --browser firefox

# 只執行特定測試檔案或關鍵字
uv run pytest tests/test_smoke.py
uv run pytest -k "login"
```

### Pytest Marker 標籤管理與測試篩選（`01` ~ `05` 通用）

所有子專案皆透過 Pytest Marker 進行跨資料夾的測試分組，完整運作靠 **3 步驟串連**：

1. **註冊標籤名稱**（搭配 `--strict-markers` 防止拼字錯誤）：
   - `01-feature-based` 使用 `pytest.ini`：
     ```ini
     [pytest]
     markers =
         smoke: Quick sanity checks verifying application availability
         todo: Core TodoMVC functional feature tests
     ```
   - `02-classic-pom` ~ `05-enterprise-multilayer` 使用 `pyproject.toml`：
     ```toml
     [tool.pytest.ini_options]
     markers = [
         "smoke: Quick sanity checks verifying application availability",
         "regression: Full regression test suite",
     ]
     ```
2. **在測試函式上方貼標籤**（可同時貼多個標籤）：
   ```python
   @pytest.mark.smoke
   @pytest.mark.todo
   def test_example(page: Page) -> None:
       ...
   ```
3. **執行時使用 `-m` 觸發（支援 `and` / `or` / `not` 布林邏輯）**：
   ```bash
   uv run pytest -m smoke               # 只跑 smoke 標籤測試
   uv run pytest -m todo                # 只跑 todo 標籤測試
   uv run pytest -m "smoke or todo"     # 符合任一標籤即執行
   uv run pytest -m "not smoke"         # 排除 smoke，執行其餘全部
   uv run pytest --markers              # 查詢目前專案已註冊的所有標籤
   ```

#### 3 種常見測試觸發方式對照

| 觸發方式 | 指令範例 | 比對依據 |
| :--- | :--- | :--- |
| **`-m`（標籤）** | `uv run pytest -m todo` | 精準比對 `@pytest.mark.todo`（**可跨資料夾分組**） |
| **`-k`（關鍵字）** | `uv run pytest -k "delete"` | 模糊比對檔名、資料夾名或函式名稱包含該字串 |
| **路徑** | `uv run pytest tests/todo/` | 單純執行指定資料夾或檔案內的全部測試 |

> **關於 `05-enterprise-multilayer` 視覺回歸（Visual Regression）Baseline**：
> 首次於本機或新作業系統／Docker 環境執行 `tests/visual/` 時，請執行 `uv run --directory 05-enterprise-multilayer pytest -m visual --update-snapshots` 產生基準圖（Baseline），後續直接執行 `uv run --directory 05-enterprise-multilayer pytest -m visual` 即會自動比對像素差異並於失敗時輸出 `-diff.png`。

---

## 日誌與可觀測性設計策略（Logging & Observability）

Playwright 本身已透過 Trace、截圖與錄影自動記錄 UI 操作細節，因此本專案遵循**「四層可觀測性分工」**——不為單一 `click()` 手寫 `print()`，而是依架構階段漸進導入高價值日誌：

| 層級 | 機制 | 記錄內容 | 導入階段 |
| :-: | :--- | :--- | :-: |
| **1** | Playwright Trace / 截圖 / 錄影 | 所有 UI 動作時間軸、DOM 快照、Network、Console | `01` ~ `05` |
| **2** | 引擎除錯環境變數（`DEBUG=pw:api`、`PWDEBUG=1`） | Playwright 底層 API 呼叫與視覺化逐步除錯 | 本機排查用 |
| **3** | 瀏覽器事件監聽（`pageerror`、`console`、`requestfailed`、`5xx`） | 前端隱藏 JS 例外與後端錯誤（自動清洗 URL Query 避免漏 Token） | `02` ~ `05` |
| **4** | Python 標準 `logging` + Pytest 擷取 | 環境資訊、Faker 動態資料 ID、無頭 API 請求/狀態碼/耗時 | `02` ~ `05` |

👉 完整設定範本（`pyproject.toml` / `pytest.ini`、`conftest.py` 瀏覽器監聽、資安機密紅線、`pytest-xdist` 平行執行避坑與 Do's & Don'ts），請見專章文件：[**docs/logging-best-practices.md**](./docs/logging-best-practices.md)。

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
- **常用 `<folder>`**：`root`、`01-feature-based`、`02-classic-pom`、`03-vertical-slice`、`04-bdd-pytest`、`05-enterprise-multilayer`、`qa-onboarding-agent`、`.github/workflows`

範例：
```text
add(01-feature-based) : scaffold uv project config and TodoMVC test data
add(02-classic-pom) : add SauceDemo page objects and storage_state auth fixtures
add(.github/workflows) : add path-filtered CI workflow for 01-feature-based
```

---

## 分階段 Commit 開發計畫（Incremental Commit Roadmap）

以下採 **「先完善 `01`～`05` 測試框架（過程中同步補齊 Test Strategy 與黃金範本）→ Docker 容器化 → 最後串接完整 CUJ（Start → End）自動化導入引擎」** 的三段實作順序，確保每一階策略皆來自真實踩坑經驗、且最後串接 CUJ 時 5 套黃金範本全部就緒：

```mermaid
flowchart LR
    S1["1. 先完善 01 ~ 05 測試框架<br/>(Phase 1 ~ 5)<br/>每階同步補齊 Test Strategy"] --> S2["2. 容器化與總整理<br/>(Phase 6 ~ 7)<br/>確保跨平台一致執行"]
    S2 --> S3["3. 串接完整 CUJ：Start → End<br/>(Phase 8：qa-onboarding-agent)<br/>Stage 0 → 1 → 2(HITL) → 3 → 4 端對端驗收"]
```

### Phase 0: Monorepo Root & Skeleton
- [x] **#01** `docs(root) : initialize root README with architecture overview and commit roadmap`
  - 檔案：`README.md`
- [x] **#02** `add(root) : add root .gitignore for isolated python and playwright artifacts`
  - 檔案：`.gitignore`
- [x] **#03** `add(01-feature-based) : initialize folder with placeholder README`
  - 檔案：`01-feature-based/README.md`
- [x] **#04** `add(02-classic-pom) : initialize folder with placeholder README`
  - 檔案：`02-classic-pom/README.md`
- [x] **#05** `add(03-vertical-slice) : initialize folder with placeholder README`
  - 檔案：`03-vertical-slice/README.md`
- [x] **#06** `add(04-bdd-pytest) : initialize folder with placeholder README`
  - 檔案：`04-bdd-pytest/README.md`
- [x] **#07** `add(05-enterprise-multilayer) : initialize folder with placeholder README`
  - 檔案：`05-enterprise-multilayer/README.md`
- [x] **#08** `docs(root) : enrich root README with architecture decision guide and update Phase 0 status`
  - 檔案：`README.md`
- [x] **#09** `docs(root) : add Docker containerization strategy and roadmap checklist`
  - 檔案：`README.md`

### Phase 1: `01-feature-based` — Playwright TodoMVC（含 0 → 1 最小閉環驗證）
- [x] **#10** `add(01-feature-based) : scaffold uv project config and TodoMVC test data`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `pytest.ini`, `test_data/todos.json`
- [x] **#11** `add(01-feature-based) : add smoke test and TodoMVC feature tests`
  - 檔案：`tests/test_smoke.py`, `tests/test_open_todomvc.py`, `tests/todo/test_add_delete.py`, `tests/todo/test_filter_complete.py`, `sut-map.md`
  - 驗證：`uv sync && uv run pytest` 全數通過（含 `smoke/p0`、`p1`、`p2`、`regression` 三層閘門驗證）
- [x] **#12** `add(.github/workflows) : add path-filtered CI workflow for 01-feature-based`
  - 檔案：`.github/workflows/01-feature-based.yml`

### Phase 1.5: AI QA Governance & Onboarding Specs（Docs-First 奠基）
- [x] **#12a** `docs(root) : add AI QA 0-to-1 test strategy, AGENTS guardrails, and architecture plan`
  - 檔案：`AGENTS.md`, `docs/test-strategy-and-ai-workflow.md`, `docs/plan/2027-01-01-ai-qa-0-to-1-bootstrap-plan.md`, `README.md`
- [x] **#12b** `docs(root) : add Autonomous QA Onboarding Agent spec with open-source comparison and roadmap sync`
  - 檔案：`docs/plan/2027-01-01-autonomous-qa-onboarding-agent-spec.md`, `.gitignore`, `README.md`, `docs/plan/2027-01-01-ai-qa-0-to-1-bootstrap-plan.md`
- [x] **#12c** `add(qa-onboarding-agent) : scaffold strategy spec, model/strategy YAML routing configs, and golden templates`
  - 檔案：`qa-onboarding-agent/README.md`, `pyproject.toml`, `.python-version`, `specs/strategy_spec.md`, `specs/model_routing.yaml`, `specs/strategy_routing.yaml`, `specs/templates/*`

### Phase 2: `02-classic-pom` — SauceDemo
- [x] **#13** `add(02-classic-pom) : scaffold uv project with sut-map, base page, navbar component, and helpers`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `sut-map.md`, `test_data/accounts.json`, `src/pages/base_page.py`, `src/components/navbar.py`, `src/utils/helpers.py`
- [x] **#14** `add(02-classic-pom) : add SauceDemo page objects and storage_state auth fixtures`
  - 檔案：`src/pages/login_page.py`, `src/pages/inventory_page.py`, `src/pages/cart_page.py`, `tests/conftest.py`
- [x] **#15** `add(02-classic-pom) : add parametrized login and checkout E2E tests`
  - 檔案：`tests/test_login.py`, `tests/test_checkout.py`, `README.md`
  - 驗證：`uv sync && uv run pytest` 全數通過（9 passed）；同步補齊 `docs/test-strategy-and-ai-workflow.md`（登入態復用、SPA 404 Fallback 與 `data-test` 實戰策略）並校準 `tier2_pom_auth.py`
- [x] **#16** `add(.github/workflows) : add path-filtered CI workflow for 02-classic-pom`
  - 檔案：`.github/workflows/02-classic-pom.yml`

### Phase 3: `03-vertical-slice` — OrangeHRM Demo
- [x] **#17** `add(03-vertical-slice) : scaffold uv project with shared sidebar and auth fixtures`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `sut-map.md`, `conftest.py`, `shared/components/sidebar.py`, `shared/fixtures/auth_fixtures.py`, `shared/utils/`
- [x] **#18** `add(03-vertical-slice) : add auth domain slice (page, data, tests)`
  - 檔案：`modules/auth/__init__.py`, `modules/auth/auth_page.py`, `modules/auth/auth_data.py`, `modules/auth/test_auth.py`
- [x] **#19** `add(03-vertical-slice) : add pim and leave domain slices`
  - 檔案：`modules/pim/*`, `modules/leave/*`, `README.md`
  - 驗證：`uv run --directory 03-vertical-slice pytest` 全數通過（9 passed）；同步補齊 `docs/test-strategy-and-ai-workflow.md`（多模組垂直切片、共享 DB 抗污染與慢速 SPA 實戰策略）
- [x] **#20** `add(.github/workflows) : add path-filtered CI workflow for 03-vertical-slice`
  - 檔案：`.github/workflows/03-vertical-slice.yml`

### Phase 4: `04-bdd-pytest` — SauceDemo (pytest-bdd)
- [x] **#21** `add(04-bdd-pytest) : scaffold uv project with Gherkin feature files`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `features/login.feature`, `features/shopping_cart.feature`
- [x] **#22** `add(04-bdd-pytest) : add underlying POM pages and shared pytest-bdd hooks`
  - 檔案：`pages/__init__.py`, `pages/login_page.py`, `pages/cart_page.py`, `conftest.py`
- [x] **#23** `add(04-bdd-pytest) : add login and shopping cart step definitions`
  - 檔案：`step_defs/test_login_steps.py`, `step_defs/test_cart_steps.py`, `README.md`
  - 驗證：`uv run --directory 04-bdd-pytest pytest` 全數通過（6 passed）；同步補齊 `docs/test-strategy-and-ai-workflow.md`（BDD 導入取捨、Gherkin Tag 整合與薄層 Step Definitions 策略）
- [x] **#24** `add(.github/workflows) : add path-filtered CI workflow for 04-bdd-pytest`
  - 檔案：`.github/workflows/04-bdd-pytest.yml`

### Phase 5: `05-enterprise-multilayer` — Practice Software Testing
- [x] **#25** `add(05-enterprise-multilayer) : scaffold uv project with pydantic-settings and Faker data factory`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `sut-map.md`, `config/settings.py`, `config/.env.example`, `config/.env.dev`, `test_data/user_factory.py`
- [x] **#26** `add(05-enterprise-multilayer) : add core API clients, page objects, and layered fixtures`
  - 檔案：`core/api_clients/*`, `core/pages/home_page.py`, `core/components/*`, `core/fixtures/*`, `core/utils/visual_diff.py`, `tests/conftest.py`
- [x] **#27** `add(05-enterprise-multilayer) : add headless API tests and route-mocked UI tests`
  - 檔案：`tests/api/*`, `tests/ui/*`
- [x] **#28** `add(05-enterprise-multilayer) : add E2E happy path and visual regression tests`
  - 檔案：`tests/e2e/*`, `tests/visual/*`, `README.md`
  - 驗證：`uv run --directory 05-enterprise-multilayer pytest` 全數通過（9 passed）；同步定稿 `docs/test-strategy-and-ai-workflow.md`（完整測試金字塔實戰策略）
- [x] **#29** `add(.github/workflows) : add path-filtered CI workflow for 05-enterprise-multilayer`
  - 檔案：`.github/workflows/05-enterprise-multilayer.yml`

### Phase 6: Docker Containerization（容器化部署與跨平台一致性）
- [x] **#30** `add(root) : add .dockerignore and parameterized Playwright + uv Dockerfile`
  - 檔案：`.dockerignore`, `Dockerfile`（基於 `mcr.microsoft.com/playwright/python:v1.66.1-noble` + `uv sync --frozen`，依 `ARG PROJECT_DIR` 獨立建置）
- [x] **#31** `add(root) : add docker-compose.yml with isolated services for 01 to 05`
  - 檔案：`docker-compose.yml`（含 `ipc: host`、`shm_size: "2gb"`、`init: true` 與 `test-results/` Volume 掛載）
  - 驗證：`docker compose run --rm <service>` 已實測通過（`01`、`02`、`03`、`04`、`05`）
- [x] **#32** `add(05-enterprise-multilayer) : verify Linux Docker visual regression baselines`
  - 檔案：`05-enterprise-multilayer/tests/visual/baselines/storefront_header.png`（於 Linux 容器內產生並跑通全套 9 passed in 16.60s）
- [x] **#33** `add(.github/workflows) : add Dockerized Playwright execution CI check`
  - 檔案：`.github/workflows/docker-verify.yml`（驗證 Docker Image 建置與容器內測試）

### Phase 7: Final Polish
- [x] **#34** `docs(root) : finalize README progress checklist, Docker usage, and visual regression notes`
  - 檔案：`README.md`, `05-enterprise-multilayer/README.md`, `.github/workflows/05-enterprise-multilayer.yml`

### Phase 8: `qa-onboarding-agent` — 完整 CUJ（Start → End）自動化導入落地 👉 **Next Up**
> 待 `01`～`05` 五套黃金範本與測試策略全數完善後執行，直接串通 **Start（Target URL）→ Stage 0 → Stage 1 → Stage 2（HITL）→ Stage 3 → Stage 4 → End（CI-Ready 交付）** 完整 CUJ，無需臨時降級未建置範本：
- [ ] **#35** `add(qa-onboarding-agent) : build Stage 0-1 tools/explorer.py (aria_snapshot + bounded BFS + CAPTCHA/auth guard) and unit tests`
- [ ] **#36** `add(qa-onboarding-agent) : build Stage 2 tools/router.py (YAML model/strategy routing across full 01-05 blueprints) and unit tests`
- [ ] **#37** `add(qa-onboarding-agent) : add skills/qa-onboarding/SKILL.md orchestrating Start-to-End CUJ (Stage 0 to Stage 4 with HITL and self-healing)`
- [ ] **#38** `docs(qa-onboarding-agent) : run Start-to-End CUJ benchmark across TodoMVC, SauceDemo, OrangeHRM, and Practice Software Testing`
