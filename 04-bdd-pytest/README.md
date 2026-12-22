# 04. BDD Behavior-Driven Development (`04-bdd-pytest/`)

> 狀態：🚧 Planned（Phase 4）

## 架構定位
- **目標網站**：[SauceDemo](https://www.saucedemo.com)
- **設計目標**：使用 Gherkin（`.feature`）撰寫活文件（Living Documentation），結合 `pytest-bdd` Step Definitions 與底層 Page Object Model。
- **核心套件**：`pytest`, `pytest-playwright`, `pytest-bdd`

## 預計實作內容
- `login.feature`：以 `Scenario Outline` 測試 `standard_user` 與 `locked_out_user`。
- `shopping_cart.feature`：已登入使用者加入商品後，驗證購物車徽章顯示 `"1"` 且商品出現在購物車內。

