# Playwright + Pytest 日誌與可觀測性實戰指南（Logging & Observability Best Practices）

本文件彙整 **Playwright 官方文件、Pytest 官方 Logging 規範與企業級 SDET 實務經驗**，作為本 Monorepo（`01` ~ `05`）跨子專案通用的日誌設計標準。

---

## 1. 核心觀念：四層可觀測性分工（別再為每個 `click()` 手寫 `print()`）

在 Playwright 專案中，最常見的新手反模式就是每個 UI 操作前都寫一行 `print("Clicking submit button...")`。Playwright 本身已經內建高完整度的視覺與時間軸記錄，**自訂 Python Log 只該補足 Playwright 看不到的業務脈絡**：

| 層級 | 機制 / 工具 | 負責記錄什麼 | 使用時機 |
| :-: | :--- | :--- | :--- |
| **Layer 1** | **Playwright 測試產物**<br/>`--tracing=retain-on-failure`<br/>`--screenshot=only-on-failure`<br/>`--video=retain-on-failure` | 每一次 `goto / click / fill / expect` 的時間軸、DOM 快照、Network 請求與回應、Console 訊息 | **全階段標配（01 ~ 05）**；失敗時用 `playwright show-trace` 逐格重播 |
| **Layer 2** | **Playwright 引擎底層除錯**<br/>`DEBUG=pw:api`、`PWDEBUG=1`、`page.pause()` | Playwright 內部 API 呼叫、等待狀態與瀏覽器協定通訊 | 本機深度排查定位器卡住或環境問題（**不改程式碼**） |
| **Layer 3** | **瀏覽器端事件監聽**<br/>`page.on("pageerror" \| "console" \| "requestfailed" \| "response")` | 前端未捕獲 JS 例外、Console Error、失敗請求與後端 `5xx` 錯誤 | `02` ~ `05` 在 `conftest.py` 以 `autouse` fixture 自動收錄 |
| **Layer 4** | **Python 業務層 `logging`**<br/>`logging.getLogger(__name__)` | 執行環境、`Faker` 動態產生的帳號/訂單 ID、無頭 API 請求摘要與耗時、關鍵業務里程碑 | `02` ~ `05` 跨頁面與 API/E2E 除錯（追查後端 DB / Server Log 的唯一鑰匙） |

### Layer 2 常用引擎除錯指令（免改程式碼）
```powershell
# PowerShell：印出 Playwright 每一條底層 API 呼叫紀錄（需搭配 -s）
$env:DEBUG="pw:api"; uv run pytest -s

# 印出最詳細協定層日誌（排查瀏覽器啟動異常）
$env:DEBUG="pw:*"; uv run pytest -s

# 啟動 Playwright Inspector 視覺化逐步除錯
$env:PWDEBUG="1"; uv run pytest -s

# 自動開啟 DevTools 並在 Console 注入全域 playwright 物件測試定位器
$env:PWDEBUG="console"; uv run pytest -s
```

---

## 2. Pytest 內建 Logging 設定實戰（零額外套件）

Pytest 原生深度整合 Python 標準庫 `logging`：**預設會自動擷取每支測試的 Log，測試通過時保持畫面乾淨，測試失敗時自動將該測試的 Captured Logs 附在失敗報告中**。

### 推薦設定：`pyproject.toml`（適用於 `02` ~ `05`）
```toml
[tool.pytest.ini_options]
# 預設擷取等級與格式（失敗報告中自動顯示）
log_level = "INFO"
log_format = "%(asctime)s [%(levelname)8s] %(name)s:%(filename)s:%(lineno)d - %(message)s"
log_date_format = "%Y-%m-%d %H:%M:%S"

# CI 建議設為 false（避免成功測試洗版）；本機除錯時可用 CLI 臨時覆蓋開啟
log_cli = false
log_cli_level = "INFO"
log_cli_format = "%(asctime)s [%(levelname)8s] %(name)s - %(message)s"
log_cli_date_format = "%H:%M:%S"

# （選用）雙分級策略：終端機只看 INFO，檔案收完整 DEBUG 上傳為 CI Artifact
# log_file = "test-results/pytest.log"
# log_file_level = "DEBUG"
# log_file_format = "%(asctime)s [%(levelname)8s] %(name)s:%(filename)s:%(lineno)d - %(message)s"
# log_file_date_format = "%Y-%m-%d %H:%M:%S"
```

