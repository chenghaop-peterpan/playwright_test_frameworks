# 設計規格書：AI 驅動的 Playwright 0 到 1 自動化測試快速導入引擎（Autonomous QA Onboarding Agent）

- **日期**：2027-01-01
- **定位**：基於 **Playwright (Python / Pytest)** 的 Build-Time AI 自動化測試導入引擎（`qa-onboarding-agent/`）
- **適用對象**：單人工作室 → 小團隊 + AI Agent 員工
- **相關文件**：
  - 會議背景紀錄：[2027-01-01-ai-qa-0-to-1-bootstrap-plan.md](./2027-01-01-ai-qa-0-to-1-bootstrap-plan.md)
  - 跨專案測試策略標準：[docs/test-strategy-and-ai-workflow.md](../test-strategy-and-ai-workflow.md)
  - AI Agent 硬性執行護欄：[AGENTS.md](../../AGENTS.md)

---

## 1. 專案背景與目標

為了因應快速 POC 與 0 到 1 產品部署的節奏，打造一套基於 **Playwright (Python / Pytest)** 的自動化測試快速導入引擎。

核心目標是：**在收到任意一個待測網頁系統（SUT）時，系統能透過確定性探勘工具、量化策略與模型路由規則、黃金範本生成與閉環自我驗證，在短時間內交付第一套「真的能跑過、零 Runtime Token 成本、可直接進 CI」的 Smoke + Essential Pytest 測試套件。**

---

## 2. 開源生態調研與差異化設計定位（為什麼我們針對不同問題而設計）

在正式建置 POC 之前，我們橫向盤點了 Playwright 官方與開源社群的 AI QA 生態，明確劃出「**值得借鏡的設計**」與「**本系統獨有的差異化護城河**」：

### 2.1 市面公開資源比較

| 類別 | 代表專案 / 工具 | 核心做法 | 針對的問題與限制 |
| :--- | :--- | :--- | :--- |
| **Playwright 官方 Test Agents** | `npx playwright init-agents`<br/>(`planner` / `generator` / `healer`) | 以 `seed.spec.ts` 初始化狀態，透過 Markdown 計畫驅動三角色產碼與自癒 | 以 **TypeScript (`@playwright/test`)** 為主，Python/Pytest 原生支援薄弱；無模型分級路由與多架構模板自動選型 |
| **Playwright 官方雙介面** | `microsoft/playwright-mcp`<br/>`microsoft/playwright-cli` | MCP 暴露 ARIA Snapshot 互動工具；CLI + Skills 主打 Coding Agent 低 Token 呼叫 | 驗證了 **CLI + Skills 比純 MCP 更省 Token**；但本身只提供瀏覽器操作能力，不含測試策略選型與交付管線 |
| **開源自主 QA 掃描／多 Agent** | `iklymchuk/autonomous-qa-agent`<br/>`MyNameIsEdi/open-qa`<br/>`bug0inc/qa-agent`、`klikagent` | 探索網頁產出掃描報告、多 Agent 協作或 Explorer/Writer 分工 | 偏 JS/TS 生態或一次性無腳本掃描報告，缺乏 Python/Pytest 專案結構交付與防斷言弱化紅線 |
| **Python 執行期自癒庫** | `ai-playwright-framework`<br/>`ForkablePlaywrightSelfHealer` | 測試執行期 Locator 失敗時以啟發式規則＋LLM 即時補救 | 僅解決「已有測試的執行期修 Locator」，缺乏從未知 URL 出發的 0 → 1 探勘與策略導入 |
| **Runtime AI 測試框架** | `antiwork/shortest`<br/>`browserbase/stagehand`<br/>`web-infra-dev/midscene` | 每次執行測試都呼叫 LLM / VLM 動態解析畫面與操作 | 屬於 **Runtime AI**：每次跑 CI 都需支付 LLM Token，速度較慢且具非確定性 |

### 2.2 我們借鏡的 3 項業界實踐
1. **`Seed` 初始化模式**（借鏡 Playwright 官方 Test Agents）：將 `storage_state.json` 登入態載入與同源健康監聽封裝進標準 `conftest_template.py`，讓探勘與生成共用一致起點。
2. **Explorer/Planner → Generator → Healer 三段角色分工**（借鏡官方 Test Agents 與 `klikagent`）：將「觀察頁面」、「規劃策略」、「套範本寫碼」與「失敗除錯」解耦，大幅降低幻覺與 Token 消耗。
3. **低 Token CLI 優先、必要時可選搭 MCP**（借鏡 `microsoft/playwright-cli` 哲學）：主力探勘由輕量 Python CLI（`tools/explorer.py`）執行；僅在極複雜互動表單時選擇性搭配 `@playwright/mcp` 補強。

