"""Stage 2a Deterministic Strategy & Model Routing Engine (`tools/router.py`).

Evaluates `discovery_signals.json` against `specs/strategy_routing.yaml` and
`specs/model_routing.yaml` to produce repeatable, auditable decisions:
- Matched Test Strategy Profile & Smoke/Essential budgets
- Target Blueprint (`01`~`05`), resolved template path, and automatic fallback (if unbuilt)
- Stage-by-stage Model Tiers & Provider mappings (including Stage 4 retry escalation)
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import yaml

AGENT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STRATEGY_YAML = AGENT_ROOT / "specs" / "strategy_routing.yaml"
DEFAULT_MODEL_YAML = AGENT_ROOT / "specs" / "model_routing.yaml"


@dataclass(frozen=True)
class RoutingDecision:
    target_url: str
    strategy_profile: str
    strategy_description: str
    smoke_budget: str
    essential_budget: str
    target_blueprint: str
    resolved_blueprint: str
    template_path: str
    conftest_path: str
    repo_blueprint: str
    degraded: bool
    upgrade_note: str | None
    provider: str
    stage_models: dict[str, Any]


def load_yaml(path: Path) -> dict[str, Any]:
    """Load a YAML configuration file safely."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"Expected YAML mapping in {path}")
    return data


def _evaluate_condition(signals: dict[str, Any], condition: dict[str, Any]) -> bool:
    """Evaluate a single declarative `when:` block from strategy_routing.yaml."""
    if condition.get("default") is True:
        return True

    if "any" in condition:
        for flag in condition["any"]:
            if flag == "pages_discovered_gte_4":
                if int(signals.get("pages_discovered", 0)) >= 4:
                    return True
            elif bool(signals.get(flag, False)):
                return True
        return False

    if "api_endpoints_count_gte" in condition:
        return int(signals.get("api_endpoints_count", 0)) >= int(condition["api_endpoints_count_gte"])

    if "nav_modules_count_gte" in condition:
        return int(signals.get("nav_modules_count", 0)) >= int(condition["nav_modules_count_gte"])

    return False


def resolve_blueprint(
    target_blueprint: str,
    strategy_cfg: dict[str, Any],
) -> tuple[str, dict[str, Any], bool, str | None]:
    """Resolve target blueprint to an available template, applying fallback_map when unbuilt."""
    available: dict[str, Any] = strategy_cfg.get("available_templates", {})
    if target_blueprint in available:
        return target_blueprint, available[target_blueprint], False, None

    fallback_map: dict[str, Any] = strategy_cfg.get("fallback_map", {})
    if target_blueprint in fallback_map:
        entry = fallback_map[target_blueprint]
        fallback_name = entry["fallback_to"]
        return fallback_name, available[fallback_name], True, entry.get("upgrade_note")

    # Safe ultimate fallback to simplest available template
    fallback_name = next(iter(available))
    return (
        fallback_name,
        available[fallback_name],
        True,
        f"Blueprint {target_blueprint!r} unavailable; degraded to {fallback_name!r}.",
    )


def resolve_model_plan(
    model_cfg: dict[str, Any],
    *,
    resolved_blueprint: str,
    provider: str | None = None,
) -> tuple[str, dict[str, Any]]:
    """Resolve abstract tiers (fast/balanced/reasoning) to concrete provider models."""
    active_provider = provider or model_cfg.get("default_provider", "antigravity_subagent")
    profiles: dict[str, dict[str, str]] = model_cfg.get("provider_profiles", {})
    if active_provider not in profiles:
        raise ValueError(
            f"Unknown provider {active_provider!r}. Available: {sorted(profiles.keys())}"
        )

    tier_map = profiles[active_provider]
    stages = model_cfg["stages"]

    stage3_cfg = stages["stage3_code_generation"]
    complex_templates = set(stage3_cfg.get("complex_templates", []))
    stage3_tier = (
        stage3_cfg.get("complex_template_tier", "balanced")
        if resolved_blueprint in complex_templates
        else stage3_cfg["tier"]
    )

    stage4_cfg = stages["stage4_self_healing"]
    retry_schedule: dict[str, dict[str, str]] = {}
    for retry_num, tier in sorted(stage4_cfg["retry_tiers"].items(), key=lambda kv: int(kv[0])):
        retry_schedule[f"retry_{retry_num}"] = {
            "tier": tier,
            "model": tier_map[tier],
        }

    plan = {
        "stage1_explore_summary": {
            "tier": stages["stage1_explore_summary"]["tier"],
            "model": tier_map[stages["stage1_explore_summary"]["tier"]],
        },
        "stage2_plan_alignment": {
            "tier": stages["stage2_plan_alignment"]["tier"],
            "model": tier_map[stages["stage2_plan_alignment"]["tier"]],
        },
        "stage3_code_generation": {
            "tier": stage3_tier,
            "model": tier_map[stage3_tier],
        },
        "stage4_self_healing": {
            "max_retries": int(stage4_cfg["max_retries"]),
            "retries": retry_schedule,
        },
    }
    return active_provider, plan