### 同等設定：`pytest.ini`（適用於 `01`）
```ini
[pytest]
log_level = INFO
log_format = %(asctime)s [%(levelname)8s] %(name)s:%(filename)s:%(lineno)d - %(message)s
log_date_format = %H:%M:%S
```

### 實用 CLI 覆蓋技巧
```powershell
# 1. 平時 config 維持 log_cli = false，本機除錯時臨時開啟即時 DEBUG 輸出
uv run pytest -o log_cli=true -o log_cli_level=DEBUG

# 2. 靜音吵雜的第三方套件 logger（例如 urllib3、asyncio），不影響自己的測試 log
uv run pytest --log-disable=urllib3 --log-disable=asyncio
```

### 測試本身要驗證 Log 輸出：使用 `caplog` Fixture
若測試工具函式或客戶端是否正確發出特定警告日誌，直接注入 Pytest 內建的 `caplog`，不要去攔截 `stdout`：
```python
import logging


def test_retry_emits_warning(caplog) -> None:
    with caplog.at_level(logging.WARNING):
        trigger_retry_logic()
    assert "Retrying request" in caplog.text
```

---

## 3. 瀏覽器異常監聽 `conftest.py` 實戰範本

許多前端 Bug 不會立刻讓畫面空白，而是悄悄在 DevTools Console 噴出 JavaScript 例外或 `500 Internal Server Error`。在 `conftest.py` 建立 `autouse=True` Fixture，就能自動把瀏覽器端異常收進 Pytest 報告中：

```python
import logging

import pytest
from playwright.sync_api import ConsoleMessage, Page, Request, Response

logger = logging.getLogger(__name__)


@pytest.fixture(autouse=True)
def monitor_browser_health(page: Page):
    """Capture uncaught JS errors, console errors, and HTTP 5xx/network failures."""

    def on_page_error(exc: Exception) -> None:
        logger.error("Uncaught browser JS error: %s", exc)

    def on_console(msg: ConsoleMessage) -> None:
        if msg.type == "error":
            logger.error("Browser console error: %s", msg.text)

    def on_request_failed(request: Request) -> None:
        # Strip query string to prevent leaking tokens or secrets in URLs
        clean_url = request.url.split("?")[0]
        logger.warning(
            "Network request failed: %s %s (%s)",
            request.method,
            clean_url,
            request.failure,
        )

    def on_response(response: Response) -> None:
        if response.status >= 500:
            clean_url = response.url.split("?")[0]
            logger.error("Server error HTTP %s: %s", response.status, clean_url)

    page.on("pageerror", on_page_error)
    page.on("console", on_console)
    page.on("requestfailed", on_request_failed)
    page.on("response", on_response)
    yield
```

---

## 4. 資安與機密保護紅線（Secrets & PII Redaction）

CI 測試日誌、Playwright Trace 與 Artifacts 常對整個團隊（甚至公開專案的所有人）可見，務必守住以下紅線：

1. **嚴禁印出任何機密或個資**：密碼、`Authorization: Bearer ...`、API Key、Session Cookie、真實身分證/信用卡號絕對不可寫進 `logger`。
2. **清洗 URL Query String**：監聽 `request` / `response` 時一律使用 `url.split("?")[0]`，避免 `?access_token=...` 或 `?reset_code=...` 意外進入日誌。
3. **審慎控制 Trace 留存策略**：Playwright `trace.zip` 與 HAR 檔案會完整收錄請求標頭與輸入內容。CI 務必使用 `--tracing=retain-on-failure`（而非無條件 `--tracing=on`），並設定 CI Artifact 保留天數（如 `retention-days: 7`）。
4. **認證資料一律來自環境變數 / Secret Manager**：登入測試讀取環境變數或非機密測試帳號，不在 log 中回印填入的密碼欄位值。

---

## 5. 平行執行避坑指南（`pytest-xdist` `-n auto`）

當專案擴展到使用 `pytest-xdist` 多核心平行跑測試（`uv run pytest -n auto`）時，日誌設計有兩個重要陷阱：

