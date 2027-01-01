# 測試策略規格書（Test Strategy Specification — SSOT）

- **文件版本**：`v1.0`
- **適用範圍**：本 Monorepo 全系列專案（`01` ~ `05` 與 `qa-onboarding-agent`），以及團隊未來承接之所有 Web 自動化測試專案
- **定位（SSOT）**：本文件為「**測什麼（What）**」與「**品質紅線（Quality Bar）**」之**唯一真理來源（Single Source of Truth）**

### 文件職責邊界（避免規則重複與打架）

| 文件路徑 | 唯一職責 |
| :--- | :--- |
| **`docs/specs/test-strategy-spec.md`**（本文件） | **What & Quality Bar**：測試範圍契約、測試類型矩陣、Entry/Exit Criteria、測試資料與環境策略、Flaky SLA、缺陷分級與 Per-SUT 範本 |
| [`docs/test-strategy-and-ai-workflow.md`](../test-strategy-and-ai-workflow.md) | **How（工作流與協作）**：0 → 1 四階段管線、小團隊＋Agent 分權治理、人類 Review 檢核 |
| [`AGENTS.md`](../../AGENTS.md) | **Rules（AI 硬護欄）**：目錄邊界、定位器與斷言鐵律、交卷前 Self-Verify 指令 |
| [`qa-onboarding-agent/specs/strategy_spec.md`](../../qa-onboarding-agent/specs/strategy_spec.md) | **Onboarding 專屬參數**：80/20 驗證牆停損、Smoke/Essential 測項預算與 Stage 4 重試上限 |

---

## 1. 測試範圍契約（In-Scope vs. Out-of-Scope）

### 1.1 In-Scope（預設納入自動化保護）
- **核心可用性（Smoke）**：主入口與關鍵路由可達（HTTP `< 400`）、核心互動元素可操作、無 Same-Origin 未捕獲 JS 例外（`pageerror`）或 `5xx`。
- **核心商業旅程（Critical User Journeys / Essential E2E）**：直接影響營收、認證、權限、核心 CRUD 與資料持久化之主流程。
- **高風險邊界與異常狀態**：非法輸入攔截、認證失敗與鎖定狀態、後端 `5xx`／空資料／網路失敗時的 UI 容錯呈現（優先由 API 或 `page.route()` Mock 驗證）。
- **視覺與結構回歸（`05` 階段起）**：關鍵畫面於一致 Linux Docker 容器環境下之 Visual Regression 比對。

### 1.2 Out-of-Scope（預設不寫 E2E 自動化，或明確降級）
- **第三方外部站台內部流程**：外連僅驗元素可見與 `href` 屬性，不在 PR 必跑閘門中跨站導航外部網域。
- **強反爬／真人驗證牆**：CAPTCHA、Cloudflare Turnstile、簡訊／硬體 2FA、複雜第三方 OAuth 登入頁（改用測試環境關閉、API Token 注入或預存 `storage_state.json` 繞過；無法繞過則主動暫停或降級僅測公開頁）。
- **高變動純靜態文案與裝飾性動畫**：不為行銷標語、Banner 輪播或易變動排版細節撰寫脆弱 UI 斷言。
- **效能壓測與滲透測試**：非 Playwright 職責（應交由 k6 / Locust / OWASP ZAP 等專門工具）。

---

## 2. 測試類型覆蓋矩陣與 `01`～`05` 演進標準

隨著產品複雜度從 `01` 演進至 `05`，本專案透過「**測試金字塔分流**」逐步把低層驗證從慢且脆的 E2E UI 下沉到高速穩定的 API 與 Mock 層：

