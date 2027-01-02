"""Offline unit tests for Stage 2a strategy routing, fallback degradation, and model escalation."""

from __future__ import annotations

import pytest

from tools.router import (
    DEFAULT_MODEL_YAML,
    DEFAULT_STRATEGY_YAML,
    decide_routing,
    load_yaml,
    render_routing_markdown,
    resolve_blueprint,
)


@pytest.mark.unit
@pytest.mark.p0
@pytest.mark.parametrize(
    ("signals", "expected_profile", "expected_blueprint"),
    [
        (
            {"target_url": "https://blocked.test", "captcha_detected": True},
            "public-smoke-only",
            "01-feature-based",
        ),
        (
            {"target_url": "https://www.saucedemo.com", "unauthenticated_auth_wall": True},
            "public-smoke-only",
            "01-feature-based",
        ),
        (
            {"target_url": "https://practicesoftwaretesting.com", "api_endpoints_count": 5},
            "api-plus-e2e",
            "05-enterprise-multilayer",
        ),
        (
            {"target_url": "https://hrm.example.com", "nav_modules_count": 12, "has_storage_state": True},
            "modular-vertical-slice",
            "03-vertical-slice",
        ),
        (
            {"target_url": "https://saas.example.com", "has_storage_state": True, "pages_discovered": 5},
            "saas-core-e2e",
            "02-classic-pom",
        ),
        (
            {"target_url": "https://demo.playwright.dev/todomvc", "pages_discovered": 1},
            "poc-light",
            "01-feature-based",
        ),
    ],
)
def test_strategy_routing_matches_expected_profile_and_blueprint(
    signals: dict,
    expected_profile: str,
    expected_blueprint: str,
) -> None:
    """Verify deterministic rule priority across all 5 strategy profiles."""
    strategy_cfg = load_yaml(DEFAULT_STRATEGY_YAML)
    model_cfg = load_yaml(DEFAULT_MODEL_YAML)

    decision = decide_routing(signals, strategy_cfg, model_cfg)
    assert decision.strategy_profile == expected_profile
    assert decision.target_blueprint == expected_blueprint
    assert decision.resolved_blueprint == expected_blueprint
    assert decision.degraded is False


@pytest.mark.unit
@pytest.mark.p0
def test_model_routing_applies_stage_tiers_and_stage4_retry_escalation() -> None:
    """Verify fast/balanced/reasoning tiers, complex template upgrade, and Stage 4 retry escalation."""
    strategy_cfg = load_yaml(DEFAULT_STRATEGY_YAML)
    model_cfg = load_yaml(DEFAULT_MODEL_YAML)

    # Simple template (01): Stage 3 uses fast
    simple_decision = decide_routing(
        {"target_url": "https://demo.playwright.dev/todomvc", "pages_discovered": 1},
        strategy_cfg,
        model_cfg,
        provider="antigravity_subagent",
    )
    assert simple_decision.stage_models["stage1_explore_summary"] == {"tier": "fast", "model": "flash"}
    assert simple_decision.stage_models["stage2_plan_alignment"] == {"tier": "reasoning", "model": "pro"}
    assert simple_decision.stage_models["stage3_code_generation"] == {"tier": "fast", "model": "flash"}
    assert simple_decision.stage_models["stage4_self_healing"]["retries"]["retry_1"]["tier"] == "balanced"
    assert simple_decision.stage_models["stage4_self_healing"]["retries"]["retry_2"]["tier"] == "reasoning"
    assert simple_decision.stage_models["stage4_self_healing"]["retries"]["retry_3"]["tier"] == "reasoning"

    # Complex template (05) with gemini_api provider: Stage 3 upgrades to balanced
    complex_decision = decide_routing(
        {"target_url": "https://practicesoftwaretesting.com", "api_endpoints_count": 6},
        strategy_cfg,
        model_cfg,
        provider="gemini_api",
    )
    assert complex_decision.stage_models["stage3_code_generation"] == {
        "tier": "balanced",
        "model": "gemini-2.5-pro",
    }
    markdown = render_routing_markdown(complex_decision)
    assert "api-plus-e2e" in markdown
    assert "05-enterprise-multilayer" in markdown


@pytest.mark.unit
@pytest.mark.p1
def test_unbuilt_blueprint_triggers_graceful_fallback_with_upgrade_note() -> None:
    """Verify requesting an unbuilt blueprint gracefully falls back and includes an upgrade note."""
    strategy_cfg = load_yaml(DEFAULT_STRATEGY_YAML)
    resolved, info, degraded, note = resolve_blueprint("06-distributed-grid", strategy_cfg)
    assert resolved == "05-enterprise-multilayer"
    assert degraded is True
    assert note is not None and "05-enterprise-multilayer" in note
    assert info["repo_blueprint"] == "../05-enterprise-multilayer"
