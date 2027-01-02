# AI Agent 開發與測試執行護欄（AGENTS.md）

本文件為所有在本 Monorepo（`playwright-architecture-patterns`）協作的 **AI Agent 員工** 必須嚴格遵守的硬性規則。完整測試策略與 0 → 1 佈署背景請參閱 [`docs/test-strategy-and-ai-workflow.md`](docs/test-strategy-and-ai-workflow.md) 與 [`docs/logging-best-practices.md`](docs/logging-best-practices.md)。

---

## 1. 環境與專案隔離紅線

1. **禁止在根目錄建立虛擬環境或 `pyproject.toml`**：`01`～`05` 各自為獨立 `uv` 專案（`Python >= 3.11`），彼此嚴格隔離。
2. **所有 Python / Pytest / Playwright 指令必須於目標子專案內執行，或從根目錄透過 `uv run --directory <subproject>` 執行**（嚴禁於根目錄直接跑裸 `pytest <subproject>/tests`，避免漏載子專案 `pyproject.toml` 導致 `ModuleNotFoundError` 或遺失 `--base-url`）：
   ```bash
   # 方式一：進入子專案
   cd 02-classic-pom
   uv run pytest

   # 方式二：從 Monorepo 根目錄直接指定子專案
   uv run --directory 02-classic-pom pytest
   ```
3. **禁止提交暫存與執行產物**：不得將 `.venv/`、`test-results/`、`reports/`、`.auth/`、`.pytest_cache/` 或含真實機密的 `.env` 納入版控。

---

## 2. 0 → 1 SUT 走迷宮探勘安全護欄

當執行未知 SUT 探索以產出 `sut-map.md` 時，必須遵守以下紅線：

1. **Read-Only 優先**：先探索路由、ARIA Accessibility Tree、表單結構與網路回傳；未獲人類明確授權，**禁止點擊具破壞性或不可逆動作**（例如 `Delete`、`Remove`、`Pay`、`Checkout`、`Place Order`、`Send`、`Logout`、`Reset`）。
2. **有界探索**：強制限制 `same-origin`、`max_depth <= 3`、`max_pages <= 20`，動態 ID 路徑歸併為同一頁面模板，避免陷入分頁或日曆無限迴圈。
3. **先產出 `sut-map.md` 與 `test-matrix` 再大量寫碼**：面對新 SUT，必須先經過 **Human Gate** 確認架構模板與 `p0`/`p1`/`p2` 範圍，不得未經確認就盲目產出數十支低價值 UI 測試。
4. **敏感資訊去識別化**：記錄網路 URL 或日誌時必須剔除 Query String Token、Cookie 與密碼等機密資訊。

---

## 3. 各子專案架構邊界（嚴禁越界）

| 子專案 | 必須遵守的結構 | 嚴禁事項 |
| :--- | :--- | :--- |
| **`01-feature-based`** | 依功能直接分檔於 `tests/`、測試資料放 `test_data/`、每檔自給自足 | ❌ 禁止建立 `pages/`、`src/` 或 `conftest.py` |
| **`02-classic-pom`** | 所有頁面操作與 Locator 封裝於 `src/pages/` 與 `src/components/`，透過 `conftest.py` 與 `storage_state` 注入 | ❌ 測試檔禁止直接散落裸 `page.locator(...)` 或重複執行完整 UI 登入 |
| **`03-vertical-slice`** | 業務 Page / Data / Test 高內聚於各自 `modules/<domain>/`；共用元件與 Fixture 置於 `shared/` 並透過 `pytest_plugins` 載入 | ❌ Agent 開發單一業務 Slice 時，**禁止未經核准修改 `shared/`** |
| **`04-bdd-pytest`** | Gherkin `.feature` 描述業務行為，Step Definitions 呼叫底層 POM | ❌ Step Definitions 禁止直接塞入大量裸定位器與複雜邏輯 |
| **`05-enterprise-multilayer`** | 依測試金字塔分層（`tests/api/`、`tests/ui/`、`tests/e2e/`、`tests/visual/`），環境組態走 `pydantic-settings`，資料走 `Faker` 工廠 | ❌ 禁止於多執行緒測試中硬編碼易碰撞的共用帳號或靜態資料 |

---

## 4. Playwright 與 Pytest 寫碼硬性規範

1. **韌性定位器優先序**（由高到低）：
   1. `page.get_by_role(...)`
   2. `page.get_by_label(...)` / `page.get_by_placeholder(...)`
   3. `page.get_by_test_id(...)`
   4. 搭配 `.filter(has_text=...)` 與區域範圍限定（scoping）
   - ❌ **嚴禁**使用脆性 XPath（`//div[3]/span[1]`）或長串階層 CSS Selector。
2. **Web-First Assertions**：
   - 全面使用 `expect(...)`（如 `to_be_visible`、`to_have_text`、`to_have_count`、`to_have_attribute`、`to_have_class`、`to_be_hidden`）。
   - ❌ **嚴禁**使用 `time.sleep()` 或 `page.wait_for_timeout(...)`。
   - ❌ **嚴禁**把 `expect(...)` 放進 `if` 條件判斷（`expect(...)` 失敗會直接拋出 `AssertionError`，成功回傳 `None`）。
3. **外部連結與第三方依賴**：
   - 驗證外部網站連結時，優先驗證元素可見與 `href` 屬性（`to_have_attribute("href", ...)`），不要在 PR 必跑閘門中直接跨站導航外部第三方網站。
4. **強制 Marker 規範（配合 `--strict-markers`）**：
   - 每支測試至少標記 **1 個優先級 Marker**（`p0` / `p1` / `p2`）與對應的 **功能/類型 Marker**（如 `smoke`、`todo`、`regression`）。
   - 僅能使用已於 `pytest.ini` 或 `pyproject.toml` 註冊之 Marker。
5. **語言與提交規範**：
   - 程式碼、函式名稱、變數、註解、Docstring、日誌與錯誤訊息一律使用 **英文**。
   - 專案說明文件（`README.md`、`docs/**/*.md`）一律使用 **繁體中文**。
   - Commit 格式遵循 `<type>(<folder>) : <description>`（例如 `add(01-feature-based) : ...`）。

---

## 5. 交卷前強制 Self-Verify 閉環

任何新增或修改測試程式碼的任務，在回報「完成」前**必須**依序完成以下驗證，不得跳過：

1. **先跑目標測試**：`uv run pytest -k "<new_or_modified_test>"` 確認通過。
2. **失敗自癒**：若紅燈，主動檢視 `--tb=short` 錯誤堆疊與 `test-results/` 產物（截圖／Trace），分辨是 Locator、等待時機還是 SUT 真實行為差異，修正後重跑。
3. **防假綠燈自檢**：確認每支測試都斷言了**可觀察的狀態變化**，而非僅執行動作未驗證結果。
4. **子專案全套回歸與閘門檢查**：
   ```bash
   uv run pytest
   uv run pytest -m "smoke or p0"
   ```
5. **同步更新文件**：若有變更測試項目或完成練習任務，必須同步更新該子專案的 `README.md`（Test Matrix 狀態）與相關設定檔。
