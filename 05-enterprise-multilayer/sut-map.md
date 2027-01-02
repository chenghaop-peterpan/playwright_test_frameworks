# SUT Discovery Map — Practice Software Testing (`05-enterprise-multilayer`)

> 本文件依 [`docs/test-strategy-and-ai-workflow.md`](../docs/test-strategy-and-ai-workflow.md) Phase B 規範，以 `UI + API Dual Profile` 同步探勘前端 `https://practicesoftwaretesting.com` 與後端 `https://api.practicesoftwaretesting.com` 產出。

---

## 1. SUT 基本檔案

| 欄位 | 探勘結果 |
| :--- | :--- |
| **前端網址（UI Base URL）** | `https://practicesoftwaretesting.com`（Title: `Practice Software Testing - Toolshop - v5.0`） |
| **後端網址（API Base URL）** | `https://api.practicesoftwaretesting.com`（前後端跨 Origin 分離架構） |
| **套用探勘劇本（Discovery Profile）** | `UI + API Dual Profile` |
| **Test ID 屬性慣例** | 使用 `data-test="..."`，於 `tests/conftest.py` 呼叫 `playwright.selectors.set_test_id_attribute("data-test")` 統一對齊 |

---

## 2. 觀察到的 REST API 端點與合約摘要

| Method | 端點 | 回應結構重點 | 測試金字塔分層 |
| :---: | :--- | :--- | :--- |
| `GET` | `/products` | 分頁物件：`current_page`, `data[]`（含 `id`, `name`, `price`, `in_stock`, `category`, `brand`）, `total` | `tests/api/`（合約驗證） |
| `GET` | `/products/{id}` | 單筆商品詳情物件（含 `id`, `name`, `description`, `price`） | `tests/api/` |
| `GET` | `/categories` | 27 筆分類陣列（含 `id`, `name`, `slug`, `parent_id`） | `tests/api/` |
| `GET` | `/brands` | 11 筆品牌陣列（含 `id`, `name`, `slug`） | `tests/api/` |
| `QUERY` / `GET` | `/products?...` | 首頁商品列表載入請求；支援以 `page.route()` 攔截注入 Mock 回應 | `tests/ui/`（Route-Mocked UI） |

---

## 3. 已驗證韌性 Locator 速查表

| 頁面 / 元件 | 元素用途 | 推薦 Playwright Locator |
| :--- | :--- | :--- |
| **Header (`core/components/`)** | 主導覽列與連結 | `page.get_by_role("navigation").first`、`get_by_test_id("nav-home" \| "nav-contact" \| "nav-sign-in")` |
| **HomePage (`core/pages/`)** | 搜尋框 / 送出 / 重設 | `get_by_test_id("search-query" \| "search-submit" \| "search-reset")` |
| **HomePage (`core/pages/`)** | 排序下拉選單與側邊篩選面板 | `get_by_test_id("sort")`、`get_by_test_id("filters")` |
| **HomePage (`core/pages/`)** | 商品卡片名稱 | `get_by_test_id("product-name")` |
| **HomePage（空狀態）** | 查無商品提示區塊 | `get_by_test_id("no-results")`（文字：`There are no products found.`） |
| **ProductDetailPage** | 商品標題、單價、描述、加購物車按鈕 | `get_by_test_id("product-name" \| "unit-price" \| "product-description" \| "add-to-cart")` |

---

## 4. 實站關鍵觀察與技術注意點

1. **跨 Origin CORS 標頭**：前端與 API 分屬不同子網域，使用 `page.route("**/api.practicesoftwaretesting.com/products**", ...)` 回傳 Mock JSON 時，必須附上 `headers={"access-control-allow-origin": "*"}`，否則瀏覽器會因 CORS 攔截 Mock 回應。
2. **HTTP `QUERY` Method**：Toolshop v5 首頁列表採用新型 `QUERY /products` 請求，使用萬用路徑 `**/api.practicesoftwaretesting.com/products**` 可同時攔截 `GET` 與 `QUERY` 請求。
3. **視覺回歸穩定化**：擷取 Header 與 Filters 元件基準圖時須鎖定 Viewport（`1280x720`）並停用 CSS 動畫（`animations="disabled"`），並避開頁面右下角動態元件（`chat-toggle` / `live-activity-toggle`）。
