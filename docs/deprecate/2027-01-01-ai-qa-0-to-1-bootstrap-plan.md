> [!NOTE]
> **已封存（Archived）**：本文件為專案初期（2027-01-01）架構規劃會議紀錄與早期 3-Skill 藍圖草稿。所有落地步驟（Step 1 ~ Step 9）均已完成，且 3-Skill 構想已整合實作為 [`qa-onboarding-agent/`](../../qa-onboarding-agent/)。現行工作流請參閱 [`docs/test-strategy-and-ai-workflow.md`](../test-strategy-and-ai-workflow.md)。

# 會議決策紀錄：AI QA 0 → 1 快速部署引擎與測試策略規劃

- **日期**：2027-01-01
- **背景與角色**：從單人工作室出發，逐步過渡至「**小團隊 + AI Agent 員工**」協作模式
- **核心目標**：建立一套可快速部署於任意未知待測系統（SUT）的標準化流程，目標在**數小時內完成從 0 → 1 可執行的 Playwright 自動化測試系統**，同時降低維護負擔（Loading）並提升產能

---

## 1. 核心共識與優先序決議

### 決議一：三支柱的重要性排序與落地順序
在 AI 輔助開發時代，三者的長期價值排序明確為：

> **測試策略（最重要） ＞ Playwright 框架設計（第二） ＞ Playwright 語法（最低）**

- **測試策略（人類核心護城河）**：決定「測什麼、不測什麼、測在哪一層（API / Mock UI / E2E / Visual）、何時觸發」，直接決定未來一年的維護成本；AI 不了解商業風險與發版容忍度，必須由人主導。
- **Playwright 框架（人與 Agent 並行協作的護欄）**：決定團隊與多個 Agent 員工是否能並行開發而不互相衝突、前端改版時的修改半徑是否可控。
- **Playwright 語法（90% 交給 AI）**：不需死背 API，但人類必須具備 **10% 審稿與防呆能力**（看得懂 Locator 韌性、Web-First Assertions、測試隔離與 Playwright Trace 除錯）。

**落地順序（V 字型路線）**：先掌握 10% 語法防呆感（已完成 `01-feature-based` 骨架）→ 立刻定下測試策略與 AI 規範 → 以框架切分人與 Agent 邊界 → 讓 AI 批次產出 90% 測試碼並自行驗證。

---

### 決議二：引入 Agent 員工當下，即適用「多人維護架構」
- 「1 個人 + 3 個並行 Agent」面臨的工程痛點（Git Merge 衝突、Context 污染、重複造輪子、測試資料互踩）與 4 人工程團隊高度一致。
- 因此本 Monorepo 的 `01`～`05` 架構演進定位重新定錨如下：
  - **`01-feature-based`**：極簡起步與最小閉環驗證。
  - **`02-classic-pom`（必熟）**：封裝 Page Object、Component 與 `storage_state` 登入復用。
  - **`03-vertical-slice`（🔥 小團隊 + Agent 並行王牌）**：以業務領域切出獨立資料夾（`modules/<domain>/`），每個 Slice 即為獨立的 **Agent Context Box**，達成「**人管 `shared/`，Agent 管各自 `modules/`**」的分權協作。
  - **`04-bdd-pytest`（選修）**：僅在有非技術 PM / 客戶需要審閱 `.feature` 活文件時導入，否則優先用精簡 Markdown Test Matrix 降低膠水碼維護成本。
  - **`05-enterprise-multilayer`（必熟）**：高頻 CI 與規模化必備——API 測試、Route Mock、Visual Regression、強型別環境設定與 Faker 動態資料工廠（徹底解決並行測試資料污染）。

---

### 決議三：「0 → 1 快速部署引擎」四階段流程修正
原始構想中「先選測試策略再走迷宮」在面對未知 SUT 時容易失準，因此修正為**先區分「探勘劇本」與「測試策略」**，並納入安全護欄與 5 分鐘人類閘門（Human Gate）：

```mermaid
flowchart TD
    A["Phase A：快速偵察（15 min）<br/>識別 SUT 類型，挑選對應『探勘劇本』"] --> B["Phase B：安全走迷宮（30~60 min）<br/>Read-Only 優先、有界探索主介面與網路請求<br/>產出標準化 sut-map.md"]
    B --> C["Phase C：策略選型＋Human Gate（15 min）<br/>對照 sut-map.md 推薦模板（01/02/03/05）與 test-matrix<br/>人類 5 分鐘拍板 p0 核心與刪減低價值項目"]
    C --> D["Phase D：一鍵佈署＋批次產測（1~2 hr）<br/>套用架構模板＋AGENTS.md 護欄<br/>批次生成測試並自動執行 pytest 自修至全綠"]
```

