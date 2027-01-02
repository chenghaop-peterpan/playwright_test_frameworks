# 測試策略與 AI QA 0 → 1 快速部署工作流指南（Test Strategy & AI Workflow）

本文件定義本 Monorepo（`01` ~ `05`）跨子專案通用的**測試策略標準**、**「小團隊 + AI Agent 員工」分權協作模型**，以及面對未知待測系統（SUT）時，如何在數小時內完成 **0 → 1 自動化測試系統部署**的標準作業管線。

> **文件分工（SSOT）**：
> - 正式測試策略規格（測試範圍契約、測試類型矩陣、Entry/Exit Criteria、資料隔離策略與 Flaky SLA）請以 [**`docs/specs/test-strategy-spec.md`**](./specs/test-strategy-spec.md) 為唯一真理來源。
> - 本文件專注於 **0 → 1 工作流與人機協作流程（How）**；給 AI Agent 的精簡硬性執行護欄請搭配根目錄 [`AGENTS.md`](../AGENTS.md) 使用。

---

## 1. 核心哲學：測試策略 ＞ 框架架構 ＞ 工具語法

在導入 AI Agent 寫測試後，團隊最昂貴的成本已不再是「寫出測試程式碼」，而是**「長期維護不穩定測試（Flaky Tests）的隱性負擔」**。因此本專案採用明確的三支柱優先序：

| 優先序 | 支柱 | 核心問題 | 人與 AI 的最佳分工 |
| :-: | :--- | :--- | :--- |
| **1** | **測試策略** | 測什麼？**不測什麼**？測在哪一層？什麼時候跑？ | **人類主導（70% 精力）**：掌握商業風險、發版節奏與 ROI |
| **2** | **Playwright 框架** | 人類隊友與多個 Agent 如何並行開發而不互撞？ | **人定邊界、AI 填內容（20% 精力）**：封裝共用層、切分業務模組 |
| **3** | **Playwright 語法** | 單一操作步驟與斷言怎麼寫？ | **90% 交給 AI，人類保留 10% 審稿與除錯力**（Locator 韌性、Web-First Assertions、Trace 判讀） |

> **V 字型落地順序**：掌握 10% 語法防呆感 → 先定測試策略與規範 → 搭出適合人與 Agent 分工的框架骨架 → 讓 AI 批次生成並自我驗證 90% 測試程式碼。

---

## 2. AI QA 0 → 1 快速部署四階段管線

當接手一個全新或未知的 SUT，目標在 **2～4 小時內完成 0 → 1 可運作測試防護網**，必須嚴格區分「**探勘劇本（怎麼安全摸清楚系統）**」與「**測試策略（怎麼設計長期防線）**」：

```mermaid
flowchart LR
    PA["Phase A<br/>快速偵察 (15m)<br/>挑選探勘劇本"] --> PB["Phase B<br/>安全走迷宮 (30~60m)<br/>產出 sut-map.md"]
    PB --> PC["Phase C<br/>策略選型＋Human Gate (15m)<br/>選模板＋拍板 test-matrix"]
    PC --> PD["Phase D<br/>一鍵佈署＋批次產測 (1~2h)<br/>寫碼＋跑 pytest 自修至全綠"]
    PD -- "驗證失敗 / 假通過" --> PD
```

### Phase A：快速偵察（Recon，約 15 分鐘）
先閱讀現有文件、URL、OpenAPI/Swagger（若有）或程式碼結構，將 SUT 分類並選擇對應的**探勘劇本（Discovery Profile）**：

| 探勘劇本（Discovery Profile） | 適用 SUT 特徵 | 探勘重點 | 對應考場範例 |
| :--- | :--- | :--- | :--- |
| **`Public SPA Profile`** | 免登入、純前端互動或輕量工具型網站 | 主路由、互動元件狀態、`localStorage` / `sessionStorage` 持久化、無後端依賴 | `01-feature-based` (TodoMVC) |
| **`Auth-Gated App Profile`** | 需帳號登入之電商、SaaS 或多模組企業後台 | 登入流程與 `storage_state` 可復用性、權限角色、側邊欄/導覽列模組清單、核心表單與列表 | `02-classic-pom` (SauceDemo)<br/>`03-vertical-slice` (OrangeHRM) |
| **`UI + API Dual Profile`** | 前後端分離、具公開或可觀察 REST/GraphQL API | 走訪 UI 時同步監聽 `page.on("response")` 反向收錄 API 端點、錯誤狀態碼與資料模型 | `05-enterprise-multilayer` (Practice Software Testing) |

