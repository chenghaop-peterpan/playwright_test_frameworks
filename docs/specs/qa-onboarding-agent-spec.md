# 架構規格書：Autonomous QA Onboarding Agent（0 → 1 自動化測試快速導入引擎）

- **對應子專案**：[`qa-onboarding-agent/`](../../qa-onboarding-agent/)
- **狀態**：✅ 已落地並通過四大示範站基準驗收
- **相關文件**：
  - SSOT 正式測試策略規格：[`docs/specs/test-strategy-spec.md`](./test-strategy-spec.md)
  - 跨專案測試策略與工作流：[`docs/test-strategy-and-ai-workflow.md`](../test-strategy-and-ai-workflow.md)
  - AI Agent 硬性執行護欄：[`AGENTS.md`](../../AGENTS.md)
  - 歷史規劃快照：[`docs/deprecate/2027-01-01-autonomous-qa-onboarding-agent-spec.md`](../deprecate/2027-01-01-autonomous-qa-onboarding-agent-spec.md)

---

## 1. 專案目標

打造一套基於 **Playwright (Python / Pytest)** 的 **Build-Time AI** 自動化測試導入引擎：收到任意待測網頁系統（SUT）入口網址後，透過確定性探勘工具、量化策略與模型路由、黃金範本生成與閉環自我驗證，在短時間內交付第一套「**真的能跑過、零 Runtime Token 成本、可直接進 CI**」的 Smoke + Essential Pytest 測試套件。

---

## 2. 開源生態調研與差異化設計定位

### 2.1 市面公開資源比較

| 類別 | 代表專案 / 工具 | 核心做法 | 針對的問題與限制 |
| :--- | :--- | :--- | :--- |
| **Playwright 官方 Test Agents** | `npx playwright init-agents`<br/>(`planner` / `generator` / `healer`) | 以 `seed.spec.ts` 初始化狀態，透過 Markdown 計畫驅動三角色產碼與自癒 | 以 **TypeScript (`@playwright/test`)** 為主，Python/Pytest 原生支援薄弱；無模型分級路由與多架構模板自動選型 |
| **Playwright 官方雙介面** | `microsoft/playwright-mcp`<br/>`microsoft/playwright-cli` | MCP 暴露 ARIA Snapshot 互動工具；CLI + Skills 主打 Coding Agent 低 Token 呼叫 | 驗證了 **CLI + Skills 比純 MCP 更省 Token**；但本身只提供瀏覽器操作能力，不含測試策略選型與交付管線 |
| **開源自主 QA 掃描／多 Agent** | `iklymchuk/autonomous-qa-agent`<br/>`MyNameIsEdi/open-qa`<br/>`bug0inc/qa-agent`、`klikagent` | 探索網頁產出掃描報告、多 Agent 協作或 Explorer/Writer 分工 | 偏 JS/TS 生態或一次性無腳本掃描報告，缺乏 Python/Pytest 專案結構交付與防斷言弱化紅線 |
| **Python 執行期自癒庫** | `ai-playwright-framework`<br/>`ForkablePlaywrightSelfHealer` | 測試執行期 Locator 失敗時以啟發式規則＋LLM 即時補救 | 僅解決「已有測試的執行期修 Locator」，缺乏從未知 URL 出發的 0 → 1 探勘與策略導入 |
| **Runtime AI 測試框架** | `antiwork/shortest`<br/>`browserbase/stagehand`<br/>`web-infra-dev/midscene` | 每次執行測試都呼叫 LLM / VLM 動態解析畫面與操作 | 屬於 **Runtime AI**：每次跑 CI 都需支付 LLM Token，速度較慢且具非確定性 |

### 2.2 我們借鏡的 3 項業界實踐
1. **`Seed` 初始化模式**（借鏡 Playwright 官方 Test Agents）：將 `storage_state.json` 登入態載入與同源健康監聽封裝進 `conftest_template.py`，讓探勘與生成共用一致起點。
2. **Explorer/Planner → Generator → Healer 角色分工**（借鏡官方 Test Agents 與 `klikagent`）：將「觀察頁面」、「規劃策略」、「套範本寫碼」與「失敗除錯」解耦，大幅降低幻覺與 Token 消耗。
3. **低 Token CLI 優先、必要時可選搭 MCP**（借鏡 `microsoft/playwright-cli` 哲學）：主力探勘由輕量 Python CLI（`tools/explorer.py`）執行；僅在極複雜互動表單時選擇性搭配 `@playwright/mcp` 補強。

### 2.3 本設計的 4 大差異化定位
1. **Build-Time AI（0 Runtime Token）**：AI 只在 0 → 1 導入與失敗修復時介入，最終產出可在 CI 高速、免費、確定性執行的純 Python Playwright 測試。
2. **Python / Pytest 一等公民**：完整補齊微軟官方 Test Agents 在 Python 生態的空白。
3. **兩段式量化策略路由＋`01`～`05` 全量黃金範本**：依探勘量化訊號決定最合適的架構策略（遇到未授權登入牆自動 80/20 防呆降級），不將所有系統硬塞進單一扁平結構。
4. **顯式模型分級＋防作弊自癒護欄**：透過 `model_routing.yaml` 控制各階段成本與失敗升級；硬性禁止弱化 `expect(...)` 斷言，真 SUT Bug 誠實標記 `@pytest.mark.xfail`。

