# Autonomous QA Onboarding Agent (`qa-onboarding-agent/`)

> 狀態：✅ **Completed（Phase 8 — 已完成完整 Start → End CUJ 工具鏈、雙模式 YAML 路由、Agent Skill SOP、18 個自動化測試與 4 大示範站實站基準驗證）**

---

## 專案定位與核心設計

本子專案為 **Playwright (Python / Pytest) 0 → 1 自動化測試快速導入引擎**，完整規格與開源差異化比較見 [`docs/plan/2027-01-01-autonomous-qa-onboarding-agent-spec.md`](../docs/plan/2027-01-01-autonomous-qa-onboarding-agent-spec.md)：

- **Build-Time AI（0 Runtime Token）**：AI 只在 0 → 1 導入與失敗修復時介入，最終交付確定性、零執行期 Token 成本的標準 Pytest 套件。
- **Stage 0–1 Hybrid 探勘（`tools/explorer.py`）**：使用 Playwright 1.66+ 官方 `locator("body").aria_snapshot()`、有界同源 BFS（`max_depth=2`）、動態數字／UUID／ULID 路徑去重、破壞性連結過濾與 80/20 CAPTCHA／登入牆停損，輸出 `discovery_report.md` + `discovery_signals.json`。
- **Stage 2a 確定性策略與模型路由（`tools/router.py`）**：讀取 `specs/strategy_routing.yaml`（全數解鎖 `01`～`05` 五套黃金範本）與 `specs/model_routing.yaml`（`fast`/`balanced`/`reasoning` 分層＋Stage 4 Retry 2～3 升級）。
- **Start → End CUJ Agent Skill（`skills/qa-onboarding/SKILL.md`）**：完整編排 Explorer → Planner (HITL) → Generator → Healer（禁弱化斷言、真 SUT Bug 標 `@pytest.mark.xfail`）。

---

## 四大公開示範站實站基準測試結果（Benchmark）

以下為實跑 `tools/explorer.py` + `tools/router.py`（總耗時 ~40 秒）的真實自動路由結果：

| 目標示範網站 | 實測 `profile_resolved` | 關鍵量化訊號 | 自動選定策略 Profile | 自動對應黃金範本 | Stage 3 模型分級 |
| :--- | :---: | :--- | :---: | :---: | :---: |
| **Playwright TodoMVC** | `public-spa` | 1 頁、0 API、0 錯誤 | `poc-light` | `01-feature-based` | `fast` |
| **SauceDemo（無登入態）** | `public-spa` | `unauthenticated_auth_wall: true` | `public-smoke-only`（80/20 防呆降級） | `01-feature-based` | `fast` |
| **OrangeHRM（無登入態）** | `public-spa` | `unauthenticated_auth_wall: true` | `public-smoke-only`（80/20 防呆降級） | `01-feature-based` | `fast` |
| **Practice Software Testing** | `ui-api-dual` | 3 頁、7 模組、**9 API 端點**、0 同源錯誤 | `api-plus-e2e` | `05-enterprise-multilayer` | `balanced`（自動升級） |

> 註：完整 TodoMVC Start → End CUJ 實跑交付範本留存於 [`workspace/todomvc/`](./workspace/todomvc/)（含 `discovery_report.md`、`discovery_signals.json`、`routing_decision.md`、`test_plan.md`、`onboarding_summary.md`）。

---

## 測試環境與快速操作指令

### 環境一：本機 `uv` 獨立環境（推薦日常開發與對新網站跑 Start → End）

```powershell
# 1. 建立獨立環境（已同步可略過）
uv sync --directory qa-onboarding-agent
uv run --directory qa-onboarding-agent playwright install chromium

# 2. 跑全套 18 個測試（15 離線單元測試 + 1 Smoke + 2 Essential，約 4.5 秒，0 warnings）
uv run --directory qa-onboarding-agent pytest
uv run --directory qa-onboarding-agent pytest -m unit
uv run --directory qa-onboarding-agent pytest -m "smoke or p0"

# 3. 對任意新網站執行 Stage 0–1 探勘 → Stage 2a 確定性策略與模型路由
uv run --directory qa-onboarding-agent python tools/explorer.py `
  --url https://example.com `
  --profile auto `
  --max-depth 2 `
  --max-pages 10 `
  --output-dir workspace/example

uv run --directory qa-onboarding-agent python tools/router.py `
  --signals workspace/example/discovery_signals.json `
  --provider antigravity_subagent `
  --output workspace/example/routing_decision.md
```

### 環境二：Docker 容器化執行（跨平台一致）

```powershell
# 透過根目錄 docker-compose.yml 直接於 Linux 容器執行全套測試
docker compose run --rm qa-onboarding-agent
docker compose run --rm qa-onboarding-agent -m unit
```

---

## 目錄結構

```text
qa-onboarding-agent/
├── specs/
│   ├── strategy_spec.md              # 80/20 邊界、Smoke/Essential 定義與防作弊紅線
│   ├── model_routing.yaml            # 抽象模型分級 (fast/balanced/reasoning) + 失敗升級 + Provider 映射
│   ├── strategy_routing.yaml         # 探勘劇本、5 條量化策略規則與 01~05 黃金範本映射
│   └── templates/
│       ├── conftest_template.py      # Seed (STORAGE_STATE_PATH) + Same-Origin 嚴格健康監聽
│       ├── tier1_feature_based.py    # 黃金範本 1（對應 01-feature-based）
│       └── tier2_pom_auth.py         # 黃金範本 2（經 02-classic-pom 實戰校準）
├── tools/
│   ├── explorer.py                   # Stage 0–1 Hybrid 探勘 CLI（aria_snapshot + 有界 BFS + 驗證牆停損）
│   └── router.py                     # Stage 2a & Model 確定性路由引擎
├── skills/qa-onboarding/SKILL.md     # 完整 Start → End CUJ Agent Skill SOP
├── workspace/todomvc/                # 完整 Start → End 實跑示範產物
├── tests/
│   ├── conftest.py
│   ├── test_explorer_unit.py         # explorer.py 防呆與正規化離線單元測試
│   ├── test_router_unit.py           # router.py 5 條策略、降級與模型升級離線單元測試
│   ├── test_smoke.py                 # TodoMVC Stage 3–4 端對端 Smoke Test
│   └── test_essential.py             # TodoMVC Stage 3–4 端對端 Essential Tests
├── .python-version
├── pyproject.toml
├── uv.lock
└── README.md
```