---

### Phase B：有邊界的安全走迷宮（Bounded Discovery，約 30～60 分鐘）
使用 Playwright（或瀏覽器探勘工具）實際走訪主介面，收集真實 DOM / ARIA Accessibility Tree 與網路行為，**杜絕 AI 憑空猜測 Locator**。

#### 走迷宮安全護欄（Safety Rails）
1. **Read-Only 優先**：預設只走訪頁面、讀取 ARIA Role / Label / `data-testid` 與網路回傳；**禁止未經授權點擊含破壞性語意的元件**（如 `Delete`、`Remove`、`Pay`、`Checkout`、`Place Order`、`Send`、`Logout`、`Reset`）。
2. **有界防迴圈**：強制限定 `same-origin`、最大探索深度（建議 `max_depth <= 3`）與最大頁面數（建議 `max_pages <= 20`）；動態路徑（如 `/orders/101` 與 `/orders/102`）歸併為同一頁面模板。
3. **隔離環境原則**：任何會寫入狀態的互動探索，僅允許於本地、Staging 或官方公開 Demo 站台執行，嚴禁對 Production 資料執行寫入探索。

#### 標準產出物：`sut-map.md`
Phase B 結束後，必須於該測試專案根目錄產出標準化的 `sut-map.md`（參考實例：[`01-feature-based/sut-map.md`](../01-feature-based/sut-map.md)），固定包含以下 5 個區塊：
1. **SUT 基本檔案**：URL、套用的探勘劇本、認證方式、資料儲存機制（DB / API / `localStorage`）。
2. **主介面路由與頁面清單**：各頁路徑、主要用途、前置條件。
3. **已驗證韌性 Locator 速查表**：僅收錄經真實頁面驗證的 `get_by_role` / `get_by_label` / `get_by_placeholder` / `get_by_test_id`。
4. **可觀測 API 與系統風險點**：攔截到的關鍵 API、Console 錯誤、外部依賴（如第三方外連、Captcha、動態資料污染風險）。
5. **建議架構模板與理由**：依系統複雜度對應至 `01` / `02` / `03` / `05`。

---

### Phase C：策略選型與 5 分鐘人類閘門（Strategy & Human Gate，約 15 分鐘）
Agent 讀取 `sut-map.md` 後，輸出「**架構選型建議**」與「**待審 Test Matrix**」，並在此處**暫停交由人類 5 分鐘拍板**：

#### 1. 三層執行閘門與 Pytest Marker 標準（全專案通用）
每支測試皆須同時標註「**功能標籤**（如 `todo`、`auth`、`checkout`）」與「**優先級/閘門標籤**」：

| 閘門 | Marker | 觸發時機 | 目標耗時 | 涵蓋範圍 |
| :-: | :--- | :--- | :-: | :--- |
| **Gate 1：快篩** | `smoke`、`p0` | 每次 PR、部署後驗證 | < 30 秒 | 站台存活、會導致營收中斷或用戶卡死的關鍵 Happy Path |
| **Gate 2：功能回歸** | `p1`＋功能標籤 | 合併至 `main` / 發版前 | 1～3 分鐘 | 核心功能狀態機、重要邊界輸入、鍵盤互動與資料持久化 |
| **Gate 3：次要與長時** | `p2`、`regression`、`slow` | Nightly 排程 / 手動觸發 | 依需求 | 次要 UI 驗證、外部連結檢查、視覺回歸、低頻異常情境 |

