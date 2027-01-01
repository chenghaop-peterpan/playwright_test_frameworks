# Autonomous QA Onboarding Agent (`qa-onboarding-agent/`)

> 狀態：🚧 **Spec & Blueprint Ready**（規格書、雙模式 YAML 路由與黃金範本已就緒；實作順序改為**先完成 `01`～`05` 全系列測試框架並於過程中補齊 Test Strategy**，最後於 **Phase 8** 一次串接完整 CUJ `Start → End` 工具與端對端驗證，直接對接全部 5 套實戰黃金範本）

---

## 專案定位

本子專案為 **Playwright (Python / Pytest) 0 → 1 自動化測試快速導入引擎** 的 POC 落腳處，完整設計背景、開源生態差異化比較與 Stage 0 → Stage 4 規範請參閱：
- 設計規格書：[`docs/plan/2027-01-01-autonomous-qa-onboarding-agent-spec.md`](../docs/plan/2027-01-01-autonomous-qa-onboarding-agent-spec.md)
- 跨專案測試策略：[`docs/test-strategy-and-ai-workflow.md`](../docs/test-strategy-and-ai-workflow.md)
- AI Agent 執行護欄：[`AGENTS.md`](../AGENTS.md)

### 核心設計特色
- **Build-Time AI（0 Runtime Token）**：只在 0 → 1 導入與失敗修復時由 AI 介入，交付確定性、可直接納入 CI 執行的純 Python Pytest 測試套件。
- **雙模式相容架構**：將模型與策略路由抽離為標準 YAML 設定檔，同時支援 IDE Agent Skill 調度與未來獨立 CLI / CI 呼叫 LLM API。
- **顯式模型分級與失敗升級**：透過 `specs/model_routing.yaml` 依階段分配 `fast` / `balanced` / `reasoning`，Stage 4 重試第 2～3 次自動升級高推理模型。
- **兩段式量化策略選型與自動降級**：透過 `specs/strategy_routing.yaml` 依量化探勘指標選擇策略 Profile 與 `01`～`05` 架構模板；未建置模板自動降級並於 HITL 註記升級路線。
- **防呆與防作弊紅線**：80/20 CAPTCHA／登入牆停損、Same-Origin 嚴格健康檢查（第三方僅 Warning）、嚴禁弱化 `expect(...)` 斷言、真 SUT Bug 誠實標記 `@pytest.mark.xfail`。

---

## 目前已就緒檔案與後續實作清單

```text
qa-onboarding-agent/
├── specs/
│   ├── strategy_spec.md              # ✅ 80/20 邊界、Smoke/Essential 定義與自癒防作弊紅線
│   ├── model_routing.yaml            # ✅ 抽象模型分級 (fast/balanced/reasoning) + 失敗升級 + Provider 映射
│   ├── strategy_routing.yaml         # ✅ 探勘劇本、5 條量化策略規則與 01~05 範本自動降級表
│   └── templates/
│       ├── conftest_template.py      # ✅ Seed (STORAGE_STATE_PATH) + Same-Origin 嚴格健康監聽 Fixture
│       ├── tier1_feature_based.py    # ✅ 黃金範本 1（對齊 01-feature-based）
│       └── tier2_pom_auth.py         # ✅ 黃金範本 2（對齊 02-classic-pom，待 02 實戰完成後再校準）
├── tools/                            # 🚧 Planned（將於 01~05 框架與策略完備後於 Phase 8 實作）
│   ├── explorer.py                   #    Stage 1 Hybrid 探勘 CLI（aria_snapshot + 有界 BFS + 驗證牆停損）
│   └── router.py                     #    Stage 2a & Model 確定性路由引擎
├── skills/qa-onboarding/SKILL.md     # 🚧 Planned（Phase 8：Start → End 完整 CUJ 編排 SOP）
├── workspace/<target-slug>/          # 🚧 Planned（各待測目標探勘報告、test_plan 與 onboarding_summary）
├── tests/                            # 🚧 Planned（explorer/router 離線單元測試 + 端對端驗證套件）
├── .python-version                   # ✅ Python 3.12
├── pyproject.toml                    # ✅ 獨立 uv 相依宣告與 strict pytest 設定
└── README.md                         # ✅ 本文件
```

---

## 開發推進順序（先完善 `01`～`05` 框架與策略 → 再串接 CUJ `Start → End`）

1. ✅ **Phase 1 & 1.5**：完成 `01-feature-based`（TodoMVC）、跨專案策略文件、`AGENTS.md`、規格書與 `qa-onboarding-agent/specs/` 雙模式治理設定。
2. 👉 **Phase 2 ~ 5（目前主線：完善 `01`～`05` 測試框架＋迭代補齊 Test Strategy）**：
   - `02-classic-pom`（SauceDemo）：補齊 POM / Component / `storage_state` 實戰策略，並校準 `tier2_pom_auth.py`。
   - `03-vertical-slice`（OrangeHRM）：補齊多模組切片與「小團隊 + Agent 分權」策略，並沉澱為 `03` 黃金範本。
   - `04-bdd-pytest`（SauceDemo BDD）：補齊跨職能 BDD 取捨策略。
   - `05-enterprise-multilayer`（Practice Software Testing）：補齊完整測試金字塔（API / Mock / E2E / Visual / Faker）策略，並沉澱為 `05` 黃金範本。
3. 🚧 **Phase 6 ~ 7**：完成 Docker 容器化與跨平台驗證。
4. 🚧 **Phase 8（補上完整 CUJ：`Start → End`）**：實作 `tools/explorer.py`、`tools/router.py`、`skills/qa-onboarding/SKILL.md`，直接掛載已完備的 `01`～`05` 黃金範本，從 **Start（Target URL）一路跑通到 End（CI-Ready 交付＋`onboarding_summary.md`）**，於 4 個真實網站完成跨站 CUJ 驗收。