### 2.3 本設計針對不同問題打造的 4 大差異化定位
1. **Build-Time AI（交付確定性、0 Runtime Token 的標準 Pytest 碼）**：AI 只在 0 → 1 導入與失敗修復時介入，最終產出可在 CI 高速、免費、確定性執行的純 Python Playwright 測試。
2. **Python / Pytest 一等公民**：直接補齊微軟官方 Test Agents 在 Python 生態的空白。
3. **兩段式量化策略路由＋多架構黃金範本自動降級**：依探勘量化訊號決定 `01`～`05` 架構策略（未建置模板自動降級並於 HITL 提示升級路線），不將所有系統都塞進單一扁平檔案。
4. **顯式模型分級＋防作弊自癒護欄**：透過 `model_routing.yaml` 控制各階段成本與失敗升級；硬性禁止弱化 `expect(...)` 斷言，真 SUT Bug 誠實標記 `@pytest.mark.xfail`。

---

## 3. 適用範圍與 MVP 邊界（80/20 法則）

- **80% 目標覆蓋區（MVP 主力）**：標準 DOM 架構的網頁系統（SSR / SPA，如 React、Vue、Next.js）、電商網站、內容平台、一般 SaaS 後台與 CRUD 表單。
- **20% 邊界排除 / 降級區**：強反爬蟲驗證（Cloudflare Turnstile / CAPTCHA）、複雜第三方 SSO / 2FA、重度 Canvas / WebGL 互動畫面、多層嵌套 iframe。
  - **防呆規則**：若在探勘階段偵測到 CAPTCHA 或無法繞過的驗證牆，系統必須**主動暫停並回報**，或自動降級為「僅測試公開頁面（Public Routes）」，嚴禁無限重試消耗 Token。

---

## 4. 系統架構與雙模式設定（Inputs & Configs）

採 **雙模式相容架構**：現階段以「IDE Agent Skill + Python CLI 工具」跑通，同時將模型與策略路由抽離為標準 YAML 設定檔，未來可直接接獨立 Python CLI / CI 呼叫 LLM API。

1. **任務輸入（Per-Target Inputs）**：
   - `Target URL`：待測系統入口網址。
   - （選填）`storage_state.json` 或 `.env`：預先登入的 Cookie / Session 狀態（已列入 `.gitignore` 嚴防機密外洩）。
2. **治理設定檔（`specs/`）**：
   - `specs/strategy_spec.md`：Smoke vs. Essential 分類標準、80/20 邊界、Read-Only 安全原則、Same-Origin 嚴格健康檢查與防斷言弱化紅線。
   - `specs/model_routing.yaml`：抽象能力分級（`fast` / `balanced` / `reasoning`）＋ Stage 4 失敗升級規則 ＋ 可替換 Provider 映射表（`antigravity_subagent` / `gemini_api` / `openai_api`）。
   - `specs/strategy_routing.yaml`：3 種探勘劇本、5 條量化訊號判定規則，以及 `01`～`05` 模板可用表與自動降級映射。
   - `specs/templates/`：內建 `conftest_template.py`（Seed + Same-Origin 5xx/`pageerror` 監聽）、`tier1_feature_based.py`（`01`）與 `tier2_pom_auth.py`（`02`）。

---

## 5. 端對端流程圖與 Stage 0 → Stage 4 完整說明

