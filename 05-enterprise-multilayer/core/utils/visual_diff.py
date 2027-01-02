"""Lightweight Pillow-based visual regression comparison helper.

Provides deterministic screenshot diffing with `--update-snapshots` support,
animation disabling, configurable pixel mismatch tolerance, and diff artifact output.
"""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import Locator

from config.settings import PROJECT_ROOT

DIFF_OUTPUT_DIR = PROJECT_ROOT / "test-results" / "visual"


def _compute_mismatch_ratio(expected: Image.Image, actual: Image.Image) -> tuple[float, Image.Image]:
    """Return fraction of pixels whose per-channel RGB delta exceeds anti-aliasing jitter."""
    exp_rgb = expected.convert("RGB")
    act_rgb = actual.convert("RGB")

    if exp_rgb.size != act_rgb.size:
        raise AssertionError(
            f"Visual snapshot dimensions changed: expected {exp_rgb.size}, got {act_rgb.size}"
        )

    diff = ImageChops.difference(exp_rgb, act_rgb)
    # Sum RGB channel differences per pixel; ignore tiny subpixel jitter <= 15
    gray = diff.convert("L")
    total_pixels = gray.width * gray.height
    pixels = gray.get_flattened_data() if hasattr(gray, "get_flattened_data") else gray.getdata()
    mismatched_pixels = sum(1 for value in pixels if value > 15)
    return mismatched_pixels / total_pixels, diff


def assert_visual_snapshot(
    target: Locator,
    baseline_path: Path,
    *,
    update_snapshots: bool = False,
    max_diff_ratio: float = 0.02,
) -> None:
    """Capture target screenshot with animations disabled and compare against baseline PNG."""
    actual_bytes = target.screenshot(animations="disabled")
    actual_image = Image.open(BytesIO(actual_bytes))

    if update_snapshots:
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        actual_image.save(baseline_path)
        return

    if not baseline_path.is_file():
        raise AssertionError(
            f"Visual baseline missing: {baseline_path}. "
            "Run with `--update-snapshots` to generate the reference baseline."
        )

    expected_image = Image.open(baseline_path)
    mismatch_ratio, diff_image = _compute_mismatch_ratio(expected_image, actual_image)

    if mismatch_ratio > max_diff_ratio:
        DIFF_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        actual_out = DIFF_OUTPUT_DIR / f"{baseline_path.stem}-actual.png"
        diff_out = DIFF_OUTPUT_DIR / f"{baseline_path.stem}-diff.png"
        actual_image.save(actual_out)
        diff_image.save(diff_out)
        raise AssertionError(
            f"Visual regression detected for {baseline_path.name}: "
            f"mismatch={mismatch_ratio:.4%} exceeds threshold={max_diff_ratio:.4%}. "
            f"Artifacts saved to {actual_out} and {diff_out}."
        )
