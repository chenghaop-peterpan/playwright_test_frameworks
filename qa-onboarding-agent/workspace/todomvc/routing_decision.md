# Stage 2a Routing Decision — `https://demo.playwright.dev/todomvc`

## Strategy & Blueprint Selection

| Field | Decision |
| :--- | :--- |
| Strategy Profile | `poc-light` |
| Rationale | Zero-overengineering feature-based strategy for lightweight public SPAs and rapid POCs. |
| Smoke Budget | 1-2 primary routes |
| Essential Budget | 1-2 core feature journeys |
| Target Blueprint | `01-feature-based` |
| Resolved Blueprint | `01-feature-based` (degraded: `False`) |
| Repo Exemplar | `../01-feature-based` |
| Starter Template | `specs/templates/tier1_feature_based.py` |
| Seed Conftest | `specs/templates/conftest_template.py` |

## Model Routing Plan (`provider: antigravity_subagent`)

| Stage | Tier | Resolved Model |
| :--- | :-: | :--- |
| Stage 1 — Explore Summary | `fast` | `flash` |
| Stage 2 — Plan Alignment (Planner) | `reasoning` | `pro` |
| Stage 3 — Code Generation (Generator) | `fast` | `flash` |
| Stage 4 — Self-Healing (`retry_1`) | `balanced` | `inherit` |
| Stage 4 — Self-Healing (`retry_2`) | `reasoning` | `pro` |
| Stage 4 — Self-Healing (`retry_3`) | `reasoning` | `pro` |
