# 05. Enterprise Multi-Layer Platform (`05-enterprise-multilayer/`)

> 狀態：🚧 Planned（Phase 5）

## 架構定位
- **目標網站**：[Practice Software Testing](https://practicesoftwaretesting.com) & [REST API](https://api.practicesoftwaretesting.com)
- **設計目標**：完整測試金字塔架構，分層隔離 UI（Mocked）、E2E（真實後端）、API（無頭 `APIRequestContext`）與 Visual Regression，並導入 `pydantic-settings` 多環境設定與 `Faker` 動態資料工廠。
- **核心套件**：`pytest`, `pytest-playwright`, `pydantic-settings`, `faker`

## 預計實作內容
- `api/`：使用 `APIRequestContext` 驗證 `GET /products`（200 與 JSON Schema）及 `GET /categories` 非空。
- `ui/`：使用 `page.route("**/products*", ...)` 模擬空列表或 500 錯誤，驗證前端容錯畫面。
- `e2e/`：首頁瀏覽/搜尋並點擊商品，驗證商品詳情頁與預期資料一致。
- `visual/`：關鍵 UI 元件截圖比對（含容忍度 / masking 設定與 baseline 生成指南）。