- **陷阱：多行程共寫單一 `log_file` 導致檔案鎖定 / 日誌錯亂**
  - `pytest-xdist` 會開啟多個獨立 worker 行程（`gw0`、`gw1`、`gw2`...）。如果同時把 `log_file = "logs/test.log"` 寫死為同一檔名，會發生 Race Condition 或 Windows 檔案鎖定錯誤。
- **實務解法**：
  1. **首選**：不手動開啟全域靜態日誌檔，直接依賴 Pytest 內建 per-test log capture（各 worker 收集完後由主行程彙整）。
  2. **若必須輸出檔案或區分平行日誌**：利用 `pytest-xdist` 提供的 `worker_id` fixture（單執行緒時為 `"master"`，平行時為 `"gw0"`, `"gw1"`...），將檔名獨立切開或在 log 前綴標註 `[gw0]`：
     ```python
     import logging
     import pytest

     @pytest.fixture(autouse=True)
     def tag_worker(worker_id: str) -> None:
         logger = logging.getLogger(__name__)
         logger.info("[%s] Starting test execution", worker_id)
     ```

---

## 6. 本 Monorepo（`01` ~ `05`）漸進式導入策略

日誌設計與測試架構一樣，應隨專案複雜度演進，避免一開始就過度設計：

| 專案階段 | 推薦 Logging 策略 | 原因 |
| :--- | :--- | :--- |
| **`01-feature-based`** | **僅靠 Playwright Trace + 整頁截圖 + 錄影** | 極簡專案零過度設計；UI 互動已有完整 `trace.zip` 重播 |
| **`02-classic-pom`** | 在 `base_page.py` / `conftest.py` 引入標準 `logging`，記錄關鍵頁面流轉（登入、結帳）與 `storage_state` 建立 | 開始具備跨頁面流程與登入態復用，需清楚追蹤狀態來源 |
| **`03-vertical-slice`** | 各業務模組使用 `logging.getLogger(__name__)`（自動帶模組命名空間如 `modules.pim.pim_page`），共用監聽放 `shared/fixtures/` | 失敗日誌能一眼定位屬於哪個業務領域團隊 |
| **`04-bdd-pytest`** | 結合 `pytest_bdd` hooks（`pytest_bdd_before_scenario` / `pytest_bdd_step_error`）自動記錄 Gherkin 場景與失敗步驟 | 讓測試報告與 BDD 業務語意完全對齊 |
| **`05-enterprise-multilayer`** | 完整分層日誌：`core/api_clients/base_api.py` 記錄請求方法/路徑/狀態碼/耗時、`user_factory.py` 記錄動態生成 ID、敏感欄位自動遮罩、CI 上傳 `log_file` | 無頭 API 測試無截圖可看，加上多環境與動態資料，結構化日誌是排查根因的核心 |

---

## 7. 日誌撰寫 Do's & Don'ts 速查表

| 實務面向 | ✅ Do（推薦做法） | ❌ Don't（避免踩坑） |
| :--- | :--- | :--- |
| **輸出工具** | 使用 `logging.getLogger(__name__)` | 在測試裡到處寫 `print(...)`（無等級、無時間戳、平行跑會錯亂） |
| **記錄粒度** | 記業務意圖與動態 ID：<br/>`logger.info("Checkout submitted: order_id=%s", order_id)` | 記每個 UI 微動作：<br/>`logger.info("Click button #1")`（Trace 已完整記錄） |
| **字串格式化** | 使用延遲格式化 `%s`：<br/>`logger.debug("Payload: %s", data)`（未啟用 DEBUG 時零開銷） | 預先組字串：<br/>`logger.debug(f"Payload: {expensive_serialize(data)}")` |
| **敏感資料** | 脫敏或省略：<br/>`logger.info("Login as user=%s", username)` | 印出密碼或 Token：<br/>`logger.info("Login %s / %s", user, password)` |
| **等級選擇** | `INFO` 記關鍵里程碑、`WARNING` 記非致命異常/重試、`ERROR` 記錯誤、`DEBUG` 記詳情 | 全部都用 `INFO` 或全部都用 `ERROR`，導致告警失真 |
