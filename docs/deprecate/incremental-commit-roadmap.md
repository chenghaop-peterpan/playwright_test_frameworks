> [!NOTE]
> **已封存（Archived）**：本文件原位於根目錄 `README.md`，記錄本專案 Phase 0 ~ Phase 8 共 38 個漸進式開發里程碑。所有階段已全部實作並驗證完成，現行使用指南請參閱根目錄 [`README.md`](../../README.md)。

# 分階段 Commit 開發計畫（Incremental Commit Roadmap — Historical Archive）

本專案開發期間採 **「先完善 `01`～`05` 測試框架（過程中同步補齊 Test Strategy 與黃金範本）→ Docker 容器化 → 最後串接完整 CUJ（Start → End）自動化導入引擎」** 的三段實作順序，確保每一階策略皆來自真實踩坑經驗、且最後串接 CUJ 時 5 套黃金範本全部就緒：

```mermaid
flowchart LR
    S1["1. 先完善 01 ~ 05 測試框架<br/>(Phase 1 ~ 5)<br/>每階同步補齊 Test Strategy"] --> S2["2. 容器化與總整理<br/>(Phase 6 ~ 7)<br/>確保跨平台一致執行"]
    S2 --> S3["3. 串接完整 CUJ：Start → End<br/>(Phase 8：qa-onboarding-agent)<br/>Stage 0 → 1 → 2(HITL) → 3 → 4 端對端驗收"]
```

## Phase 0: Monorepo Root & Skeleton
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

## Phase 1: `01-feature-based` — Playwright TodoMVC（含 0 → 1 最小閉環驗證）
- [x] **#10** `add(01-feature-based) : scaffold uv project config and TodoMVC test data`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `pytest.ini`, `test_data/todos.json`
- [x] **#11** `add(01-feature-based) : add smoke test and TodoMVC feature tests`
  - 檔案：`tests/test_smoke.py`, `tests/test_open_todomvc.py`, `tests/todo/test_add_delete.py`, `tests/todo/test_filter_complete.py`, `sut-map.md`
  - 驗證：`uv sync && uv run pytest` 全數通過（含 `smoke/p0`、`p1`、`p2`、`regression` 三層閘門驗證）
- [x] **#12** `add(.github/workflows) : add path-filtered CI workflow for 01-feature-based`
  - 檔案：`.github/workflows/01-feature-based.yml`

## Phase 1.5: AI QA Governance & Onboarding Specs（Docs-First 奠基）
- [x] **#12a** `docs(root) : add AI QA 0-to-1 test strategy, AGENTS guardrails, and architecture plan`
  - 檔案：`AGENTS.md`, `docs/test-strategy-and-ai-workflow.md`, `docs/deprecate/2027-01-01-ai-qa-0-to-1-bootstrap-plan.md`, `README.md`
- [x] **#12b** `docs(root) : add Autonomous QA Onboarding Agent spec with open-source comparison and roadmap sync`
  - 檔案：`docs/deprecate/2027-01-01-autonomous-qa-onboarding-agent-spec.md`, `.gitignore`, `README.md`, `docs/deprecate/2027-01-01-ai-qa-0-to-1-bootstrap-plan.md`
- [x] **#12c** `add(qa-onboarding-agent) : scaffold strategy spec, model/strategy YAML routing configs, and golden templates`
  - 檔案：`qa-onboarding-agent/README.md`, `pyproject.toml`, `.python-version`, `specs/strategy_spec.md`, `specs/model_routing.yaml`, `specs/strategy_routing.yaml`, `specs/templates/*`

## Phase 2: `02-classic-pom` — SauceDemo
- [x] **#13** `add(02-classic-pom) : scaffold uv project with sut-map, base page, navbar component, and helpers`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `sut-map.md`, `test_data/accounts.json`, `src/pages/base_page.py`, `src/components/navbar.py`, `src/utils/helpers.py`
- [x] **#14** `add(02-classic-pom) : add SauceDemo page objects and storage_state auth fixtures`
  - 檔案：`src/pages/login_page.py`, `src/pages/inventory_page.py`, `src/pages/cart_page.py`, `tests/conftest.py`
- [x] **#15** `add(02-classic-pom) : add parametrized login and checkout E2E tests`
  - 檔案：`tests/test_login.py`, `tests/test_checkout.py`, `README.md`
  - 驗證：`uv sync && uv run pytest` 全數通過（9 passed）；同步補齊 `docs/test-strategy-and-ai-workflow.md`（登入態復用、SPA 404 Fallback 與 `data-test` 實戰策略）並校準 `tier2_pom_auth.py`
- [x] **#16** `add(.github/workflows) : add path-filtered CI workflow for 02-classic-pom`
  - 檔案：`.github/workflows/02-classic-pom.yml`