```mermaid
flowchart TD
    In["Inputs:<br/>Target URL + storage_state.json?"] --> S0

    subgraph Configs["雙模式標準設定檔（Skill 與未來獨立 CLI 共用）"]
        MR["specs/model_routing.yaml<br/>fast / balanced / reasoning + Escalation"]
        SR["specs/strategy_routing.yaml<br/>探勘劇本 + 量化規則 + 01~05 降級表"]
        TMPL["specs/templates/<br/>conftest_template.py<br/>tier1_feature_based.py / tier2_pom_auth.py"]
    end

    S0["Stage 0：探勘劇本選用<br/>Public SPA | Auth-Gated | UI+API Dual"] --> S1
    S1["Stage 1：Hybrid 探勘 (Explorer)<br/>tools/explorer.py (aria_snapshot) + fast 模型"] --> GateBot{"CAPTCHA / 反爬 /<br/>未授權登入牆？"}

    GateBot -- "完全阻擋" --> Stop["主動停損回報（禁無限重試）"]
    GateBot -- "降級公開頁 / 正常通過" --> Sig["workspace/&lt;slug&gt;/<br/>discovery_report.md + discovery_signals.json"]

    Sig --> S2A["Stage 2a：確定性策略與範本選型<br/>tools/router.py 讀 strategy_routing.yaml"]
    SR -.-> S2A
    S2A --> S2B["Stage 2b：測試計畫編排 (Planner)<br/>[模型: reasoning] → test_plan.md"]
    MR -.-> S2B

    S2B --> HITL{"HITL 人工審閱 (1~2 min)"}
    HITL -- "微調" --> S2B
    HITL -- "核准" --> S3

    S3["Stage 3：範本驅動產碼 (Generator)<br/>[模型: fast / balanced] 套用選定範本與 Seed conftest"] --> S4
    TMPL -.-> S3

    S4["Stage 4：閉環自癒驗證 (Healer)<br/>uv run pytest [retry 1: balanced → retry 2~3: reasoning]<br/>禁弱化斷言｜真 Bug 標 xfail"] --> Out["交付 CI-Ready tests/<br/>＋ workspace/&lt;slug&gt;/onboarding_summary.md"]
```

### Stage 0：探勘劇本選用（Discovery Profile Selection）
依入口網址與是否提供 `storage_state.json`，挑選 `public-spa`、`auth-gated` 或 `ui-api-dual` 探勘劇本，將「如何安全探索系統」與「後續測試策略」解耦。

### Stage 1：Hybrid 策略性探勘（Explorer — `tools/explorer.py` + `fast` 模型）
- 使用 Playwright 1.66+ 官方現代 **`page.locator("body").aria_snapshot()`** 取得精簡 YAML Accessibility Tree（取代已移除之 `page.accessibility`，亦不傳送龐大 Raw HTML）。
- 進行有界同源 BFS（預設 `max_depth=2`、`max_pages=10`），過濾外部連結與破壞性語意連結（`logout`、`delete`、`checkout` 等），並將查詢參數與數字／UUID 路徑去重避免無限分頁。
- 偵測 CAPTCHA / Turnstile / Anti-Bot 時主動暫停停損；偵測到未授權登入牆則降級為公開路由探索並提示補上 `storage_state.json`。
- 產出 `workspace/<target-slug>/discovery_report.md` 與量化指標 `discovery_signals.json`。

### Stage 2：兩段式策略選型、計畫對齊與人工確認（Planner — `tools/router.py` + `reasoning` 模型 + HITL）
- **Stage 2a（確定性選型）**：`tools/router.py` 讀取 `discovery_signals.json` 與 `specs/strategy_routing.yaml`，依量化訊號匹配 5 種策略 Profile（`public-smoke-only`、`api-plus-e2e`、`modular-vertical-slice`、`saas-core-e2e`、`poc-light`）與目標模板；若選中尚未建置之 `03`/`05`，自動降級至 `tier2_pom_auth` 並記錄升級建議。
- **Stage 2b（高推理計畫編排）**：固定以 `reasoning` 模型產出 `workspace/<target-slug>/test_plan.md`，切分 **Smoke Test（廣度、快、唯讀）** 與 **1～3 條 Essential Test（核心商業路徑）**。
- **HITL 關卡**：產出 `test_plan.md` 後強制暫停 1～2 分鐘等待人類審閱與核准。

### Stage 3：範本驅動程式碼生成（Generator — `fast` / `balanced` 模型）
- 嚴格套用選定的黃金範本與 `conftest_template.py`（Same-Origin 嚴格攔截 `5xx` 與 `pageerror`，第三方雜訊僅 Warning，支援 `HEALTH_ALLOWLIST`）。
- 嚴守 Locator 優先序（`get_by_role` ＞ `get_by_label` ＞ `get_by_placeholder` ＞ `get_by_test_id`）與 Web-First Assertions（`expect(...)`），嚴禁絕對 XPath、`time.sleep()` 與 `if expect(...):`。