def decide_routing(
    signals: dict[str, Any],
    strategy_cfg: dict[str, Any],
    model_cfg: dict[str, Any],
    *,
    provider: str | None = None,
) -> RoutingDecision:
    """Evaluate discovery signals and return a full Strategy + Blueprint + Model decision."""
    matched_rule: dict[str, Any] | None = None
    for rule in strategy_cfg.get("rules", []):
        if _evaluate_condition(signals, rule.get("when", {})):
            matched_rule = rule
            break

    if matched_rule is None:
        raise ValueError("strategy_routing.yaml must contain a fallback `default: true` rule.")

    target_bp = matched_rule["target_template"]
    resolved_bp, bp_info, degraded, upgrade_note = resolve_blueprint(target_bp, strategy_cfg)
    active_provider, stage_models = resolve_model_plan(
        model_cfg,
        resolved_blueprint=resolved_bp,
        provider=provider,
    )

    return RoutingDecision(
        target_url=str(signals.get("target_url", "")),
        strategy_profile=matched_rule["name"],
        strategy_description=matched_rule["description"],
        smoke_budget=matched_rule["smoke_budget"],
        essential_budget=matched_rule["essential_budget"],
        target_blueprint=target_bp,
        resolved_blueprint=resolved_bp,
        template_path=bp_info["template_path"],
        conftest_path=bp_info["conftest_path"],
        repo_blueprint=bp_info.get("repo_blueprint", ""),
        degraded=degraded,
        upgrade_note=upgrade_note,
        provider=active_provider,
        stage_models=stage_models,
    )


def render_routing_markdown(decision: RoutingDecision) -> str:
    """Render deterministic routing decision as Markdown for Stage 2 HITL review."""
    lines = [
        f"# Stage 2a Routing Decision — `{decision.target_url}`",
        "",
        "## Strategy & Blueprint Selection",
        "",
        "| Field | Decision |",
        "| :--- | :--- |",
        f"| Strategy Profile | `{decision.strategy_profile}` |",
        f"| Rationale | {decision.strategy_description} |",
        f"| Smoke Budget | {decision.smoke_budget} |",
        f"| Essential Budget | {decision.essential_budget} |",
        f"| Target Blueprint | `{decision.target_blueprint}` |",
        f"| Resolved Blueprint | `{decision.resolved_blueprint}` (degraded: `{decision.degraded}`) |",
        f"| Repo Exemplar | `{decision.repo_blueprint}` |",
        f"| Starter Template | `{decision.template_path}` |",
        f"| Seed Conftest | `{decision.conftest_path}` |",
        "",
    ]

    if decision.degraded and decision.upgrade_note:
        lines.extend(
            [
                "> [!NOTE]",
                f"> **Upgrade Advisory**: {decision.upgrade_note}",
                "",
            ]
        )

    lines.extend(
        [
            f"## Model Routing Plan (`provider: {decision.provider}`)",
            "",
            "| Stage | Tier | Resolved Model |",
            "| :--- | :-: | :--- |",
            f"| Stage 1 — Explore Summary | `{decision.stage_models['stage1_explore_summary']['tier']}` | `{decision.stage_models['stage1_explore_summary']['model']}` |",
            f"| Stage 2 — Plan Alignment (Planner) | `{decision.stage_models['stage2_plan_alignment']['tier']}` | `{decision.stage_models['stage2_plan_alignment']['model']}` |",
            f"| Stage 3 — Code Generation (Generator) | `{decision.stage_models['stage3_code_generation']['tier']}` | `{decision.stage_models['stage3_code_generation']['model']}` |",
        ]
    )
    for retry_key, info in decision.stage_models["stage4_self_healing"]["retries"].items():
        lines.append(
            f"| Stage 4 — Self-Healing (`{retry_key}`) | `{info['tier']}` | `{info['model']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Stage 2a Strategy & Model Routing CLI")
    parser.add_argument("--signals", type=Path, required=True, help="Path to discovery_signals.json")
    parser.add_argument("--strategy-config", type=Path, default=DEFAULT_STRATEGY_YAML)
    parser.add_argument("--model-config", type=Path, default=DEFAULT_MODEL_YAML)
    parser.add_argument("--provider", default=None, help="Override provider profile from model_routing.yaml")
    parser.add_argument("--output", type=Path, default=None, help="Optional Markdown output path")
    parser.add_argument("--json", action="store_true", help="Print decision JSON to stdout")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    signals = json.loads(args.signals.read_text(encoding="utf-8"))
    strategy_cfg = load_yaml(args.strategy_config)
    model_cfg = load_yaml(args.model_config)

    decision = decide_routing(signals, strategy_cfg, model_cfg, provider=args.provider)
    markdown = render_routing_markdown(decision)

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(markdown, encoding="utf-8")

    if args.json:
        print(json.dumps(asdict(decision), indent=2, ensure_ascii=False))
    else:
        print(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