## Phase 3: `03-vertical-slice` — OrangeHRM Demo
- [x] **#17** `add(03-vertical-slice) : scaffold uv project with shared sidebar and auth fixtures`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `sut-map.md`, `conftest.py`, `shared/components/sidebar.py`, `shared/fixtures/auth_fixtures.py`, `shared/utils/`
- [x] **#18** `add(03-vertical-slice) : add auth domain slice (page, data, tests)`
  - 檔案：`modules/auth/__init__.py`, `modules/auth/auth_page.py`, `modules/auth/auth_data.py`, `modules/auth/test_auth.py`
- [x] **#19** `add(03-vertical-slice) : add pim and leave domain slices`
  - 檔案：`modules/pim/*`, `modules/leave/*`, `README.md`
  - 驗證：`uv run --directory 03-vertical-slice pytest` 全數通過（9 passed）；同步補齊 `docs/test-strategy-and-ai-workflow.md`（多模組垂直切片、共享 DB 抗污染與慢速 SPA 實戰策略）
- [x] **#20** `add(.github/workflows) : add path-filtered CI workflow for 03-vertical-slice`
  - 檔案：`.github/workflows/03-vertical-slice.yml`

## Phase 4: `04-bdd-pytest` — SauceDemo (pytest-bdd)
- [x] **#21** `add(04-bdd-pytest) : scaffold uv project with Gherkin feature files`
  - 檔案：`pyproject.toml`, `uv.lock`, `.python-version`, `features/login.feature`, `features/shopping_cart.feature`
- [x] **#22** `add(04-bdd-pytest) : add underlying POM pages and shared pytest-bdd hooks`
  - 檔案：`pages/__init__.py`, `pages/login_page.py`, `pages/cart_page.py`, `conftest.py`
- [x] **#23** `add(04-bdd-pytest) : add login and shopping cart step definitions`
  - 檔案：`step_defs/test_login_steps.py`, `step_defs/test_cart_steps.py`, `README.md`
  - 驗證：`uv run --directory 04-bdd-pytest pytest` 全數通過（6 passed）；同步補齊 `docs/test-strategy-and-ai-workflow.md`（BDD 導入取捨、Gherkin Tag 整合與薄層 Step Definitions 策略）
- [x] **#24** `add(.github/workflows) : add path-filtered CI workflow for 04-bdd-pytest`
  - 檔案：`.github/workflows/04-bdd-pytest.yml`

## Phase 5: `05-enterprise-multilayer` — Practice Software Testing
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

## Phase 6: Docker Containerization（容器化部署與跨平台一致性）
- [x] **#30** `add(root) : add .dockerignore and parameterized Playwright + uv Dockerfile`
  - 檔案：`.dockerignore`, `Dockerfile`（基於 `mcr.microsoft.com/playwright/python:v1.66.1-noble` + `uv sync --frozen`，依 `ARG PROJECT_DIR` 獨立建置）
- [x] **#31** `add(root) : add docker-compose.yml with isolated services for 01 to 05`
  - 檔案：`docker-compose.yml`（含 `ipc: host`、`shm_size: "2gb"`、`init: true` 與 `test-results/` Volume 掛載）
  - 驗證：`docker compose run --rm <service>` 已實測通過（`01`、`02`、`03`、`04`、`05`）
- [x] **#32** `add(05-enterprise-multilayer) : verify Linux Docker visual regression baselines`
  - 檔案：`05-enterprise-multilayer/tests/visual/baselines/storefront_header.png`（於 Linux 容器內產生並跑通全套 9 passed in 16.60s）
- [x] **#33** `add(.github/workflows) : add Dockerized Playwright execution CI check`
  - 檔案：`.github/workflows/docker-verify.yml`（驗證 Docker Image 建置與容器內測試）

## Phase 7: Final Polish
- [x] **#34** `docs(root) : finalize README progress checklist, Docker usage, and visual regression notes`
  - 檔案：`README.md`, `05-enterprise-multilayer/README.md`, `.github/workflows/05-enterprise-multilayer.yml`

## Phase 8: `qa-onboarding-agent` — 完整 CUJ（Start → End）自動化導入落地
- [x] **#35** `add(qa-onboarding-agent) : build Stage 0-1 tools/explorer.py (aria_snapshot + bounded BFS + CAPTCHA/auth guard) and unit tests`
- [x] **#36** `add(qa-onboarding-agent) : build Stage 2 tools/router.py (YAML model/strategy routing across full 01-05 blueprints) and unit tests`
- [x] **#37** `add(qa-onboarding-agent) : add skills/qa-onboarding/SKILL.md orchestrating Start-to-End CUJ (Stage 0 to Stage 4 with HITL and self-healing)`
- [x] **#38** `docs(qa-onboarding-agent) : run Start-to-End CUJ benchmark across TodoMVC, SauceDemo, OrangeHRM, and Practice Software Testing`