### Stage 4：閉環自我驗證與修復（Healer — `balanced` → `reasoning` 模型升級）
- 自動執行 `uv run pytest`，上限 **3 次重試**（Retry 1 使用 `balanced`；Retry 2～3 自動升級 `reasoning`）。
- **No Assertion Weakening**：嚴禁透過刪除或放寬 `expect(...)` 硬湊綠燈。
- **誠實分流**：確認為 SUT 真 Bug 時保留原始斷言並標記 `@pytest.mark.xfail(reason="SUT bug: ...", strict=False)`，最終輸出 `workspace/<target-slug>/onboarding_summary.md` 與 CI-Ready 測試套件。

---

## 6. POC 專案目錄結構與演進路線

```text
qa-onboarding-agent/
├── specs/
│   ├── strategy_spec.md              # 測試策略說明書（80/20、安全與自癒紅線）
│   ├── model_routing.yaml            # 抽象模型分級、失敗升級與 Provider 映射
│   ├── strategy_routing.yaml         # 探勘劇本、量化策略規則與範本降級表
│   └── templates/
│       ├── conftest_template.py      # Seed + Same-Origin 健康監聽 Fixture 範本
│       ├── tier1_feature_based.py    # 黃金範本 1（對應 01-feature-based）
│       └── tier2_pom_auth.py         # 黃金範本 2（對應 02-classic-pom）
├── tools/
│   ├── explorer.py                   # Stage 1 Hybrid 探勘 CLI（aria_snapshot + 有界 BFS）
│   └── router.py                     # Stage 2a & 模型路由確定性引擎
├── skills/
│   └── qa-onboarding/
│       └── SKILL.md                  # 完整 4 階段 Agent Skill SOP
├── workspace/
│   └── todomvc/                      # 開箱示範工作區（實跑產物留存）
├── tests/
│   ├── conftest.py
│   ├── test_explorer_unit.py         # explorer.py 離線單元測試
│   ├── test_router_unit.py           # router.py 離線單元測試
│   ├── test_smoke.py                 # TodoMVC 端對端 Smoke Test
│   └── test_essential.py             # TodoMVC 端對端 Essential Test
├── .python-version
├── pyproject.toml
├── uv.lock
└── README.md
```

### 實作順序與 Todo List（先完善 `01`～`05` 框架＋策略 → 再串接 CUJ `Start → End`）

> **策略調整說明**：與其在 `02`～`05` 尚未建置前硬寫過渡降級程式碼，本專案改採**「先逐一打通 `01`～`05` 測試框架並在實作過程中持續回饋補齊 Test Strategy → 再於 Phase 8 一次補上完整 CUJ（Start → End）導入管線」**，讓最終串接時可直接掛載全部 5 套經過實戰驗證的黃金範本。

- [x] **Phase 1 & 1.5（已完成）**：`01-feature-based` 最小閉環、跨專案策略指南、`AGENTS.md`、本規格書與 `qa-onboarding-agent/specs/` 雙模式 YAML 路由設定
- [x] **Phase 2 ~ 5（已完成 — `01`～`05` 五套測試框架完備並同步定稿 Test Strategy）**：
  - [x] `02-classic-pom`（SauceDemo）→ 已補齊 POM / `storage_state` / SPA 404 Fallback 策略並校準 `tier2_pom_auth.py`
  - [x] `03-vertical-slice`（OrangeHRM）→ 已完成多模組垂直切片實戰並補齊策略回饋
  - [x] `04-bdd-pytest`（SauceDemo BDD）→ 已完成 Gherkin BDD + POM 實戰並補齊跨職能取捨策略
  - [x] `05-enterprise-multilayer`（Practice Software Testing）→ 已完成 4 層測試金字塔並定稿完整策略
- [x] **Phase 6 ~ 7（已完成 — 容器化與跨平台驗證）**：完成 Docker 隔離執行與 Linux 視覺回歸基準驗證
- [ ] **Phase 8（👉 Next Up — 補上完整 CUJ：`Start → End` 自動化導入引擎）**：
  - [ ] 實作 `tools/explorer.py`（Stage 0–1 探勘）與 `tools/router.py`（Stage 2a 路由，直接支援完整 `01`～`05` 模板）
  - [ ] 實作 `skills/qa-onboarding/SKILL.md`（編排 Start → Stage 0 → 1 → 2 HITL → 3 → 4 → End 完整 CUJ）
  - [ ] 於 TodoMVC、SauceDemo、OrangeHRM、Practice Software Testing 跑通端對端 CUJ 驗收，並選配獨立 LLM API Runner（CI 無人值守模式）
