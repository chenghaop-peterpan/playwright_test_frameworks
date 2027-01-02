---
name: qa-onboarding
description: Autonomous Playwright (Python/Pytest) 0-to-1 QA onboarding skill orchestrating Stage 0 to Stage 4 (Explorer -> Planner + HITL -> Generator -> Healer) using deterministic YAML strategy/model routing and 01-05 golden blueprints.
---

# QA Onboarding Agent Skill (`Start → End` CUJ SOP)

Use this skill when onboarding an unknown web System Under Test (SUT) into a CI-ready, zero-runtime-token **Playwright (Python / Pytest)** test suite within hours.

> **Governance Dependencies (MUST READ FIRST)**:
> - SSOT Test Strategy Spec: `docs/specs/test-strategy-spec.md`
> - Onboarding Guardrails: `qa-onboarding-agent/specs/strategy_spec.md`
> - Model Routing Policy: `qa-onboarding-agent/specs/model_routing.yaml`
> - Strategy Routing Policy: `qa-onboarding-agent/specs/strategy_routing.yaml`
> - Monorepo Guardrails: `AGENTS.md`

---

## Stage 0: Discovery Profile Selection

Collect inputs from the user:
1. `TARGET_URL` (required)
2. `TARGET_SLUG` (short kebab-case folder name under `qa-onboarding-agent/workspace/<slug>/`)
3. Optional `STORAGE_STATE_PATH` (never commit `storage_state.json` to version control)

Choose discovery profile (`--profile auto` resolves automatically):
- `public-spa`: unauthenticated SPA / public content site
- `auth-gated`: authenticated SaaS / e-commerce / admin app with `storage_state.json`
- `ui-api-dual`: frontend + REST/GraphQL backend

---

## Stage 1: Hybrid Strategic Exploration (Explorer — `fast` tier)

Run the deterministic Playwright ARIA Snapshot explorer:

```bash
uv run --directory qa-onboarding-agent python tools/explorer.py \
  --url "<TARGET_URL>" \
  --profile auto \
  --max-depth 2 \
  --max-pages 10 \
  --output-dir "workspace/<TARGET_SLUG>"
```

*(Append `--storage-state "workspace/<TARGET_SLUG>/storage_state.json"` if pre-authenticated.)*

### Mandatory 80/20 Fail-Fast Gate
Inspect `workspace/<TARGET_SLUG>/discovery_signals.json` and `discovery_report.md`:
- If `captcha_detected == true`: **STOP IMMEDIATELY** and report the challenge to the user. Never attempt to solve or retry CAPTCHAs.
- If `unauthenticated_auth_wall == true`: inform the user that deep routes require `storage_state.json`, and either pause for auth state or degrade strictly to `public-smoke-only`.

*(Optional escalation: for unusually interactive multi-step forms that read-only BFS cannot reach, supplement Stage 1 interactively with `@playwright/mcp` while keeping the same read-only safety rails.)*

---

## Stage 2: Strategy Routing, Test Plan Alignment & HITL Gate (Planner — `reasoning` tier)

### Stage 2a — Deterministic Strategy & Model Resolution
Run `tools/router.py`:

```bash
uv run --directory qa-onboarding-agent python tools/router.py \
  --signals "workspace/<TARGET_SLUG>/discovery_signals.json" \
  --provider antigravity_subagent \
  --output "workspace/<TARGET_SLUG>/routing_decision.md"
```

### Stage 2b — High-Reasoning Plan Authoring (`reasoning` tier)
Read `discovery_report.md`, `routing_decision.md`, and `specs/strategy_spec.md`, then write `workspace/<TARGET_SLUG>/test_plan.md` containing:
1. Recommended Strategy Profile, Blueprint (`01`~`05`), and any downgrade/upgrade advisory.
2. **Smoke Tests** (read-only, broad, HTTP `< 400`, core UI visible, 0 same-origin `5xx` / `pageerror`).
3. **Essential Tests** (strictly **1–3** business-critical E2E journeys with verified ARIA locators).
4. Explicit **Out-of-Scope** list.

### Mandatory Human-in-the-Loop (HITL) Pause
Present `workspace/<TARGET_SLUG>/test_plan.md` to the user and **PAUSE for 1–2 minutes of review**. Do NOT generate test code until the user approves or edits the scope.

---

## Stage 3: Template-Driven Code Generation (Generator — `fast` / `balanced` tier)

Using the approved `test_plan.md` and the resolved Golden Blueprint (`01`~`05` repo exemplar + `specs/templates/`):
1. Deploy `specs/templates/conftest_template.py` to `tests/conftest.py` (Same-Origin strict health monitor + optional `STORAGE_STATE_PATH` seed).
2. Generate `tests/test_smoke.py` and `tests/test_essential.py` (plus POM/Slice modules when `02`/`03`/`05` is selected).
3. Enforce Locator Iron Rule: `get_by_role` > `get_by_label` / `get_by_placeholder` > `get_by_test_id`. Never use brittle absolute XPath, `time.sleep()`, or `if expect(...):`.
4. Tag every test with registered category (`smoke` / `essential`) and priority (`p0` / `p1` / `p2`) markers.

---

## Stage 4: Closed-Loop Self-Healing & Delivery (Healer — `balanced` → `reasoning` escalation)

Run `uv run --directory qa-onboarding-agent pytest` (up to **3 retries maximum**):
- **Retry 1 (`balanced` tier)**: Read `--tb=short` and `test-results/` traces; fix locator or timing issues.
- **Retry 2–3 (`reasoning` tier)**: Escalate to highest-reasoning model for deep diagnosis; hard-stop after Retry 3.

### Anti-Cheating & Honest Reporting Red Lines
1. **No Assertion Weakening**: NEVER delete or weaken `expect(...)` assertions just to force a green run.
2. **Script Bug vs. Real SUT Bug**: If failure is confirmed to be a genuine SUT defect (e.g., server `500` or missing core feature), keep the original strict assertion, annotate `@pytest.mark.xfail(reason="SUT bug: <details>", strict=False)`, and document evidence.

### Final Delivery Artifact
Write `workspace/<TARGET_SLUG>/onboarding_summary.md` summarizing:
- Discovery profile & signals
- Selected strategy profile & blueprint (`01`~`05`)
- Model tiers & retry count used per stage
- Final counts (`passed` / `xfailed` / `blocked`) and exact CI command (`uv run pytest -m "smoke or p0"`).
