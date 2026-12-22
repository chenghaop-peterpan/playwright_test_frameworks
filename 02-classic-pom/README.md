# 02. Classic POM + Fixtures (`02-classic-pom/`)

> 狀態：🚧 Planned（Phase 2）

## 架構定位
- **目標網站**：[SauceDemo](https://www.saucedemo.com)
- **設計目標**：業界標準 Page Object Model，結合可重用 UI Component、`conftest.py` Fixture 注入與 `storage_state` 登入態復用。
- **核心套件**：`pytest`, `pytest-playwright`

## 預計實作內容
- 參數化登入測試（`standard_user` 正常登入、`locked_out_user` 錯誤訊息驗證）。
- 透過 `.auth/user.json`（`storage_state`）重用已登入狀態。
- 商品排序、加入 2 件商品至購物車、驗證 Navbar 徽章計數並完成結帳流程。