#### 2. 測試金字塔分流與「敢於不測」準則
- **優先下沉 API 層（`APIRequestContext`）**：權限校驗、欄位格式錯誤、商業計算邏輯、測試前置造資料（Setup via API）。
- **優先改用 `page.route()` Mock**：`500 Internal Server Error`、網路逾時、空資料狀態、第三方金流回應。
- **保留於 E2E UI 層**：跨頁面核心使用者旅程（Happy Path）與真實前端狀態綁定（如 `localStorage`、真實表單送出）。
- **主動「不測 / 刪測試」**：
  - 純靜態文案、第三方外站內部頁面（外連最多驗可見性與 `href` 屬性，不跨站跳轉擋 PR）。
  - 一個月誤報超過 2 次卻抓不到真 Bug 的測試 → 立刻降維成 API/Mock 測試，或直接刪除。

---

### Phase D：一鍵佈署、批次產測與自癒閉環（Bootstrap & Self-Verify，約 1～2 小時）
人類核准 `test-matrix` 後，Agent 進入全自動執行閉環：
1. **套用架構模板**：依選型複製對應 `01`～`05` 骨架（`pyproject.toml`、`pytest.ini` / `pyproject.toml` 設定、CI Workflow、`AGENTS.md`）。
2. **規格表批次產碼**：依核准的 Test Matrix 批次實作 Page Object（若適用）與測試案例，善用 `@pytest.mark.parametrize` 展開邊界資料。
3. **強制 Self-Verify 閉環**：
   - 執行新增測試：`uv run pytest -k "<test_name>"`
   - 失敗時自動讀取 `--tb=short` 與 `test-results/` 截圖/Trace 自我修正
   - 反覆檢查斷言是否真的驗證狀態改變（嚴防「只點沒驗」或邏輯反置的假綠燈）
   - 跑完子專案全套 `uv run pytest` 與各閘門篩選（`-m "smoke or p0"`、`-m p1`、`-m p2`）確認無跨測試污染
4. **同步活文件**：將 Test Matrix 狀態由 `📝` 更新為 `✅`。

---

## 3. 「小團隊 + Agent 員工」架構治理與演進門檻

當你引入多位並行工作的 AI Agent（或擴編成小型工程團隊）時，必須落實**分權邊界**與**痛點觸發重構**：

### 分權治理模型（Human Owns `shared/`, Agents Own `modules/`）
- **人類架構師擁有**：`shared/`（共用 Fixture、認證 `storage_state`、BasePage、API Client）、`.github/workflows/`、`AGENTS.md`、`pytest` 嚴格檢查規則（`--strict-markers`、`--strict-config`）。
- **Agent 員工擁有**：被指派的單一業務切片（如 `modules/pim/`、`modules/leave/`）內的 Page Object、測試資料與測試檔案。
- **效益**：將每個 Agent 的 Context Window 限縮在 `shared/` + 單一模組內，大幅減少 Token 浪費、Git Merge 衝突與誤改共用基底的爆炸半徑。

### 痛點觸發升級準則（Just-in-Time Refactoring）
不要為了「看起來企業級」而提早過度設計，僅在以下具體痛點出現時由 AI 協助重構升級：

| 觀察到的痛點訊號 | 升級方向 | 核心導入元件 |
| :--- | :--- | :--- |
| 同頁面 Locator 重複出現在 **3 個以上測試檔**，或測試總數超過 15 條 | `01-feature-based` → `02-classic-pom` | Page Object、共用 Component、`conftest.py`、`storage_state` |
| 多人／多 Agent 並行開發開始頻繁在 `pages/` 與 `tests/` 發生 Git 衝突 | `02-classic-pom` → `03-vertical-slice` | 業務垂直切片（`modules/<domain>/`）＋ `pytest_plugins` |
| 團隊有非技術 PM / BA 需要直接閱讀或簽核驗收規格 | 導入 `04-bdd-pytest` | Gherkin `.feature`＋Step Definitions（底層仍複用 POM） |
| CI 變慢、平行測試資料互撞、或需驗證後端 5xx／視覺跑版 | 升級至 `05-enterprise-multilayer` | API 層、Route Mock 層、Visual 層、`pydantic-settings`、`Faker` 工廠 |

### 實戰策略回饋紀錄（隨 `01`～`05` 逐階補齊）

