# 05. Enterprise Multi-Layer Platform (`05-enterprise-multilayer/`)

> 狀態：✅ Completed（Phase 5 — 已完成完整測試金字塔：Headless API、Route-Mocked UI、精簡 E2E、Visual Regression、`pydantic-settings` 多環境組態與 `Faker` 動態資料工廠，共 9 個測試全數通過）

---

## 架構定位與設計理念

- **目標網站**：[Practice Software Testing](https://practicesoftwaretesting.com)（Toolshop v5.0）& [REST API](https://api.practicesoftwaretesting.com)
- **核心套件**：`pytest`, `pytest-playwright`, `pydantic-settings`, `faker`, `pillow`
- **設計哲學**：**完整測試金字塔＋前後端解耦**——不再把所有驗證硬塞進慢且脆弱的純 E2E UI 測試，而是依成本與風險把測試精準分配到 4 個分層：

| 金字塔層級 | 目錄 / Marker | 核心機制 | 解決的痛點 |
| :--- | :--- | :--- | :--- |
| **Layer 1：API 合約層** | `tests/api/` (`@pytest.mark.api`) | Playwright `APIRequestContext`（無頭 HTTP） | 毫秒級驗證商品／分類／品牌 REST 合約，不開瀏覽器 |
| **Layer 2：Mocked UI 層** | `tests/ui/` (`@pytest.mark.ui`) | `page.route()` 攔截 API ＋ `Faker` 合成資料 | 免依賴後端穩定測試空狀態、`500` 容錯與合成商品渲染 |
| **Layer 3：精簡 E2E 層** | `tests/e2e/` (`@pytest.mark.e2e`) | **Hybrid API + UI**：先打 API 拿真值，再跑核心 UI 搜尋與詳情核對 | 避免寫死商品資料、只保留高價值核心旅程 |
| **Layer 4：視覺回歸層** | `tests/visual/` (`@pytest.mark.visual`) | Pillow 像素比對 + `animations="disabled"` + `--update-snapshots` | 捕捉 CSS 跑版與排版回歸，失敗自動輸出 `-actual.png` 與 `-diff.png` |

### 本階段關鍵實戰設計
1. **`pydantic-settings` 強型別多環境組態（`config/settings.py`）**：預設載入非機密的 `config/.env.dev`，可透過環境變數 `ENV_FILE=config/.env.staging` 或系統環境變數覆蓋 UI/API URL、逾時、Viewport 與視覺容忍度。
2. **`Faker` 動態無碰撞資料工廠（`test_data/user_factory.py`）**：透過 `Faker` + UUID 產生唯一帳號與合成商品，徹底杜絕多執行緒平行測試時的資料互踩。
3. **跨 Origin `page.route()` CORS 與 HTTP `QUERY` 處理**：Practice Software Testing 前端與 `api.practicesoftwaretesting.com` 跨網域且使用 `QUERY /products`，透過萬用路徑 `**/api.practicesoftwaretesting.com/products**` 搭配 `headers={"access-control-allow-origin": "*"}` 穩定攔截。
4. **智慧健康監聽（`core/fixtures/layer_fixtures.py`）**：一般 UI/E2E 測試嚴格攔截受監控 Origin 的 `5xx` 與未捕獲 `pageerror`；對刻意注入 `500` 的 `@pytest.mark.ui` 測試則僅對 `pageerror` 判失敗，不誤殺容錯測試。

---

## Test Strategy Summary（對齊 [`docs/specs/test-strategy-spec.md`](../docs/specs/test-strategy-spec.md)）

- **目標網址與環境**：`https://practicesoftwaretesting.com` & `https://api.practicesoftwaretesting.com`（由 `config/.env.dev` 管控）
- **對應架構模板與策略 Profile**：`05-enterprise-multilayer` / `api-plus-e2e`
- **探勘地圖**：[`sut-map.md`](./sut-map.md)
- **In-Scope 核心路徑（Gate 1：`smoke` / `p0`）**：
  1. `api`：`GET /products` 分頁 Schema、`GET /categories` 與 `GET /brands` 非空合約
  2. `ui`：`Faker` 合成商品透過 `page.route()` 獨立渲染
  3. `e2e`：以 API 真值驅動首頁搜尋 → 點擊商品 → 核對詳情頁名稱與單價
- **In-Scope 功能與視覺回歸（Gate 2 / 3：`p1` / `p2` / `regression`）**：
  1. `api`：`GET /products/{id}` 詳情一致性、`Faker` 動態使用者無碰撞工廠驗證
  2. `ui`：模擬空商品清單顯示 `There are no products found.`、模擬 HTTP `500` 保持頁面無 JS 崩潰
  3. `visual`：固定 `1280x720` Viewport 與停用動畫下比對頂部 Header 視覺基準圖
- **放行紅線（Exit Criteria）**：Gate 1 (`smoke or p0`) 100% 通過、0 未捕獲 `pageerror` 與非預期 `5xx`。

---

## 測試案例規格表（Test Matrix）

| 狀態 | 測試分層 | Markers | 測試名稱 | 驗證重點 | 對應閘門 |
| :-: | :--- | :-: | :--- | :--- | :--- |
| ✅ | `tests/api/test_catalog_api.py` | `smoke`, `api`, `p0` | `test_products_endpoint_returns_valid_paginated_schema` | 驗證 `GET /products` HTTP 200、分頁鍵與商品必要欄位 | Gate 1 |
| ✅ | `tests/api/test_catalog_api.py` | `api`, `p0` | `test_categories_and_brands_endpoints_are_non_empty` | 驗證 `GET /categories` 與 `GET /brands` 回傳非空有效結構 | Gate 1 |
| ✅ | `tests/api/test_catalog_api.py` | `api`, `p1`, `regression` | `test_product_detail_endpoint_matches_catalog_summary` | 動態取首筆商品 ID 核對 `GET /products/{id}` 詳情一致性 | Gate 2 |
| ✅ | `tests/api/test_catalog_api.py` | `api`, `p1`, `regression` | `test_dynamic_user_factory_generates_collision_free_profiles` | 驗證 `Faker` 工廠產出不重複帳密與合法註冊 Payload | Gate 2 |
| ✅ | `tests/ui/test_catalog_mocked_ui.py` | `ui`, `p0` | `test_mocked_faker_product_renders_decoupled_from_backend` | 攔截 `/products` 注入 `Quantum Mock Wrench` 驗證前端解耦渲染 | Gate 1 |
| ✅ | `tests/ui/test_catalog_mocked_ui.py` | `ui`, `p1`, `regression` | `test_empty_products_response_renders_no_results_banner` | 攔截回傳空陣列，驗證 `There are no products found.` 提示 | Gate 2 |
| ✅ | `tests/ui/test_catalog_mocked_ui.py` | `ui`, `p1`, `regression` | `test_server_500_error_keeps_storefront_shell_resilient` | 攔截回傳 HTTP 500，驗證無 JS 崩潰且搜尋框維持可操作 | Gate 2 |
| ✅ | `tests/e2e/test_storefront_e2e.py` | `smoke`, `e2e`, `p0` | `test_search_and_open_product_detail_matches_api_ground_truth` | 以 API 真值驅動 UI 搜尋並驗證詳情頁標題、單價與加購物車按鈕 | Gate 1 |
| ✅ | `tests/visual/test_header_visual.py` | `visual`, `p2`, `regression` | `test_storefront_header_matches_visual_baseline` | 穩定背景資料後比對頂部導覽列視覺基準圖（容忍度 2%） | Gate 3 |

---

## 目錄結構

```text
05-enterprise-multilayer/
├── config/
│   ├── settings.py                   # pydantic-settings 強型別多環境組態（AppSettings）
│   ├── .env.example                  # 環境變數範本
│   └── .env.dev                      # 非機密開發／Demo 環境設定
├── core/
│   ├── api_clients/
│   │   └── catalog_client.py         # 無頭 REST API 客戶端（APIRequestContext + 耗時紀錄）
│   ├── components/
│   │   └── header.py                 # 頂部導覽列共用元件
│   ├── pages/
│   │   └── home_page.py              # 首頁目錄、搜尋、空狀態與商品詳情 Page Object
│   ├── fixtures/
│   │   └── layer_fixtures.py         # 多層分層 Fixtures（settings, api, pom, health monitor）
│   └── utils/
│       └── visual_diff.py            # Pillow 視覺比對引擎（支援 --update-snapshots 與 diff 產物）
├── test_data/
│   └── user_factory.py               # Faker 動態使用者與合成商品工廠
├── tests/
│   ├── conftest.py                   # sys.path 防呆、--update-snapshots CLI 參數與 data-test 對齊
│   ├── api/test_catalog_api.py       # Layer 1：無頭 REST API 測試
│   ├── ui/test_catalog_mocked_ui.py  # Layer 2：Route-Mocked UI 測試
│   ├── e2e/test_storefront_e2e.py    # Layer 3：精簡 E2E 核心旅程測試
│   └── visual/
│       ├── baselines/                # 視覺回歸基準圖（PNG）
│       └── test_header_visual.py     # Layer 4：視覺回歸測試
├── sut-map.md                        # UI + API Dual Profile 探勘地圖
├── .python-version
├── pyproject.toml
├── uv.lock
└── README.md
```

---

## 執行方式

### 從 Monorepo 根目錄直接執行（免 `cd`，推薦）
```bash
# 全套 4 層金字塔測試（9 個案例）
uv run --directory 05-enterprise-multilayer pytest

# 依金字塔層級或策略閘門篩選執行
uv run --directory 05-enterprise-multilayer pytest -m "smoke or p0"  # Gate 1（4 個）
uv run --directory 05-enterprise-multilayer pytest -m api            # 只跑無頭 API 層（極快）
uv run --directory 05-enterprise-multilayer pytest -m ui             # 只跑 Route-Mocked UI 層
uv run --directory 05-enterprise-multilayer pytest -m e2e            # 只跑精簡 E2E 層
uv run --directory 05-enterprise-multilayer pytest -m visual         # 只跑視覺回歸層

# 首次或更新 Linux 視覺基準圖（推薦透過 Docker 容器產生，確保本機與 CI 100% 一致）
docker compose run --rm 05-enterprise-multilayer -m visual --update-snapshots
docker compose run --rm 05-enterprise-multilayer

# 若於本機原生 OS 更新基準圖
uv run --directory 05-enterprise-multilayer pytest -m visual --update-snapshots
```

> **跨平台視覺回歸基準圖**：本專案已於 Phase 6（`#32`）透過 Linux Docker（`mcr.microsoft.com/playwright/python:v1.66.1-noble`）產生並驗證標準基準圖 `tests/visual/baselines/storefront_header.png`；建議使用 `docker compose run --rm 05-enterprise-multilayer` 執行視覺回歸，以消除 Windows / macOS 與 Linux CI 的字體渲染差異。
>
> **GitHub Actions CI 與 Cloudflare WAF 說明（80/20 實務取捨）**：公開示範前端 `practicesoftwaretesting.com` 受 Cloudflare WAF 保護，對雲端機房 IP（GitHub Actions Runner）會直接回傳 `HTTP 403 Forbidden`，而 `api.practicesoftwaretesting.com` 不受此限制。因此 CI Workflow（`05-enterprise-multilayer.yml` 與 `docker-verify.yml`）預設對 `05` 執行無頭 API 層（`-m api`）確保穩定綠燈；完整的 4 層金字塔（API + Mocked UI + E2E + Visual）請於本機 `uv` 或本機 `docker compose run --rm 05-enterprise-multilayer` 執行。