1. **三種標準探勘劇本（Discovery Profiles）**：
   - `Public SPA Profile`（免登入單頁應用，觀察路由、`localStorage` 與互動狀態）
   - `Auth-Gated App Profile`（需登入後台/電商，先建立 `storage_state` 再掃描主導覽入口）
   - `UI + API Dual Profile`（走訪介面同時監聽 `page.on("response")`，同步盤點後端 REST/GraphQL 端點）
2. **走迷宮安全紅線**：預設 Read-Only 優先、限制 `same-origin`、`max_depth` 與 `max_pages`，未經明確授權禁止點擊具破壞性按鈕（如 Delete / Remove / Pay / Checkout / Logout）。
3. **Human Gate（5 分鐘拍板）**：避免 Agent 產出大量無商業價值的噪音測試；由人審過 `test-matrix` 後再全面自動展開寫碼。

---

## 2. 早期 3 顆可組裝 Agent Skills 規劃（已被 `qa-onboarding-agent/` 取代）

早期構想將引擎拆分為 3 顆獨立 Skill（後續於 Phase 8 實作時改以輕量 Python CLI `tools/explorer.py`、`tools/router.py` 搭配單一端對端 Skill `skills/qa-onboarding/SKILL.md` 落地）：

| Skill 名稱 | 定位 | 輸入 | 標準產出 |
| :--- | :--- | :--- | :--- |
| **`sut-explorer`** | 安全走迷宮探勘器 | SUT URL（＋選填帳號／Repo 路徑） | `sut-map.md`（系統特徵、路由、已驗證 Locator、API 端點、風險點） |
| **`test-strategy-planner`** | 策略與架構決策器 | `sut-map.md`＋團隊規模／目標 | 推薦模板（`01`/`02`/`03`/`05`）、三層閘門策略、待核准 `test-matrix.md` |
| **`playwright-bootstrapper`** | 0→1 佈署與批次產測器 | 核准後的 `test-matrix.md`＋架構模板 | 獨立 `uv` 專案骨架、`AGENTS.md`、CI Workflow 與全數通過的 `pytest` 套件 |

---

## 3. 分階段落地行動清單（歷史紀錄 — 全數完成）

- [x] **Step 1**：產出本會議決策紀錄
- [x] **Step 2**：撰寫跨專案測試策略與 0→1 AI 工作流指南（[`docs/test-strategy-and-ai-workflow.md`](../test-strategy-and-ai-workflow.md)）
- [x] **Step 3**：建立根目錄 AI Agent 硬性執行護欄（[`AGENTS.md`](../../AGENTS.md)）
- [x] **Step 4**：升級根目錄 [`README.md`](../../README.md) 整合 0→1 引擎大架構與 Phase 8 Skill 化 Roadmap
- [x] **Step 5**：於 `01-feature-based` 跑通最小閉環（產出 `sut-map.md` 範本、補齊 `p0`/`p1`/`p2` Marker、修正 `test_open_todomvc.py`、完成剩餘 4 個練習測試並全數通過 `uv run pytest`）
- [x] **Step 6（Docs-First 奠基）**：完成 `Autonomous QA Onboarding Agent` 規格書與開源生態差異化定位（[`2027-01-01-autonomous-qa-onboarding-agent-spec.md`](./2027-01-01-autonomous-qa-onboarding-agent-spec.md)），並建立 `qa-onboarding-agent/specs/` 雙模式 YAML 模型／策略路由與黃金範本骨架
- [x] **Step 7（主線 1 完成 — `01`～`05` 五套測試框架完備並同步定稿 Test Strategy）**：
  - [x] `02-classic-pom`（SauceDemo）→ 同步補齊 POM / `storage_state` / SPA 404 Fallback 實戰策略
  - [x] `03-vertical-slice`（OrangeHRM）→ 已補齊垂直切片、共享 DB 抗污染與慢速 SPA 實戰策略
  - [x] `04-bdd-pytest`（SauceDemo BDD）→ 已完成 Gherkin BDD + POM 並補齊導入取捨策略
  - [x] `05-enterprise-multilayer`（Practice Software Testing）→ 已完成 4 層測試金字塔並定稿完整策略
- [x] **Step 8（已完成 — 容器化一致驗證）**：完成 Phase 6～7 Docker 容器化（`Dockerfile`、`docker-compose.yml`、`docker-verify.yml`）與 Linux 視覺回歸一致性驗證
- [x] **Step 9（已完成 — 主線 2：完整 CUJ `Start → End` 自動化導入流程）**：已完成 `qa-onboarding-agent/tools/explorer.py`、`tools/router.py`、`skills/qa-onboarding/SKILL.md`、18 個自動化測試與 4 站實測基準驗證（TodoMVC、SauceDemo、OrangeHRM、Practice Software Testing）