- **Phase 1（`01-feature-based` / TodoMVC）實戰回饋**：
  - 外部連結不跨站導航擋 PR，改驗元素可見性與 `href` 屬性並歸入 Gate 3（`p2` / `regression`）。
  - 嚴禁將 `expect(...)` 放進 `if` 條件判斷；透過 `--strict-markers` 與四層閘門分離確保快篩 < 15 秒。
- **Phase 2（`02-classic-pom` / SauceDemo）實戰回饋**：
  - **認證隔離雙軌設計**：以 Session 級 `storage_state`（`.auth/standard_user.json`）加速所有業務測試（`authenticated_page`），同時保留乾淨未登入的 `login_page` 供正反向認證測試使用，避免登入 Cookie 污染登入測試。
  - **自訂 Test ID 屬性全域對齊**：若 SUT 使用 `data-test`（而非預設 `data-testid`），在 `conftest.py` 以 `playwright.selectors.set_test_id_attribute("data-test")` 一次對齊，保持所有 Page Object 定位器一致簡潔。
  - **靜態託管 SPA 深層路由 404 Fallback**：靜態託管 SPA 直接存取深層路徑（如 `/inventory.html`）時，伺服器可能先回傳 HTTP `404` 外殼再由前端 Router 接管；`BasePage.navigate()` 應提供 `check_http_ok=False` 選項並立即搭配核心 DOM Web-First Assertions（`expect_loaded()`）驗證，且 `conftest.py` 健康檢查應鎖定同源 `>= 500` 而非 `404`。
- **Phase 3（`03-vertical-slice` / OrangeHRM Demo）實戰回饋**：
  - **`pytest_plugins` + 零跨 Slice 耦合**：根目錄 `conftest.py` 僅以 `pytest_plugins` 載入 `shared.fixtures.auth_fixtures`；各業務切片（`auth`、`pim`、`leave`）彼此完全零匯入，驗證了「人類管 `shared/`、多個 Agent 並行開發不同 Slice」的可行性。
  - **共享公開資料庫抗污染**：面對全球共享 Demo 或共用 Staging DB，嚴禁寫死特定紀錄名稱；改為動態讀取首列現有 ID 再精準查詢，且負面測試資料必須符合欄位格式／長度限制（例如 OrangeHRM `Employee Id` 上限 10 字元，超長會誤觸 `422` 而非 `No Records Found`）。
  - **慢速 SPA 導航與 Strict Mode 防呆**：對載入較慢的遠端 SPA 改用 `wait_until="domcontentloaded"` 搭配較寬鬆的 `expect(..., timeout=15_000)`；面對部分匹配標題（如 `Leave` vs. `Leave List`）一律明確加上 `exact=True`。
- **Phase 4（`04-bdd-pytest` / SauceDemo BDD）實戰回饋**：
  - **BDD 導入取捨明確化**：與 `02-classic-pom` 同站對比驗證——BDD 的價值在跨職能活文件（PM / BA 直接審閱 `.feature`）；若團隊無非技術讀者，多維護一層 `step_defs/` 膠水碼會增加成本，應優先選用 `02` 或 `03`。
  - **Gherkin Tag 與 `--strict-markers` 整合**：`.feature` 內標記的 `@smoke`、`@p0`、`@p1` 會直接轉為 Pytest Markers 並受 `--strict-markers` 檢查，讓 BDD 套件也能無縫接軌三層執行閘門。
  - **薄層 Step Definitions + `pytest_bdd_step_error` Hook**：嚴格禁止在 Step Definitions 塞入裸定位器，並於 `conftest.py` 掛上 `pytest_bdd_step_error` 印出 `Feature / Scenario / Step` 脈絡以加速除錯。