---

## 3. 適用範圍與 80/20 邊界

- **80% 目標覆蓋區（主力）**：標準 DOM 架構的網頁系統（SSR / SPA，如 React、Vue、Next.js）、電商網站、內容平台、一般 SaaS 後台與 CRUD 表單。
- **20% 邊界排除 / 降級區**：強反爬蟲驗證（Cloudflare Turnstile / CAPTCHA）、複雜第三方 SSO / 2FA、重度 Canvas / WebGL 互動畫面、多層嵌套 iframe。
  - **防呆規則**：偵測到 CAPTCHA 或無法繞過的驗證牆時，系統必須**主動暫停並回報**，或自動降級為「僅測試公開頁面（`public-smoke-only`）」，嚴禁無限重試消耗 Token。

---

## 4. 雙模式設定檔與核心元件

採 **雙模式相容架構**：支援 IDE Agent Skill（`skills/qa-onboarding/SKILL.md`）+ Python CLI 工具，同時將模型與策略路由抽離為標準 YAML 設定檔，可直接銜接獨立 CLI / CI 呼叫 LLM API：

- `specs/strategy_spec.md`：Smoke vs. Essential 分類標準、80/20 邊界、Read-Only 安全原則、Same-Origin 嚴格健康檢查與防斷言弱化紅線。
- `specs/model_routing.yaml`：抽象能力分級（`fast` / `balanced` / `reasoning`）＋ Stage 4 失敗升級規則 ＋ 可替換 Provider 映射表（`antigravity_subagent` / `gemini_api` / `openai_api`）。
- `specs/strategy_routing.yaml`：3 種探勘劇本、5 條量化訊號判定規則，以及全數解鎖之 `01`～`05` 黃金範本映射。
- `specs/templates/`：內建 `conftest_template.py`、`tier1_feature_based.py`（`01`）與 `tier2_pom_auth.py`（`02`），並可對應至 Monorepo 完整 `03`～`05` 架構。

---

## 5. 端對端流程圖與 Stage 0 → Stage 4 說明

```mermaid
flowchart TD
    In["Inputs:<br/>Target URL + storage_state.json?"] --> S0

    subgraph Configs["雙模式標準設定檔（Skill 與獨立 CLI 共用）"]
        MR["specs/model_routing.yaml<br/>fast / balanced / reasoning + Escalation"]
        SR["specs/strategy_routing.yaml<br/>探勘劇本 + 量化規則 + 01~05 模板映射"]
        TMPL["specs/templates/ & Monorepo 01~05<br/>Seed conftest + 5 套黃金範本"]
    end

    S0["Stage 0：探勘劇本選用<br/>public-spa | auth-gated | ui-api-dual"] --> S1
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

1. **Stage 0（探勘劇本選用）**：依入口網址與是否提供 `storage_state.json`，挑選 `public-spa`、`auth-gated` 或 `ui-api-dual`（支援 `auto` 自動偵測）。
2. **Stage 1（Hybrid 探勘 — `tools/explorer.py` + `fast` 模型）**：以 Playwright 1.66+ `page.locator("body").aria_snapshot()` 取得精簡 YAML Accessibility Tree，進行有界同源 BFS（`max_depth=2`、`max_pages=10`）、動態數字／UUID／ULID 路徑去重、破壞性連結過濾與 CAPTCHA／登入牆停損，輸出 `discovery_report.md` 與 `discovery_signals.json`。
3. **Stage 2（兩段式策略選型與 HITL — `tools/router.py` + `reasoning` 模型）**：Stage 2a 依量化訊號確定性選定策略 Profile（`public-smoke-only`、`api-plus-e2e`、`modular-vertical-slice`、`saas-core-e2e`、`poc-light`）與 `01`～`05` 模板；Stage 2b 產出 `test_plan.md` 並於 HITL 暫停等待人類核准。
4. **Stage 3（範本驅動產碼 — `fast` / `balanced` 模型）**：套用選定範本與 `conftest_template.py`，嚴守韌性 Locator 優先序與 Web-First Assertions。
5. **Stage 4（閉環自癒驗證 — `balanced` → `reasoning` 升級）**：自動執行 `uv run pytest`（上限 3 次重試，Retry 2～3 自動升級 `reasoning`）；嚴禁弱化斷言，真 SUT Bug 標記 `@pytest.mark.xfail(reason="SUT bug: ...", strict=False)`，最終輸出 `onboarding_summary.md` 與 CI-Ready 測試套件。

> 實際執行方式、目錄結構與四大示範站實測 Benchmark，請參閱 [`qa-onboarding-agent/README.md`](../../qa-onboarding-agent/README.md)。
