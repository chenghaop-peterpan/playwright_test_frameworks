# SUT Discovery Map — SauceDemo (`02-classic-pom`)

> 本文件依 [`docs/test-strategy-and-ai-workflow.md`](../docs/test-strategy-and-ai-workflow.md) Phase B 規範，透過 Playwright 實站探勘 `https://www.saucedemo.com` 之真實 ARIA Tree、`data-test` 屬性與認證狀態產出。

---

## 1. SUT 基本檔案

| 欄位 | 探勘結果 |
| :--- | :--- |
| **目標網址（Base URL）** | `https://www.saucedemo.com`（Title: `Swag Labs`） |
| **套用探勘劇本（Discovery Profile）** | `Auth-Gated App Profile` |
| **應用程式類型** | React SPA 電商示範站（多頁面狀態切換） |
| **認證機制** | 登入後寫入瀏覽器 Cookie `session-username`；支援透過 Playwright `storage_state` 存為 `.auth/standard_user.json` 跨測試復用登入態 |
| **Test ID 屬性慣例** | 使用 `data-test="..."`（非預設 `data-testid`），於 `conftest.py` 呼叫 `playwright.selectors.set_test_id_attribute("data-test")` 統一啟用 `get_by_test_id(...)` |
| **內建測試帳號** | `standard_user`（正常）、`locked_out_user`（帳號鎖定錯誤驗證）；密碼皆為 `secret_sauce` |

---

## 2. 主介面路由清單

| 路徑 | 頁面標題（`data-test="title"`） | 用途 | 前置條件 |
| :--- | :--- | :--- | :--- |
| `/` | （無） | 使用者登入頁 | 未登入 |
| `/inventory.html` | `Products` | 商品清單、排序與加入購物車 | 需 `session-username` Cookie |
| `/cart.html` | `Your Cart` | 檢視購物車商品清單與進入結帳 | 已登入 |
| `/checkout-step-one.html` | `Checkout: Your Information` | 填寫收件人姓名與郵遞區號 | 已登入且從購物車進入 |
| `/checkout-step-two.html` | `Checkout: Overview` | 確認商品清單、小計／稅額／總計並送出訂單 | 完成 Step 1 |
| `/checkout-complete.html` | `Checkout: Complete!` | 訂單完成確認頁 | 完成 Step 2 |

---

## 3. 已驗證韌性 Locator 速查表

> 所有定位器皆於即時網站以 ARIA Snapshot 與 `data-test` 驗證可用：

| 所屬模組 / 頁面 | 元素用途 | 推薦 Playwright Locator |
| :--- | :--- | :--- |
| **LoginPage** | 帳號輸入框 | `page.get_by_placeholder("Username")` |
| **LoginPage** | 密碼輸入框 | `page.get_by_placeholder("Password")` |
| **LoginPage** | 登入按鈕 | `page.get_by_role("button", name="Login")` |
| **LoginPage** | 登入錯誤提示訊息 | `page.get_by_test_id("error")` |
| **Navbar (共用)** | 區段標題（`Products` / `Your Cart` 等） | `page.get_by_test_id("title")` |
| **Navbar (共用)** | 購物車入口連結 | `page.get_by_test_id("shopping-cart-link")` |
| **Navbar (共用)** | 購物車徽章數量 | `page.get_by_test_id("shopping-cart-badge")` |
| **Navbar (共用)** | 側邊選單按鈕與登出連結 | `page.get_by_role("button", name="Open Menu")` / `page.get_by_test_id("logout-sidebar-link")` |
| **InventoryPage** | 商品排序下拉選單 | `page.get_by_role("combobox", name="Sort products")` |
| **InventoryPage** | 單一商品卡片 | `page.get_by_test_id("inventory-item")` |
| **InventoryPage** | 商品名稱 / 價格 | `page.get_by_test_id("inventory-item-name")` / `page.get_by_test_id("inventory-item-price")` |
| **InventoryPage** | 指定商品加入／移除按鈕 | `item_card.get_by_role("button", name="Add to cart" \| "Remove")` |
| **CartPage** | 結帳按鈕 | `page.get_by_role("button", name="Checkout")` |
| **CartPage (Step 1)** | 收件人欄位與繼續按鈕 | `get_by_placeholder("First Name" \| "Last Name" \| "Zip/Postal Code")`、`get_by_role("button", name="Continue")` |
| **CartPage (Step 2)** | 小計 / 總計 / 完成按鈕 | `get_by_test_id("subtotal-label")`、`get_by_test_id("total-label")`、`get_by_role("button", name="Finish")` |
| **CartPage (Complete)** | 訂單完成標題 | `page.get_by_test_id("complete-header")` |

---

## 4. 系統觀察與風險點

1. **SPA 非同步切換與等待**：點擊導覽按鈕後 URL 會透過 History API 立即更新，但畫面渲染有微小非同步時間差；必須對 `data-test="title"` 或核心元素使用 Web-First Assertions（`expect(...)`），不可只靠 `wait_for_url`。
2. **共用頂部 Navbar 跨全站出現**：購物車徽章與側邊選單出現在登入後所有頁面，抽離為獨立 `src/components/navbar.py` 並由各 Page Object 組合（Composition）可徹底消除重複定位器。
3. **登入測試必須使用「未登入 Context」**：當專案啟用 `storage_state` 加速業務測試時，`test_login.py` 必須顯式覆蓋為乾淨空 `storage_state`（無預先登入 Cookie），否則無法真實測到登入表單與錯誤訊息。

---

## 5. 架構模板選型依據

- **選定架構**：`02-classic-pom`（策略 Profile：`saas-core-e2e`）
- **原因**：多頁面電商流程（5 個主要畫面）、跨頁共用 Navbar 元件、需認證登入態（透過 `.auth/standard_user.json` 復用可大幅縮短測試時間），最適合導入標準 POM + Component + `conftest.py` Fixture 注入。