- **Phase 5（`05-enterprise-multilayer` / Practice Software Testing）實戰回饋（測試金字塔定稿）**：
  - **跨 Origin `page.route()` 必帶 CORS 標頭**：前後端分屬不同子網域（`practicesoftwaretesting.com` vs. `api.practicesoftwaretesting.com`）時，Mock 回應須明確帶入 `access-control-allow-origin: *`，否則瀏覽器會因 CORS 攔截假資料。
  - **智慧健康監聽區分「真 5xx」與「刻意 Mock 500」**：在 `conftest` / Fixture 依據 `@pytest.mark.ui` 判斷是否為刻意注入 `500` 的容錯測試——對非預期 `5xx` 嚴格失敗，對 Mock 500 測試則改為專注把關「零未捕獲 JS `pageerror`」。
  - **API 真值驅動精簡 E2E + `Faker` 無碰撞工廠**：E2E 不再寫死商品名稱與價格，先由 `APIRequestContext` 取即時真值再驗證 UI 詳情一致性；並以 `pydantic-settings` 管控多環境參數。
  - **視覺回歸基準圖穩定化**：鎖定 Viewport（`1280x720`）、停用動畫（`animations="disabled"`）、Mock 背景商品防版面高度漂移，並透過 `--update-snapshots` 於 Docker Linux 容器內統一產生與比對基準圖。

---

## 4. 實戰落地工具鏈：`qa-onboarding-agent/`（Start → End CUJ）

上述四階段管線與 `01`～`05` 實戰策略已整合實作於 [`qa-onboarding-agent/`](../qa-onboarding-agent/)（詳細架構規格請見 [`docs/specs/qa-onboarding-agent-spec.md`](./specs/qa-onboarding-agent-spec.md)），完整打通 **Start（Target URL）→ Stage 0–1 探勘 → Stage 2 策略選型＋HITL → Stage 3 範本生成 → Stage 4 自癒驗證 → End（CI-Ready 交付）**：

| 實作元件 | 對應職責 | 輸入契約 | 輸出契約 |
| :--- | :--- | :--- | :--- |
| **`tools/explorer.py`** | 依探勘劇本執行 `aria_snapshot()` 安全走迷宮、動態路由去重與驗證牆停損 | `--url`, `--profile`, `--storage-state?`, `--max-depth`, `--max-pages` | `discovery_report.md`, `discovery_signals.json` |
| **`tools/router.py`** | 讀取 `discovery_signals.json` 與 YAML 規則，確定性輸出策略 Profile、`01`～`05` 範本與各階段模型分級 | `--signals`, `--provider` | `routing_decision.md` |
| **`skills/qa-onboarding/SKILL.md`** | 編排 Stage 0 → 4 完整 Agent SOP（含 HITL 審閱、範本產碼與最多 3 次防作弊自癒） | 探勘與路由產物＋核准之 `test_plan.md` | CI-Ready `test_smoke.py` / `test_essential.py` 與 `onboarding_summary.md` |

> 註：初期構想的「3 顆獨立 Skill 藍圖草稿」已整合為上述 CLI + Skill 工具鏈，歷史規劃紀錄留存於 [`docs/deprecate/2027-01-01-ai-qa-0-to-1-bootstrap-plan.md`](./deprecate/2027-01-01-ai-qa-0-to-1-bootstrap-plan.md)。

---

## 5. 人類 2 分鐘 Review AI 測試檢核清單

當 AI Agent 跑完 Self-Verify 交卷時，人類只需快速檢查以下 6 點即可安心合併：

1. **斷言有測到「狀態變化」嗎？**（避免只寫 `click()` 沒寫 `expect(...)`，或像 `if expect(...):` 這類邏輯錯誤）
2. **Locator 是韌性定位器嗎？**（優先 `get_by_role` / `get_by_label` / `get_by_placeholder` / `get_by_test_id`，拒絕脆弱 CSS / XPath）
3. **沒有 `time.sleep()` 或硬等嗎？**（全面使用 Playwright Auto-waiting 與 Web-First Assertions）
4. **測試彼此隔離、不依賴外部不穩定站台嗎？**（外部連結驗 `href`、資料獨立或由 API/Factory 產生）
5. **Marker 標得對嗎？**（有區分 `p0` / `p1` / `p2` 與功能標籤，不會讓低優先級測試拖慢 Gate 1）
6. **有守住該子專案的架構邊界嗎？**（例如 `01` 不亂建 `pages/`，`03` 不亂改 `shared/`）