| 測試類型 | 目標層級 | 執行速度 | `01` | `02` | `03` | `04` | `05` | 核心工具與手法 |
| :--- | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :--- |
| **Smoke（冒煙）** | UI / HTTP | 極快（< 15s） | ✅ | ✅ | ✅ | ✅ | ✅ | `pytest -m "smoke or p0"`、Same-Origin 健康檢查 |
| **Functional E2E** | UI（真實瀏覽器） | 中（10~60s） | ✅ | ✅ | ✅ | ✅ | ✅（精簡主線） | 韌性定位器 + Web-First Assertions + `storage_state` |
| **Negative / Edge** | UI / Mock / API | 快 | ✅（基礎） | ✅（參數化） | ✅ | ✅ | ✅（下沉 API/Mock） | `@pytest.mark.parametrize`、空白／鎖定／非法輸入 |
| **API Contract & Seeding** | Headless HTTP | 極快（毫秒級） | — | — | 選用 | — | ✅ | Playwright `APIRequestContext`（驗合約＋前置造資料） |
| **Route-Mocked UI** | UI（隔絕後端） | 快 | — | — | — | — | ✅ | `page.route()` 穩定模擬 `500`、逾時、空列表狀態 |
| **Visual Regression** | UI（截圖比對） | 中 | — | — | — | — | ✅（Docker Linux） | Linux 容器統一字體渲染基準圖比對 |
| **Living Spec（BDD）** | 跨職能規格 | 中 | — | — | — | ✅ | — | `pytest-bdd` Gherkin `.feature`＋底層 POM |

> **逐階回饋紀律**：每完成一個框架階段（`02` → `03` → `04` → `05`），須將該階段實戰驗證後的具體取捨與最佳實踐回饋更新至本規格書與對應子專案文件。

---

## 3. 風險分級、執行閘門與進出準則（Entry / Exit Criteria）

### 3.1 優先級 Marker 與三層閘門規格

| 閘門 | Marker 篩選 | 觸發時機 | 目標耗時 | 放行要求（Pass Rate） |
| :--- | :--- | :--- | :-: | :-: |
| **Gate 1：快篩** | `smoke` / `p0` | 每次 PR、部署後驗證 | ≤ 1 分鐘 | **100% 通過**（任何失敗皆阻斷合併／發版） |
| **Gate 2：功能回歸** | `p1`＋功能標籤（如 `todo`、`auth`） | 合併至 `main` / 發版候選（RC） | ≤ 3 分鐘 | **100% 通過**（已知產品 Bug 須經核准標記 `xfail`） |
| **Gate 3：深度／次要** | `p2` / `regression` / `slow` | Nightly 排程或手動 `workflow_dispatch` | ≤ 10 分鐘 | ≥ 95%，失敗須於下一個工作日內完成分流（Triage） |

### 3.2 Entry Criteria（進入自動化測試前置條件）
1. 受測環境（Local / Preview / Staging / Demo）可達且網路穩定，核心路由回傳 HTTP `< 400`。
2. 需認證之 SUT 已備妥測試專用帳號或預先產生之 `storage_state.json`（不與真人帳號共用）。
3. 對應子專案完成獨立環境同步（`uv sync --frozen`）與瀏覽器安裝，且 `pytest --strict-markers --strict-config` 無設定錯誤。
4. 面對未知新 SUT 時，已完成探勘地圖（`sut-map.md` / `discovery_report.md`）並通過 **Human Gate** 確認測試範圍。

### 3.3 Exit Criteria（測試通過／發版放行條件）
1. Gate 1（`smoke` / `p0`）**100% 綠燈**，無任何未處理之 Same-Origin `5xx` 或未捕獲 `pageerror`。
2. 所有新增或修改之測試皆通過防假綠燈檢核（確實斷言可觀察狀態變化，且無弱化斷言行為）。
3. 任何標記 `@pytest.mark.xfail` 之案例皆附帶具體 `reason` 與對應缺陷紀錄，嚴禁靜默略過（無理由 `skip`）。
4. 測試失敗時，CI 自動保存並上傳截圖、錄影與 `trace.zip` 供事後診斷；全數通過時無異常產物殘留。

---

## 4. 測試資料與環境隔離策略（Test Data & Environment Strategy）

測試資料互踩是多人與多 Agent 並行開發時造成 Flaky Test 的頭號元凶，本專案依架構階段強制採用對應隔離策略：

| 階段 | 測試資料策略 | 狀態隔離方式 | 適用場景 |
| :--- | :--- | :--- | :--- |
| **`01`** | 靜態外部 JSON（`test_data/*.json`） | `pytest-playwright` 每測試獨立 `BrowserContext`（`localStorage` 天然隔離） | 純前端 SPA、無共享後端狀態 |
| **`02` ~ `04`** | 角色分離帳號檔＋預先產生之 `.auth/*.json`（`storage_state`） | 登入流程集中於專屬測試；其餘業務測試復用 `storage_state`；唯讀與寫入帳號分離 | 需認證之電商／SaaS／後台系統 |
| **`05`** | **API Seeding（`APIRequestContext`）＋ `Faker` 動態資料工廠** | 每個測試（含 `pytest-xdist` 多 Worker）動態產生唯一帳號／資料，用完即棄或由 Teardown 清理 | 高頻 CI、平行執行、共享後端資料庫 |

