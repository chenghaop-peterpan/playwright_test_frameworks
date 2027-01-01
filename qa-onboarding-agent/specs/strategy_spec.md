# Onboarding 引擎測試策略參數表（Strategy Specification）

> **SSOT 繼承說明**：通用測試範圍契約、測試類型矩陣、Entry/Exit Criteria、測試資料隔離與 Flaky Test 治理 SLA，統一繼承自根目錄 [**`docs/specs/test-strategy-spec.md`**](../../docs/specs/test-strategy-spec.md)。  
> 本文件僅定義 **Autonomous QA Onboarding Agent** 於 Stage 2（計畫對齊）、Stage 3（範本生成）與 Stage 4（閉環自癒）之**導入專屬參數與防呆紅線**。

---

## 1. 80/20 適用範圍與防呆停損規則

- **80% 主力目標**：標準 DOM 架構網頁系統（React / Vue / Next.js / SSR）、電商、內容平台與一般 SaaS 後台表單。
- **20% 降級／排除區**：CAPTCHA / Cloudflare Turnstile、複雜第三方 SSO / 2FA、重度 Canvas / WebGL、多層嵌套 iframe。
- **防呆紅線**：
  - 偵測到 `captcha_detected: true` → 立即暫停並回報人類，禁止重試燒 Token。
  - 偵測到 `auth_wall_detected: true` 且未提供 `storage_state.json` → 自動降級為 `public-smoke-only`（僅測公開頁），並提示人類補上登入態。

---

## 2. 測項分類標準（Smoke vs. Essential）

| 類型 | Marker | 目標 | 數量建議 | 操作邊界 |
| :--- | :--- | :--- | :---: | :--- |
| **Smoke Test** | `smoke`, `p0` | 廣度、快、唯讀：驗證主路由 HTTP `< 400`、核心 UI 區塊可見、無 Same-Origin JS 例外或 `5xx` | 1～5 條（依主路由數） | **嚴格唯讀（Read-Only）** |
| **Essential Test** | `essential`, `p0` / `p1` | 深度保護核心商業路徑（如搜尋 → 詳情 → 加入購物車，或核心 CRUD 閉環） | **嚴格限縮 1～3 條** | 僅允許於測試/Demo/可逆環境執行寫入 |

---

## 3. 資料安全與探勘紀律

1. 預設 Read-Only 優先；未獲人類明確授權，**禁止點擊具不可逆破壞性之動作**（如 `Delete Account`、`Pay`、`Checkout`、`Place Order`、`Send Email`、`Reset DB`）。
2. 所有日誌、探勘報告與錯誤監聽皆必須**剝離 URL Query String**，避免外洩 Token / API Key。
3. 驗證外部第三方連結時，優先檢查元素可見性與 `href` 屬性，不在 PR 必跑測試中跨站導航外部網域。

---

## 4. Same-Origin 嚴格健康檢查規則（`conftest.py`）

`conftest_template.py` 內建 `monitor_page_health` Fixture，所有生成測試預設啟用：
- **Same-Origin 失敗條件（嚴格）**：
  - 未捕獲瀏覽器 JS 例外（`pageerror`）
  - 同源請求回傳 HTTP `>= 500`
- **Third-Party 雜訊處理（寬鬆）**：
  - 外部廣告、分析（GA / Sentry / 第三方 CDN）之 Console Error 或網路失敗僅記錄 `WARNING`，不直接造成測試失敗。
- **Allowlist 覆蓋**：可透過環境變數 `HEALTH_ALLOWLIST`（逗號分隔子字串）排除已知無害警告。

---

## 5. Stage 4 閉環自癒與防作弊紅線

1. **重試上限**：最多 **3 次**（Retry 1 使用 `balanced` 模型；Retry 2～3 自動升級 `reasoning` 模型）；滿 3 次仍未通過即強制停損回報。
2. **禁止弱化斷言（No Assertion Weakening）**：
   - 嚴禁透過刪除 `expect(...)`、放寬條件（例如把精準文字改成僅判斷頁面非空）或加入 `try/except: pass` 來換取綠燈。
3. **腳本錯 vs. 真 SUT Bug 分流**：
   - **腳本錯誤**（Locator 不準、等待時機不當、測試前置漏步驟）：修正程式碼並重跑。
   - **真 SUT Bug**（系統確實回傳 `500`、核心元素缺失、業務結果與規格不符）：保留原始嚴格斷言，標記 `@pytest.mark.xfail(reason="SUT bug: <details>", strict=False)` 並於 `onboarding_summary.md` 明確回報。
