# 03. Vertical Slice / Domain-Driven (`03-vertical-slice/`)

> 狀態：🚧 Planned（Phase 3）

## 架構定位
- **目標網站**：[OrangeHRM Demo](https://opensource-demo.orangehrmlive.com)
- **設計目標**：高內聚、低耦合的垂直切片模組結構，每個業務領域（`auth`、`pim`、`leave`）自行封裝 Page Object、測試案例與測試資料，共用元件與 Fixture 置於 `shared/` 並由 `pytest_plugins` 統一載入。
- **核心套件**：`pytest`, `pytest-playwright`

## 預計實作內容
- `auth`：Admin 正常登入與無效憑證驗證。
- `pim`：透過共用 `sidebar.py` 導覽至 PIM 模組，搜尋員工並驗證表格渲染。
- `leave`：導覽至 Leave 模組並驗證請假清單篩選介面。

