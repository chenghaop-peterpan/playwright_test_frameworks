# 01. Feature-Based Structure (`01-feature-based/`)

> 狀態：✅ Completed（Phase 1）

## 架構定位
- **目標網站**：[Playwright TodoMVC](https://demo.playwright.dev/todomvc)
- **設計目標**：極簡功能導向架構，適合小型專案、POC 驗證或快速 Smoke Test，刻意不建立 `conftest.py` 與 Page Object，避免過早過度設計。
- **核心套件**：`pytest`, `pytest-playwright`

---

## 目錄結構

```text
01-feature-based/
├── tests/
│   ├── todo/
│   │   ├── test_add_delete.py       # 新增多筆、勾選完成、驗證計數與刪除
│   │   └── test_filter_complete.py  # All / Active / Completed 篩選驗證
│   └── test_smoke.py                # 頁面標題與輸入框可見性冒煙測試
├── test_data/
│   └── todos.json                   # 外部測試資料
├── .python-version
├── pytest.ini                       # base-url、markers 與失敗截圖/Trace 設定
├── pyproject.toml
├── uv.lock
└── README.md
```

---

## 執行方式

```bash
cd 01-feature-based

# 1. 同步此子專案獨立環境
uv sync

# 2. 安裝 Chromium 瀏覽器（首次執行需要）
uv run playwright install chromium

# 3. 執行全部測試
uv run pytest -v

# 僅執行 smoke 標記測試
uv run pytest -m smoke -v

# 僅執行 todo 功能測試（並開啟瀏覽器視窗觀察）
uv run pytest -m todo --headed --slowmo 300
```

---

## 本階段學習重點
1. **`pytest.ini` 基礎配置**：透過 `--base-url` 集中管理測試網址（當 `base-url` 含子路徑 `/todomvc` 時，測試內用 `page.goto("")` 即可完整保留子路徑），搭配 `--strict-markers` 管理 `smoke` / `todo` 分組，並在失敗時自動保留截圖與 Trace。
2. **韌性定位器（Resilient Locators）**：全程使用 `get_by_placeholder`、`get_by_role`、`get_by_test_id`，不依賴脆弱的 CSS 階層或 XPath。
3. **Web-First Assertions**：全面使用 `expect(...)` 自動等待元素狀態穩定，杜絕 `time.sleep()`。
4. **觀察演進痛點**：注意 `_load_todos()` 與 `_add_todos()` 在兩個測試檔中重複出現——這正是下一個階段 `02-classic-pom` 引入 `conftest.py` 與 Page Object Model 的動機！