### 環境與機密紅線
- 嚴格禁止將真實帳密、Token、`.env` 或 `storage_state.json` 提交進版控；僅提交 `.env.example` 或無敏感資訊之 `.env.dev`。
- 日誌、錯誤監聽與探勘報告一律自動剝離 URL Query String。
- 視覺回歸測試（`05`）強制於統一 Linux Docker 容器內產生與比對 Baseline，避免 Windows / macOS 字體抗鋸齒差異造成假失敗。

---

## 5. Flaky Test 治理 SLA（抗不穩定紀律）

> **核心信條**：對小團隊與 Agent 軍團而言，**20～40 條「紅燈即 99% 真 Bug」的高信賴度測試，遠勝過 300 條天天誤報的噪音測試。**

1. **零容忍硬等待**：嚴禁 `time.sleep()` 與 `page.wait_for_timeout()`，所有等待必須基於 Playwright Auto-waiting、Web-First Assertions 或明確網路回應（`page.expect_response`）。
2. **第三方雜訊隔離**：`conftest.py` 僅對 Same-Origin `5xx` 與 `pageerror` 判紅燈；第三方廣告／分析工具異常僅記 `WARNING`，不允許弄紅主線閘門。
3. **Flaky 判定與 72 小時治理 SLA**：
   - 單一測試在 **30 天內發生 ≥ 2 次無產品變更之偶發誤報**：
     - **Step 1（立即隔離）**：移出 Gate 1（降標或標記待修），避免拖垮團隊對 CI 的信任。
     - **Step 2（根因修復或降維）**：優先檢查是否可改用更韌性 Locator、消除共享測試資料競爭，或**下沉成 API 測試／`page.route()` Mock 測試**。
     - **Step 3（果斷刪除）**：若修復成本高於其商業風險保護價值，直接刪除該測試並記錄原因。

---

## 6. 缺陷分級與 `xfail` 處理協議（Defect Triage）

當自動化測試失敗（特別是在 AI 自癒迴圈中），必須嚴格區分錯誤歸屬：

| 失敗歸屬 | 判斷特徵 | 標準處置動作 |
| :--- | :--- | :--- |
| **腳本／測試環境問題** | Locator 因前端改版失效、等待時機不當、測試前置資料未建立、本地網路斷線 | 修正測試程式碼或環境設定後重跑（AI 自癒上限 3 次，**嚴禁弱化斷言**） |
| **待測系統真實 Bug（SUT Bug）** | 同源 API 回傳 `500`、核心元素確實缺失、業務計算／狀態轉移違反規格 | **保留原始嚴格斷言不吞 Bug**；標記 `@pytest.mark.xfail(reason="SUT bug: <summary>", strict=False)` 並於測試摘要或 Issue 明確回報 |

---

## 7. Per-SUT 精簡測試策略範本（供 `01`～`05` 與新專案直接複製）

每當啟動一個新產品或子專案（例如 `02-classic-pom`），可在該專案內直接對照以下 6 欄快速拍板（取代冗長傳統 Word 測試計畫書）：

```markdown
## Test Strategy Summary — <Project / SUT Name>

- **目標網址與環境**：`<Base URL>`（Demo / Staging / Preview）
- **對應架構模板與策略 Profile**：`<01~05>` / `<poc-light | saas-core-e2e | modular-vertical-slice | bdd-living-spec | api-plus-e2e>`
- **In-Scope 核心路徑（Gate 1: `smoke` / `p0`）**：
  1. `<Critical Flow 1>`
  2. `<Critical Flow 2>`
- **In-Scope 功能回歸（Gate 2: `p1`）**：
  1. `<Boundary / State Flow 1>`
- **明確 Out-of-Scope（刻意不測）**：
  - `<e.g., Third-party external links navigation / CAPTCHA / static marketing copy>`
- **測試資料與認證策略**：`<Static JSON | storage_state.json | API Seeding + Faker>`
- **放行紅線（Exit Criteria）**：Gate 1 100% pass、0 same-origin `5xx` / `pageerror`、無未記錄原因之 `xfail`
```
