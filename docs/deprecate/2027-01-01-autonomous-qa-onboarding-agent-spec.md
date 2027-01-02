> [!NOTE]
> **已封存（Archived）**：本文件為 2027-01-01 初期設計快照（包含 `03`/`05` 尚未建置前的過渡降級說明與歷史 Todo List）。最新現行規格請參閱 [`docs/specs/qa-onboarding-agent-spec.md`](../specs/qa-onboarding-agent-spec.md)。

# 設計規格書（初期規劃快照）：AI 驅動的 Playwright 0 到 1 自動化測試快速導入引擎（Autonomous QA Onboarding Agent）

- **日期**：2027-01-01
- **定位**：基於 **Playwright (Python / Pytest)** 的 Build-Time AI 自動化測試導入引擎（`qa-onboarding-agent/`）
- **適用對象**：單人工作室 → 小團隊 + AI Agent 員工
- **相關文件**：
  - 會議背景紀錄：[2027-01-01-ai-qa-0-to-1-bootstrap-plan.md](./2027-01-01-ai-qa-0-to-1-bootstrap-plan.md)
  - 現行正式規格：[docs/specs/qa-onboarding-agent-spec.md](../specs/qa-onboarding-agent-spec.md)
  - 跨專案測試策略標準：[docs/test-strategy-and-ai-workflow.md](../test-strategy-and-ai-workflow.md)
  - AI Agent 硬性執行護欄：[AGENTS.md](../../AGENTS.md)

---

## 1. 專案背景與目標

為了因應快速 POC 與 0 到 1 產品部署的節奏，打造一套基於 **Playwright (Python / Pytest)** 的自動化測試快速導入引擎。

核心目標是：**在收到任意一個待測網頁系統（SUT）時，系統能透過確定性探勘工具、量化策略與模型路由規則、黃金範本生成與閉環自我驗證，在短時間內交付第一套「真的能跑過、零 Runtime Token 成本、可直接進 CI」的 Smoke + Essential Pytest 測試套件。**

---

## 2. 歷史過渡設計註記（現已由 `01`～`05` 全量解鎖取代）

- 初期 POC 階段因 `03-vertical-slice`、`04-bdd-pytest`、`05-enterprise-multilayer` 尚未建置，原設計於 Stage 2a 預留「若選中尚未建置之 `03`/`05`，自動降級至 `tier2_pom_auth`」機制。
- 自 Phase 5 完成五套黃金範本並於 Phase 8 落地後，`specs/strategy_routing.yaml` 已全面解鎖 `01`～`05` 全部模板（僅於無登入態且遇到 Auth Wall 時觸發 80/20 防呆降級至 `public-smoke-only`）。

---

## 3. 歷史實作順序與 Todo List（全數完成）

> **策略調整說明**：與其在 `02`～`05` 尚未建置前硬寫過渡降級程式碼，本專案改採**「先逐一打通 `01`～`05` 測試框架並在實作過程中持續回饋補齊 Test Strategy → 再於 Phase 8 一次補上完整 CUJ（Start → End）導入管線」**，讓最終串接時可直接掛載全部 5 套經過實戰驗證的黃金範本。

- [x] **Phase 1 & 1.5（已完成）**：`01-feature-based` 最小閉環、跨專案策略指南、`AGENTS.md`、本規格書與 `qa-onboarding-agent/specs/` 雙模式 YAML 路由設定
- [x] **Phase 2 ~ 5（已完成 — `01`～`05` 五套測試框架完備並同步定稿 Test Strategy）**：
  - [x] `02-classic-pom`（SauceDemo）→ 已補齊 POM / `storage_state` / SPA 404 Fallback 策略並校準 `tier2_pom_auth.py`
  - [x] `03-vertical-slice`（OrangeHRM）→ 已完成多模組垂直切片實戰並補齊策略回饋
  - [x] `04-bdd-pytest`（SauceDemo BDD）→ 已完成 Gherkin BDD + POM 實戰並補齊跨職能取捨策略
  - [x] `05-enterprise-multilayer`（Practice Software Testing）→ 已完成 4 層測試金字塔並定稿完整策略
- [x] **Phase 6 ~ 7（已完成 — 容器化與跨平台驗證）**：完成 Docker 隔離執行與 Linux 視覺回歸基準驗證
- [x] **Phase 8（已完成 — 完整 CUJ：`Start → End` 自動化導入引擎）**：
  - [x] 實作 `tools/explorer.py`（Stage 0–1 探勘）與 `tools/router.py`（Stage 2a 路由，直接支援完整 `01`～`05` 模板）
  - [x] 實作 `skills/qa-onboarding/SKILL.md`（編排 Start → Stage 0 → 1 → 2 HITL → 3 → 4 → End 完整 CUJ）
  - [x] 於 TodoMVC、SauceDemo、OrangeHRM、Practice Software Testing 完成實站基準驗收（18 passed in 4.56s，0 warnings）
