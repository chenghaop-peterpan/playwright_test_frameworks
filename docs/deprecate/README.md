# 已封存／歷史規劃文件（Archived & Obsolete Docs）

本目錄收錄專案建置期間（Phase 0 ~ Phase 8）已完成或已被最新實作取代的歷史規劃、早期草稿與階段開發清單，以保持根目錄 [`README.md`](../../README.md) 與現行活文件（Living Documentation）精簡聚焦。

> [!NOTE]
> 以下文件僅供回顧設計演進脈絡，**不再作為現行開發或執行依據**。請改參閱現行文件：
> - 專案總覽與操作指南：[`README.md`](../../README.md)
> - 正式測試策略規格（SSOT）：[`docs/specs/test-strategy-spec.md`](../specs/test-strategy-spec.md)
> - Autonomous QA Onboarding Agent 現行規格：[`docs/specs/qa-onboarding-agent-spec.md`](../specs/qa-onboarding-agent-spec.md)
> - 0 → 1 工作流與人機協作指南：[`docs/test-strategy-and-ai-workflow.md`](../test-strategy-and-ai-workflow.md)
> - 日誌與可觀測性指南：[`docs/logging-best-practices.md`](../logging-best-practices.md)
> - AI Agent 硬性執行護欄：[`AGENTS.md`](../../AGENTS.md)

---

## 封存文件清單

| 封存檔案 | 原位置 | 封存原因 | 現行取代文件 |
| :--- | :--- | :--- | :--- |
| [`incremental-commit-roadmap.md`](./incremental-commit-roadmap.md) | `README.md`（原 `#01`～`#38` 開發清單） | Phase 0 ~ Phase 8 全部 38 個開發里程碑皆已完成 | [`README.md`](../../README.md) |
| [`2027-01-01-ai-qa-0-to-1-bootstrap-plan.md`](./2027-01-01-ai-qa-0-to-1-bootstrap-plan.md) | `docs/plan/` | 專案初期會議紀錄；Step 1 ~ 9 全數完成，且早期「3 顆獨立 Skill 構想」已整合實作為 `qa-onboarding-agent/` | [`docs/test-strategy-and-ai-workflow.md`](../test-strategy-and-ai-workflow.md)、[`qa-onboarding-agent/README.md`](../../qa-onboarding-agent/README.md) |
| [`2027-01-01-autonomous-qa-onboarding-agent-spec.md`](./2027-01-01-autonomous-qa-onboarding-agent-spec.md) | `docs/plan/` | Phase 1.5 初期設計快照（含建置前之過渡降級說明與歷史 Todo List），現行架構已全面解鎖 `01`～`05` | [`docs/specs/qa-onboarding-agent-spec.md`](../specs/qa-onboarding-agent-spec.md) |
