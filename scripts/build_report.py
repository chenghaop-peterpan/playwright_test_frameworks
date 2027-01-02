"""Aggregate pytest JUnit XML results and Playwright artifacts into a tabbed HTML dashboard.

Pure Python 3.11+ standard-library script (zero third-party dependencies, no root .venv).
Supports both:
  1. Single-file local dashboard mode (`--output reports/index.html`)
  2. GitHub Pages daily site mode (`--site-dir _site`) with rolling daily snapshots
     under `history/YYYY-MM-DD/index.html`, `history/manifest.json`, and 30-day pruning.

Usage:
    uv run --no-project python scripts/build_report.py
    uv run --no-project python scripts/build_report.py --open
    uv run --no-project python scripts/build_report.py --site-dir _site --retention-days 30
"""

from __future__ import annotations

import argparse
import base64
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil
import sys
import webbrowser
import xml.etree.ElementTree as ET

REPO_ROOT = Path(__file__).resolve().parent.parent
TAIPEI_TZ = timezone(timedelta(hours=8))
MAX_EMBED_IMAGE_BYTES = 2 * 1024 * 1024  # 2 MB cap per embedded screenshot
MAX_TEXT_BYTES = 16_000  # Truncate massive stdout/stderr blobs


@dataclass(frozen=True)
class ProjectSpec:
    """Static metadata describing each isolated subproject in the Monorepo."""

    project_id: str
    tab_label: str
    pattern: str
    sut_name: str
    sut_url: str


PROJECTS: tuple[ProjectSpec, ...] = (
    ProjectSpec(
        project_id="01-feature-based",
        tab_label="01 Feature-Based",
        pattern="Feature-Based (Minimal)",
        sut_name="Playwright TodoMVC",
        sut_url="https://demo.playwright.dev/todomvc",
    ),
    ProjectSpec(
        project_id="02-classic-pom",
        tab_label="02 Classic POM",
        pattern="Classic POM + Fixtures",
        sut_name="SauceDemo",
        sut_url="https://www.saucedemo.com",
    ),
    ProjectSpec(
        project_id="03-vertical-slice",
        tab_label="03 Vertical Slice",
        pattern="Vertical Slice / DDD",
        sut_name="OrangeHRM Demo",
        sut_url="https://opensource-demo.orangehrmlive.com",
    ),
    ProjectSpec(
        project_id="04-bdd-pytest",
        tab_label="04 BDD (pytest-bdd)",
        pattern="Gherkin BDD + POM",
        sut_name="SauceDemo",
        sut_url="https://www.saucedemo.com",
    ),
    ProjectSpec(
        project_id="05-enterprise-multilayer",
        tab_label="05 Enterprise Multi-Layer",
        pattern="API + Mock + E2E + Visual",
        sut_name="Practice Software Testing",
        sut_url="https://practicesoftwaretesting.com",
    ),
    ProjectSpec(
        project_id="qa-onboarding-agent",
        tab_label="QA Onboarding Agent",
        pattern="0-to-1 Autonomous Engine",
        sut_name="Multi-Site Benchmark",
        sut_url="https://demo.playwright.dev/todomvc",
    ),
)


@dataclass
class TestCaseRecord:
    """Normalized record for a single pytest test case."""

    classname: str
    name: str
    status: str  # passed | failed | error | xfailed | skipped
    duration_sec: float
    message: str = ""
    details: str = ""
    stdout: str = ""
    stderr: str = ""


@dataclass
class ImageArtifact:
    """Screenshot or visual diff image discovered under test-results/."""

    name: str
    rel_path: str
    kind: str  # visual-diff | screenshot
    data_uri: str | None
    size_kb: float


@dataclass
class TraceArtifact:
    """Playwright trace.zip artifact with ready-to-run viewer command."""

    name: str
    rel_path: str
    view_command: str


@dataclass
class WorkspaceDoc:
    """Markdown deliverable discovered under qa-onboarding-agent/workspace/."""

    slug: str
    filename: str
    rel_path: str
    content: str


@dataclass
class ProjectReport:
    """Aggregated report payload for one Monorepo subproject."""

    project_id: str
    tab_label: str
    pattern: str
    sut_name: str
    sut_url: str
    has_results: bool
    status: str  # passed | failed | not_run
    timestamp: str
    duration_sec: float
    total: int
    passed: int
    failed: int
    errors: int
    xfailed: int
    skipped: int
    rerun_command: str
    junit_rel_path: str
    testcases: list[TestCaseRecord] = field(default_factory=list)
    images: list[ImageArtifact] = field(default_factory=list)
    traces: list[TraceArtifact] = field(default_factory=list)
    videos: list[str] = field(default_factory=list)
    workspace_docs: list[WorkspaceDoc] = field(default_factory=list)


def _truncate(text: str | None, limit: int = MAX_TEXT_BYTES) -> str:
    if not text:
        return ""
    cleaned = text.strip()
    if len(cleaned) <= limit:
        return cleaned
    return f"{cleaned[:limit]}\n... [truncated {len(cleaned) - limit} chars]"


def _safe_float(raw: str | None) -> float:
    try:
        return float(raw or 0.0)
    except ValueError:
        return 0.0


def _validate_run_date(raw_date: str | None) -> str:
    """Return validated YYYY-MM-DD run date (defaults to current Taipei UTC+8 date)."""
    if not raw_date:
        return datetime.now(TAIPEI_TZ).strftime("%Y-%m-%d")
    datetime.strptime(raw_date, "%Y-%m-%d")
    return raw_date


def parse_junit_xml(junit_path: Path) -> tuple[list[TestCaseRecord], float, str]:
    """Parse a pytest JUnit XML file into normalized test case records."""
    tree = ET.parse(junit_path)
    root = tree.getroot()

    suites: list[ET.Element]
    if root.tag == "testsuite":
        suites = [root]
    elif root.tag == "testsuites":
        suites = list(root.findall("testsuite"))
    else:
        suites = []

    records: list[TestCaseRecord] = []
    suite_time = 0.0
    suite_timestamp = ""

    for suite in suites:
        suite_time += _safe_float(suite.attrib.get("time"))
        if not suite_timestamp and suite.attrib.get("timestamp"):
            suite_timestamp = suite.attrib["timestamp"]

        for tc in suite.findall("testcase"):
            classname = tc.attrib.get("classname", "")
            name = tc.attrib.get("name", "unnamed")
            duration = _safe_float(tc.attrib.get("time"))

            failure = tc.find("failure")
            error = tc.find("error")
            skipped = tc.find("skipped")
            stdout = _truncate(tc.findtext("system-out"))
            stderr = _truncate(tc.findtext("system-err"))

            if failure is not None:
                status = "failed"
                message = failure.attrib.get("message", "Test failed")
                details = _truncate(failure.text)
            elif error is not None:
                status = "error"
                message = error.attrib.get("message", "Test error")
                details = _truncate(error.text)
            elif skipped is not None:
                skip_type = skipped.attrib.get("type", "")
                status = "xfailed" if "xfail" in skip_type.lower() else "skipped"
                message = skipped.attrib.get("message", "")
                details = _truncate(skipped.text)
            else:
                status = "passed"
                message = ""
                details = ""

            records.append(
                TestCaseRecord(
                    classname=classname,
                    name=name,
                    status=status,
                    duration_sec=round(duration, 3),
                    message=message,
                    details=details,
                    stdout=stdout,
                    stderr=stderr,
                )
            )

    if not suite_timestamp:
        mtime = datetime.fromtimestamp(junit_path.stat().st_mtime, tz=timezone.utc)
        suite_timestamp = mtime.astimezone(TAIPEI_TZ).strftime("%Y-%m-%d %H:%M:%S")
    else:
        suite_timestamp = suite_timestamp.replace("T", " ").split(".")[0]

    if suite_time == 0.0 and records:
        suite_time = sum(r.duration_sec for r in records)

    return records, round(suite_time, 3), suite_timestamp


def collect_artifacts(
    project_dir: Path, project_id: str, repo_root: Path
) -> tuple[list[ImageArtifact], list[TraceArtifact], list[str], list[WorkspaceDoc]]:
    """Scan `<project>/test-results/` and optional onboarding workspace docs."""
    results_dir = project_dir / "test-results"
    images: list[ImageArtifact] = []
    traces: list[TraceArtifact] = []
    videos: list[str] = []
    workspace_docs: list[WorkspaceDoc] = []

    if results_dir.exists():
        for file_path in sorted(results_dir.rglob("*")):
            if not file_path.is_file():
                continue
            rel_from_proj = file_path.relative_to(project_dir).as_posix()
            rel_from_repo = file_path.relative_to(repo_root).as_posix()
            suffix = file_path.suffix.lower()

            if suffix in {".png", ".jpg", ".jpeg"}:
                size_bytes = file_path.stat().st_size
                mime = "image/png" if suffix == ".png" else "image/jpeg"
                data_uri: str | None = None
                if size_bytes <= MAX_EMBED_IMAGE_BYTES:
                    encoded = base64.b64encode(file_path.read_bytes()).decode("ascii")
                    data_uri = f"data:{mime};base64,{encoded}"
                kind = (
                    "visual-diff"
                    if ("diff" in file_path.stem.lower() or "actual" in file_path.stem.lower())
                    else "screenshot"
                )
                images.append(
                    ImageArtifact(
                        name=f"{file_path.parent.name}/{file_path.name}",
                        rel_path=rel_from_repo,
                        kind=kind,
                        data_uri=data_uri,
                        size_kb=round(size_bytes / 1024, 1),
                    )
                )
            elif file_path.name == "trace.zip":
                traces.append(
                    TraceArtifact(
                        name=file_path.parent.name,
                        rel_path=rel_from_repo,
                        view_command=(
                            f"uv run --directory {project_id} playwright show-trace {rel_from_proj}"
                        ),
                    )
                )
            elif suffix == ".webm":
                videos.append(rel_from_repo)

    workspace_dir = project_dir / "workspace"
    if project_id == "qa-onboarding-agent" and workspace_dir.exists():
        for md_path in sorted(workspace_dir.rglob("*.md")):
            if not md_path.is_file():
                continue
            workspace_docs.append(
                WorkspaceDoc(
                    slug=md_path.parent.name,
                    filename=md_path.name,
                    rel_path=md_path.relative_to(repo_root).as_posix(),
                    content=_truncate(md_path.read_text(encoding="utf-8", errors="replace"), 24_000),
                )
            )

    return images, traces, videos, workspace_docs


def _empty_project_report(
    spec: ProjectSpec,
    rerun_command: str,
    junit_rel: str,
    images: list[ImageArtifact],
    traces: list[TraceArtifact],
    videos: list[str],
    workspace_docs: list[WorkspaceDoc],
) -> ProjectReport:
    return ProjectReport(
        project_id=spec.project_id,
        tab_label=spec.tab_label,
        pattern=spec.pattern,
        sut_name=spec.sut_name,
        sut_url=spec.sut_url,
        has_results=False,
        status="not_run",
        timestamp="—",
        duration_sec=0.0,
        total=0,
        passed=0,
        failed=0,
        errors=0,
        xfailed=0,
        skipped=0,
        rerun_command=rerun_command,
        junit_rel_path=junit_rel,
        images=images,
        traces=traces,
        videos=videos,
        workspace_docs=workspace_docs,
    )


def build_project_report(spec: ProjectSpec, repo_root: Path) -> ProjectReport:
    """Collect JUnit XML results and diagnostic artifacts for one subproject."""
    project_dir = repo_root / spec.project_id
    junit_path = project_dir / "test-results" / "junit.xml"
    images, traces, videos, workspace_docs = collect_artifacts(
        project_dir, spec.project_id, repo_root
    )

    rerun_command = f"uv run --directory {spec.project_id} pytest"
    junit_rel = f"{spec.project_id}/test-results/junit.xml"

    if not junit_path.exists():
        return _empty_project_report(
            spec, rerun_command, junit_rel, images, traces, videos, workspace_docs
        )

    records, duration_sec, timestamp = parse_junit_xml(junit_path)
    if not records:
        return _empty_project_report(
            spec, rerun_command, junit_rel, images, traces, videos, workspace_docs
        )

    passed = sum(1 for r in records if r.status == "passed")
    failed = sum(1 for r in records if r.status == "failed")
    errors = sum(1 for r in records if r.status == "error")
    xfailed = sum(1 for r in records if r.status == "xfailed")
    skipped = sum(1 for r in records if r.status == "skipped")
    total = len(records)
    status = "failed" if (failed > 0 or errors > 0) else "passed"

    return ProjectReport(
        project_id=spec.project_id,
        tab_label=spec.tab_label,
        pattern=spec.pattern,
        sut_name=spec.sut_name,
        sut_url=spec.sut_url,
        has_results=True,
        status=status,
        timestamp=timestamp,
        duration_sec=duration_sec,
        total=total,
        passed=passed,
        failed=failed,
        errors=errors,
        xfailed=xfailed,
        skipped=skipped,
        rerun_command=rerun_command,
        junit_rel_path=junit_rel,
        testcases=records,
        images=images,
        traces=traces,
        videos=videos,
        workspace_docs=workspace_docs,
    )


def build_payload(
    repo_root: Path,
    *,
    run_date: str | None = None,
    run_url: str = "",
) -> dict:
    """Assemble the complete dashboard payload across all Monorepo subprojects."""
    resolved_date = _validate_run_date(run_date)
    projects = [build_project_report(spec, repo_root) for spec in PROJECTS]
    executed = [p for p in projects if p.has_results]

    total_tests = sum(p.total for p in executed)
    total_passed = sum(p.passed for p in executed)
    total_failed = sum(p.failed for p in executed)
    total_errors = sum(p.errors for p in executed)
    total_xfailed = sum(p.xfailed for p in executed)
    total_skipped = sum(p.skipped for p in executed)
    total_duration = round(sum(p.duration_sec for p in executed), 3)
    pass_rate = round((total_passed / total_tests) * 100, 1) if total_tests > 0 else 0.0

    overall_status = (
        "not_run"
        if not executed
        else ("failed" if (total_failed + total_errors) > 0 else "passed")
    )

    return {
        "generated_at": datetime.now(TAIPEI_TZ).strftime("%Y-%m-%d %H:%M:%S UTC+8"),
        "page_context": {
            "mode": "local",
            "run_date": resolved_date,
            "run_url": run_url,
            "latest_href": "./index.html",
            "history_prefix": "./",
        },
        "summary": {
            "overall_status": overall_status,
            "suites_executed": len(executed),
            "suites_total": len(projects),
            "total": total_tests,
            "passed": total_passed,
            "failed": total_failed,
            "errors": total_errors,
            "xfailed": total_xfailed,
            "skipped": total_skipped,
            "pass_rate": pass_rate,
            "duration_sec": total_duration,
        },
        "history": [],
        "projects": [asdict(p) for p in projects],
    }


def _history_entry_from_payload(payload: dict, run_date: str, run_url: str) -> dict:
    s = payload["summary"]
    return {
        "date": run_date,
        "generated_at": payload["generated_at"],
        "overall_status": s["overall_status"],
        "suites_executed": s["suites_executed"],
        "suites_total": s["suites_total"],
        "total": s["total"],
        "passed": s["passed"],
        "failed": s["failed"],
        "errors": s["errors"],
        "xfailed": s["xfailed"],
        "skipped": s["skipped"],
        "pass_rate": s["pass_rate"],
        "duration_sec": s["duration_sec"],
        "run_url": run_url,
        "href": f"history/{run_date}/index.html",
        "project_statuses": {p["project_id"]: p["status"] for p in payload["projects"]},
    }


def load_manifest_runs(manifest_path: Path) -> list[dict]:
    """Load existing rolling daily history entries if manifest.json exists."""
    if not manifest_path.exists():
        return []
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        runs = data.get("runs", [])
        return [r for r in runs if isinstance(r, dict) and r.get("date")]
    except (json.JSONDecodeError, OSError):
        return []


def publish_site(
    payload: dict,
    site_dir: Path,
    *,
    run_date: str,
    run_url: str = "",
    retention_days: int = 30,
) -> tuple[Path, Path, list[dict]]:
    """Build a static GitHub Pages directory with latest + rolling daily snapshots."""
    if retention_days < 1:
        raise ValueError("retention_days must be >= 1")

    site_dir.mkdir(parents=True, exist_ok=True)
    history_dir = site_dir / "history"
    history_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = history_dir / "manifest.json"

    existing_runs = load_manifest_runs(manifest_path)
    by_date: dict[str, dict] = {entry["date"]: entry for entry in existing_runs}
    by_date[run_date] = _history_entry_from_payload(payload, run_date, run_url)

    sorted_dates = sorted(by_date.keys(), reverse=True)
    kept_dates = set(sorted_dates[:retention_days])
    kept_runs = [by_date[d] for d in sorted_dates[:retention_days]]

    # Prune expired date folders from history/ to keep gh-pages lean
    for child in history_dir.iterdir():
        if child.is_dir() and child.name not in kept_dates:
            shutil.rmtree(child, ignore_errors=True)

    manifest_path.write_text(
        json.dumps(
            {
                "updated_at": payload["generated_at"],
                "retention_days": retention_days,
                "runs": kept_runs,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    (site_dir / ".nojekyll").write_text("", encoding="utf-8")

    # 1. Latest root page (<site-dir>/index.html)
    latest_payload = dict(payload)
    latest_payload["history"] = kept_runs
    latest_payload["page_context"] = {
        "mode": "latest",
        "run_date": run_date,
        "run_url": run_url,
        "latest_href": "./index.html",
        "history_prefix": "./",
    }
    latest_path = site_dir / "index.html"
    latest_path.write_text(render_html(latest_payload), encoding="utf-8")

    # 2. Daily frozen snapshot (<site-dir>/history/<YYYY-MM-DD>/index.html)
    snapshot_dir = history_dir / run_date
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    snapshot_payload = dict(payload)
    snapshot_payload["history"] = kept_runs
    snapshot_payload["page_context"] = {
        "mode": "snapshot",
        "run_date": run_date,
        "run_url": run_url,
        "latest_href": "../../index.html",
        "history_prefix": "../../",
    }
    snapshot_path = snapshot_dir / "index.html"
    snapshot_path.write_text(render_html(snapshot_payload), encoding="utf-8")

    return latest_path, snapshot_path, kept_runs


def render_markdown_summary(payload: dict, *, pages_url: str = "") -> str:
    """Render a concise GitHub-Flavored Markdown summary for CI Job Summaries."""
    s = payload["summary"]
    ctx = payload.get("page_context", {})
    status_icon = {"passed": "PASS", "failed": "FAIL", "not_run": "NOT RUN"}.get(
        s["overall_status"], "UNKNOWN"
    )
    lines = [
        f"## Playwright Monorepo Daily Test Summary ({status_icon})",
        "",
        f"- **Report Date**: `{ctx.get('run_date', '—')}` | **Generated**: `{payload['generated_at']}`",
        f"- **Suites Executed**: `{s['suites_executed']} / {s['suites_total']}`",
        f"- **Total Tests**: `{s['total']}` | **Passed**: `{s['passed']}` | "
        f"**Failed/Error**: `{s['failed'] + s['errors']}` | "
        f"**XFail/Skipped**: `{s['xfailed'] + s['skipped']}` | "
        f"**Pass Rate**: `{s['pass_rate']}%` | **Duration**: `{s['duration_sec']:.2f}s`",
    ]
    if pages_url:
        lines.append(f"- **Interactive Dashboard (GitHub Pages)**: {pages_url}")
    lines.extend(
        [
            "",
            "| Subproject | Pattern | Status | Passed | Failed | XFail/Skip | Duration | Last Run |",
            "| :--- | :--- | :-: | :-: | :-: | :-: | :-: | :--- |",
        ]
    )
    for p in payload["projects"]:
        badge = {"passed": "PASS", "failed": "FAIL", "not_run": "NOT RUN"}[p["status"]]
        lines.append(
            f"| `{p['project_id']}` | {p['pattern']} | **{badge}** | "
            f"{p['passed']} / {p['total']} | {p['failed'] + p['errors']} | "
            f"{p['xfailed'] + p['skipped']} | {p['duration_sec']:.2f}s | {p['timestamp']} |"
        )
    return "\n".join(lines) + "\n"


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Playwright Test Report Dashboard</title>
  <style>
    :root {
      --bg: #f6f8fa;
      --surface: #ffffff;
      --surface-muted: #f1f5f9;
      --border: #d8dee4;
      --text: #0f172a;
      --text-muted: #475569;
      --accent: #2563eb;
      --accent-soft: #eff6ff;
      --pass: #15803d;
      --pass-bg: #dcfce7;
      --fail: #b91c1c;
      --fail-bg: #fee2e2;
      --warn: #b45309;
      --warn-bg: #fef3c7;
      --idle: #475569;
      --idle-bg: #e2e8f0;
      --code-bg: #0f172a;
      --code-text: #e2e8f0;
      --shadow: 0 1px 3px rgba(15, 23, 42, 0.06), 0 1px 2px rgba(15, 23, 42, 0.04);
      --radius: 10px;
    }

    [data-theme="dark"] {
      --bg: #0b1120;
      --surface: #111827;
      --surface-muted: #1e293b;
      --border: #283548;
      --text: #f1f5f9;
      --text-muted: #94a3b8;
      --accent: #60a5fa;
      --accent-soft: #172554;
      --pass: #4ade80;
      --pass-bg: #052e16;
      --fail: #f87171;
      --fail-bg: #450a0a;
      --warn: #fbbf24;
      --warn-bg: #451a03;
      --idle: #94a3b8;
      --idle-bg: #1e293b;
      --code-bg: #020617;
      --code-text: #cbd5e1;
      --shadow: 0 1px 4px rgba(0, 0, 0, 0.35);
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }

    header.topbar {
      position: sticky;
      top: 0;
      z-index: 50;
      background: var(--surface);
      border-bottom: 1px solid var(--border);
      box-shadow: var(--shadow);
    }

    .topbar-inner {
      max-width: 1360px;
      margin: 0 auto;
      padding: 14px 24px 0 24px;
    }

    .title-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 16px;
      flex-wrap: wrap;
      margin-bottom: 12px;
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
    }

    .brand-mark {
      width: 34px;
      height: 34px;
      border-radius: 8px;
      background: linear-gradient(135deg, #2563eb, #16a34a);
      color: #fff;
      font-weight: 800;
      font-size: 14px;
      display: flex;
      align-items: center;
      justify-content: center;
      letter-spacing: -0.5px;
    }

    .brand h1 {
      margin: 0;
      font-size: 18px;
      font-weight: 700;
      letter-spacing: -0.2px;
    }

    .subtitle {
      font-size: 12px;
      color: var(--text-muted);
    }

    .header-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      font-size: 12px;
      color: var(--text-muted);
    }

    .btn, select.date-select {
      appearance: none;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 6px 12px;
      border-radius: 7px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
      transition: background 0.15s, border-color 0.15s;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }
    .btn:hover, select.date-select:hover {
      background: var(--surface-muted);
      text-decoration: none;
    }
    select.date-select {
      padding-right: 24px;
    }

    .snapshot-banner {
      background: var(--accent-soft);
      border-bottom: 1px solid var(--border);
      padding: 8px 24px;
      font-size: 13px;
      display: none;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    .snapshot-banner.visible { display: flex; }

    .tab-bar {
      display: flex;
      gap: 4px;
      overflow-x: auto;
      scrollbar-width: thin;
      padding-bottom: 0;
    }

    .tab-btn {
      appearance: none;
      border: none;
      border-bottom: 2.5px solid transparent;
      background: transparent;
      color: var(--text-muted);
      padding: 10px 14px;
      font-size: 13px;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      white-space: nowrap;
      transition: color 0.15s, border-color 0.15s, background 0.15s;
      border-radius: 6px 6px 0 0;
    }
    .tab-btn:hover {
      color: var(--text);
      background: var(--surface-muted);
    }
    .tab-btn.active {
      color: var(--accent);
      border-bottom-color: var(--accent);
      background: var(--accent-soft);
    }

    .pill {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.2px;
    }
    .pill-pass { background: var(--pass-bg); color: var(--pass); }
    .pill-fail { background: var(--fail-bg); color: var(--fail); }
    .pill-warn { background: var(--warn-bg); color: var(--warn); }
    .pill-idle { background: var(--idle-bg); color: var(--idle); }

    main.container {
      max-width: 1360px;
      margin: 24px auto 56px auto;
      padding: 0 24px;
    }

    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(190px, 1fr));
      gap: 14px;
      margin-bottom: 20px;
    }

    .kpi-card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 16px 18px;
      box-shadow: var(--shadow);
    }
    .kpi-label {
      font-size: 12px;
      font-weight: 600;
      color: var(--text-muted);
      text-transform: uppercase;
      letter-spacing: 0.4px;
    }
    .kpi-value {
      font-size: 28px;
      font-weight: 800;
      margin-top: 4px;
      letter-spacing: -0.5px;
    }
    .kpi-sub {
      font-size: 12px;
      color: var(--text-muted);
      margin-top: 2px;
    }
    .val-pass { color: var(--pass); }
    .val-fail { color: var(--fail); }
    .val-warn { color: var(--warn); }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      box-shadow: var(--shadow);
      margin-bottom: 20px;
      overflow: hidden;
    }

    .card-header {
      padding: 14px 18px;
      border-bottom: 1px solid var(--border);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    .card-header h2 {
      margin: 0;
      font-size: 15px;
      font-weight: 700;
    }
    .card-body { padding: 16px 18px; }

    .progress-track {
      width: 100%;
      height: 10px;
      border-radius: 999px;
      background: var(--surface-muted);
      overflow: hidden;
      display: flex;
    }
    .progress-pass { background: #16a34a; height: 100%; }
    .progress-fail { background: #dc2626; height: 100%; }
    .progress-warn { background: #d97706; height: 100%; }

    .trend-bars {
      display: flex;
      align-items: flex-end;
      gap: 8px;
      height: 112px;
      padding: 10px 4px 4px 4px;
      overflow-x: auto;
    }
    .trend-bar-col {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 5px;
      min-width: 34px;
      text-decoration: none;
      color: var(--text-muted);
    }
    .trend-bar-col:hover { color: var(--text); text-decoration: none; }
    .trend-bar-track {
      width: 22px;
      height: 74px;
      background: var(--surface-muted);
      border-radius: 5px;
      display: flex;
      align-items: flex-end;
      overflow: hidden;
      border: 2px solid transparent;
    }
    .trend-bar-col.current .trend-bar-track {
      border-color: var(--accent);
    }
    .trend-bar-fill {
      width: 100%;
      border-radius: 3px 3px 0 0;
      transition: opacity 0.15s;
    }
    .trend-bar-col:hover .trend-bar-fill { opacity: 0.85; }
    .trend-fill-pass { background: #16a34a; }
    .trend-fill-fail { background: #dc2626; }
    .trend-fill-idle { background: #94a3b8; }
    .trend-date-label {
      font-size: 10px;
      font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
      white-space: nowrap;
    }

    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }
    th, td {
      padding: 11px 14px;
      text-align: left;
      border-bottom: 1px solid var(--border);
      vertical-align: middle;
    }
    th {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.4px;
      color: var(--text-muted);
      background: var(--surface-muted);
      font-weight: 700;
    }
    tr.clickable-row { cursor: pointer; transition: background 0.12s; }
    tr.clickable-row:hover { background: var(--accent-soft); }
    tbody tr:last-child td { border-bottom: none; }

    .mono {
      font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
      font-size: 12px;
    }

    .toolbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }

    .filter-group {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }
    .filter-btn {
      appearance: none;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text-muted);
      padding: 5px 11px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 600;
      cursor: pointer;
    }
    .filter-btn.active {
      background: var(--accent);
      border-color: var(--accent);
      color: #fff;
    }

    .search-input {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      padding: 6px 12px;
      border-radius: 7px;
      font-size: 13px;
      min-width: 240px;
    }

    .cmd-box {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      background: var(--surface-muted);
      border: 1px solid var(--border);
      border-radius: 7px;
      padding: 5px 10px;
      font-size: 12px;
    }

    .details-row td {
      background: var(--surface-muted);
      padding: 12px 16px;
    }

    pre.log-block {
      margin: 6px 0 0 0;
      padding: 12px 14px;
      border-radius: 8px;
      background: var(--code-bg);
      color: var(--code-text);
      font-size: 12px;
      overflow-x: auto;
      white-space: pre-wrap;
      word-break: break-word;
      max-height: 420px;
    }

    .empty-state {
      text-align: center;
      padding: 40px 20px;
      color: var(--text-muted);
    }
    .empty-state h3 { margin: 0 0 8px 0; color: var(--text); }

    .gallery {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
      gap: 14px;
    }
    .thumb-card {
      border: 1px solid var(--border);
      border-radius: 8px;
      overflow: hidden;
      background: var(--surface-muted);
    }
    .thumb-card img {
      width: 100%;
      height: 170px;
      object-fit: cover;
      display: block;
      cursor: zoom-in;
      background: #000;
    }
    .thumb-meta {
      padding: 8px 10px;
      font-size: 12px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }

    details.doc-drawer {
      border: 1px solid var(--border);
      border-radius: 8px;
      margin-bottom: 10px;
      background: var(--surface);
    }
    details.doc-drawer summary {
      padding: 10px 14px;
      cursor: pointer;
      font-weight: 600;
      font-size: 13px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }
    details.doc-drawer pre.log-block {
      margin: 0;
      border-radius: 0 0 8px 8px;
      max-height: 520px;
    }

    .lightbox {
      position: fixed;
      inset: 0;
      z-index: 200;
      background: rgba(2, 6, 23, 0.85);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 24px;
      cursor: zoom-out;
    }
    .lightbox.open { display: flex; }
    .lightbox img {
      max-width: 95vw;
      max-height: 92vh;
      border-radius: 8px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.6);
    }

    a { color: var(--accent); text-decoration: none; }
    a:hover { text-decoration: underline; }
  </style>
</head>
<body>
  <div class="snapshot-banner" id="snapshot-banner"></div>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="title-row">
        <div class="brand">
          <div class="brand-mark">PW</div>
          <div>
            <h1>Playwright Architecture Patterns — Test Report</h1>
            <div class="subtitle" id="generated-meta">Loading report metadata...</div>
          </div>
        </div>
        <div class="header-actions" id="header-actions">
          <button class="btn" id="theme-toggle" type="button">Toggle Dark Mode</button>
        </div>
      </div>
      <nav class="tab-bar" id="tab-bar" role="tablist"></nav>
    </div>
  </header>

  <main class="container" id="main-content"></main>

  <div class="lightbox" id="lightbox" onclick="closeLightbox()">
    <img id="lightbox-img" alt="Artifact preview" />
  </div>

  <script>
    const REPORT_DATA = __REPORT_DATA_JSON__;

    const state = {
      activeTab: "summary",
      filterStatus: "all",
      searchQuery: "",
      expandedRows: new Set(),
    };

    function escapeHtml(value) {
      return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function statusBadge(status, labelOverride) {
      const map = {
        passed: ["pill-pass", "PASS"],
        failed: ["pill-fail", "FAIL"],
        error: ["pill-fail", "ERROR"],
        xfailed: ["pill-warn", "XFAIL"],
        skipped: ["pill-warn", "SKIP"],
        not_run: ["pill-idle", "NOT RUN"],
      };
      const [cls, text] = map[status] || ["pill-idle", status.toUpperCase()];
      return `<span class="pill ${cls}">${escapeHtml(labelOverride || text)}</span>`;
    }

    function fallbackCopy(text) {
      const area = document.createElement("textarea");
      area.value = text;
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.focus();
      area.select();
      try {
        document.execCommand("copy");
      } finally {
        document.body.removeChild(area);
      }
    }

    function copyText(text, btn) {
      const markCopied = () => {
        const orig = btn.textContent;
        btn.textContent = "Copied!";
        setTimeout(() => (btn.textContent = orig), 1400);
      };
      if (navigator.clipboard && window.isSecureContext) {
        navigator.clipboard.writeText(text).then(markCopied).catch(() => {
          fallbackCopy(text);
          markCopied();
        });
      } else {
        fallbackCopy(text);
        markCopied();
      }
    }

    function openLightbox(src) {
      document.getElementById("lightbox-img").src = src;
      document.getElementById("lightbox").classList.add("open");
    }

    function closeLightbox() {
      document.getElementById("lightbox").classList.remove("open");
    }

    function selectTab(tabId) {
      state.activeTab = tabId;
      state.filterStatus = "all";
      state.searchQuery = "";
      state.expandedRows.clear();
      if (window.location.hash !== `#${tabId}`) {
        history.replaceState(null, "", `#${tabId}`);
      }
      render();
    }

    function historyHref(entry) {
      const prefix = (REPORT_DATA.page_context && REPORT_DATA.page_context.history_prefix) || "./";
      return `${prefix}${entry.href}`;
    }

    function navigateHistory(url) {
      if (url) {
        window.location.href = url;
      }
    }

    function renderHeaderExtras() {
      const ctx = REPORT_DATA.page_context || {};
      const history = REPORT_DATA.history || [];
      const banner = document.getElementById("snapshot-banner");

      if (ctx.mode === "snapshot") {
        banner.classList.add("visible");
        banner.innerHTML = `
          <span>Viewing archived daily report for <strong>${escapeHtml(ctx.run_date)}</strong></span>
          <a class="btn" href="${escapeHtml(ctx.latest_href || "../../index.html")}">&larr; Back to Latest Report</a>
        `;
      } else {
        banner.classList.remove("visible");
        banner.innerHTML = "";
      }

      const actions = document.getElementById("header-actions");
      const parts = [];
      if (history.length > 0) {
        const opts = history
          .map((h) => {
            const href = historyHref(h);
            const selected = h.date === ctx.run_date ? "selected" : "";
            return `<option value="${escapeHtml(href)}" ${selected}>${escapeHtml(h.date)} (${h.pass_rate}%)</option>`;
          })
          .join("");
        parts.push(
          `<select class="date-select" aria-label="Switch daily report date" onchange="navigateHistory(this.value)">${opts}</select>`
        );
      }
      if (ctx.run_url) {
        parts.push(
          `<a class="btn" href="${escapeHtml(ctx.run_url)}" target="_blank" rel="noopener">View CI Run &nearr;</a>`
        );
      }
      parts.push(`<button class="btn" id="theme-toggle" type="button">Toggle Dark Mode</button>`);
      actions.innerHTML = parts.join("");
      bindThemeToggle();
    }

    function renderTabBar() {
      const s = REPORT_DATA.summary;
      const summaryPill =
        s.overall_status === "not_run"
          ? statusBadge("not_run", "0")
          : s.failed + s.errors > 0
            ? statusBadge("failed", `${s.failed + s.errors} FAIL`)
            : statusBadge("passed", `${s.passed}/${s.total}`);

      let html = `
        <button class="tab-btn ${state.activeTab === "summary" ? "active" : ""}"
                role="tab" onclick="selectTab('summary')">
          <span>Summary</span>
          ${summaryPill}
        </button>
      `;

      for (const p of REPORT_DATA.projects) {
        let pillHtml = statusBadge("not_run", "Not Run");
        if (p.has_results) {
          if (p.failed + p.errors > 0) {
            pillHtml = statusBadge("failed", `${p.failed + p.errors} Fail`);
          } else {
            pillHtml = statusBadge("passed", `${p.passed}/${p.total}`);
          }
        }
        html += `
          <button class="tab-btn ${state.activeTab === p.project_id ? "active" : ""}"
                  role="tab" onclick="selectTab('${escapeHtml(p.project_id)}')">
            <span>${escapeHtml(p.tab_label)}</span>
            ${pillHtml}
          </button>
        `;
      }
      document.getElementById("tab-bar").innerHTML = html;
    }

    function renderDailyHistoryCard() {
      const history = REPORT_DATA.history || [];
      if (history.length === 0) return "";

      const ctx = REPORT_DATA.page_context || {};
      const chronological = [...history].reverse();

      const barsHtml = chronological
        .map((h) => {
          const fillCls =
            h.overall_status === "passed"
              ? "trend-fill-pass"
              : h.overall_status === "failed"
                ? "trend-fill-fail"
                : "trend-fill-idle";
          const barPct = h.total > 0 ? Math.max(12, Math.round(h.pass_rate)) : 12;
          const isCurrent = h.date === ctx.run_date ? "current" : "";
          const shortDate = h.date.slice(5); // MM-DD
          const tip = `${h.date}: ${h.passed}/${h.total} passed (${h.pass_rate}%), ${h.duration_sec.toFixed(1)}s`;
          return `
            <a class="trend-bar-col ${isCurrent}" href="${escapeHtml(historyHref(h))}" title="${escapeHtml(tip)}">
              <div class="trend-bar-track">
                <div class="trend-bar-fill ${fillCls}" style="height:${barPct}%"></div>
              </div>
              <span class="trend-date-label">${escapeHtml(shortDate)}</span>
            </a>
          `;
        })
        .join("");

      const rowsHtml = history
        .slice(0, 10)
        .map((h) => {
          const isCurrent = h.date === ctx.run_date;
          return `
            <tr>
              <td class="mono">
                <strong>${escapeHtml(h.date)}</strong>
                ${isCurrent ? ' <span class="pill pill-idle">Current</span>' : ""}
              </td>
              <td>${statusBadge(h.overall_status)}</td>
              <td><strong>${h.passed}</strong> / ${h.total}</td>
              <td class="${h.failed + h.errors > 0 ? "val-fail" : ""}">${h.failed + h.errors}</td>
              <td class="mono">${h.pass_rate}%</td>
              <td class="mono">${h.duration_sec.toFixed(2)}s</td>
              <td><a class="btn" href="${escapeHtml(historyHref(h))}">Open Snapshot &rarr;</a></td>
            </tr>
          `;
        })
        .join("");

      return `
        <div class="card">
          <div class="card-header">
            <h2>Daily Report History &amp; Trend (${history.length} day${history.length === 1 ? "" : "s"})</h2>
            <span class="subtitle">Click any bar or row to inspect that day's full tabbed snapshot</span>
          </div>
          <div class="card-body" style="padding-bottom:10px">
            <div class="trend-bars">${barsHtml}</div>
          </div>
          <div style="overflow-x:auto">
            <table>
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Status</th>
                  <th>Passed</th>
                  <th>Failed</th>
                  <th>Pass Rate</th>
                  <th>Duration</th>
                  <th>Snapshot</th>
                </tr>
              </thead>
              <tbody>${rowsHtml}</tbody>
            </table>
          </div>
        </div>
      `;
    }

    function renderSummaryTab() {
      const s = REPORT_DATA.summary;
      const failTotal = s.failed + s.errors;
      const warnTotal = s.xfailed + s.skipped;
      const passPct = s.total ? (s.passed / s.total) * 100 : 0;
      const failPct = s.total ? (failTotal / s.total) * 100 : 0;
      const warnPct = s.total ? (warnTotal / s.total) * 100 : 0;

      const allFailures = [];
      for (const p of REPORT_DATA.projects) {
        for (const tc of p.testcases) {
          if (tc.status === "failed" || tc.status === "error") {
            allFailures.push({ project: p, tc });
          }
        }
      }

      const projectRows = REPORT_DATA.projects
        .map((p) => {
          const rate = p.total ? ((p.passed / p.total) * 100).toFixed(1) + "%" : "—";
          const pPassPct = p.total ? (p.passed / p.total) * 100 : 0;
          const pFailPct = p.total ? ((p.failed + p.errors) / p.total) * 100 : 0;
          const pWarnPct = p.total ? ((p.xfailed + p.skipped) / p.total) * 100 : 0;
          return `
            <tr class="clickable-row" onclick="selectTab('${escapeHtml(p.project_id)}')">
              <td>
                <strong>${escapeHtml(p.tab_label)}</strong><br/>
                <span class="mono" style="color:var(--text-muted)">${escapeHtml(p.project_id)}</span>
              </td>
              <td>${escapeHtml(p.pattern)}</td>
              <td>${escapeHtml(p.sut_name)}</td>
              <td>${statusBadge(p.status)}</td>
              <td><strong>${p.passed}</strong> / ${p.total}</td>
              <td class="${p.failed + p.errors > 0 ? "val-fail" : ""}">${p.failed + p.errors}</td>
              <td class="${p.xfailed + p.skipped > 0 ? "val-warn" : ""}">${p.xfailed + p.skipped}</td>
              <td style="min-width:120px">
                <div style="font-size:11px;margin-bottom:4px;font-weight:600">${rate}</div>
                <div class="progress-track">
                  <div class="progress-pass" style="width:${pPassPct}%"></div>
                  <div class="progress-fail" style="width:${pFailPct}%"></div>
                  <div class="progress-warn" style="width:${pWarnPct}%"></div>
                </div>
              </td>
              <td class="mono">${p.duration_sec.toFixed(2)}s</td>
              <td class="mono" style="color:var(--text-muted)">${escapeHtml(p.timestamp)}</td>
            </tr>
          `;
        })
        .join("");

      let failureSection = "";
      if (s.suites_executed === 0) {
        failureSection = `
          <div class="card">
            <div class="card-body empty-state">
              <h3>No test results detected yet</h3>
              <p>Run any subproject with <code>uv run --directory 01-feature-based pytest</code> and rebuild this dashboard.</p>
            </div>
          </div>
        `;
      } else if (allFailures.length === 0) {
        failureSection = `
          <div class="card">
            <div class="card-body" style="display:flex;align-items:center;gap:12px">
              ${statusBadge("passed", "ALL GREEN")}
              <span>All <strong>${s.total}</strong> executed tests across <strong>${s.suites_executed}</strong> suite(s) completed with 0 unexpected failures.</span>
            </div>
          </div>
        `;
      } else {
        const failRows = allFailures
          .map(
            ({ project, tc }) => `
              <tr class="clickable-row" onclick="selectTab('${escapeHtml(project.project_id)}')">
                <td><strong>${escapeHtml(project.tab_label)}</strong></td>
                <td class="mono">${escapeHtml(tc.name)}</td>
                <td>${statusBadge(tc.status)}</td>
                <td style="color:var(--fail)">${escapeHtml(tc.message || "See traceback in project tab")}</td>
                <td><button class="btn" type="button">Inspect &rarr;</button></td>
              </tr>
            `
          )
          .join("");
        failureSection = `
          <div class="card">
            <div class="card-header">
              <h2>Failure Spotlight (${allFailures.length})</h2>
              <span class="subtitle">Click any row to jump directly to its subproject tab</span>
            </div>
            <div style="overflow-x:auto">
              <table>
                <thead>
                  <tr>
                    <th>Subproject</th>
                    <th>Test Case</th>
                    <th>Status</th>
                    <th>Failure Message</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>${failRows}</tbody>
              </table>
            </div>
          </div>
        `;
      }

      return `
        <div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-label">Suites Executed</div>
            <div class="kpi-value">${s.suites_executed} <span style="font-size:16px;color:var(--text-muted)">/ ${s.suites_total}</span></div>
            <div class="kpi-sub">Click any tab above to drill in</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Total Tests</div>
            <div class="kpi-value">${s.total}</div>
            <div class="kpi-sub">Pass Rate: <strong>${s.pass_rate}%</strong></div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Passed</div>
            <div class="kpi-value val-pass">${s.passed}</div>
            <div class="kpi-sub">Green assertions verified</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Failed / Error</div>
            <div class="kpi-value ${failTotal > 0 ? "val-fail" : ""}">${failTotal}</div>
            <div class="kpi-sub">${s.failed} failed, ${s.errors} errors</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">XFail / Skipped</div>
            <div class="kpi-value ${warnTotal > 0 ? "val-warn" : ""}">${warnTotal}</div>
            <div class="kpi-sub">${s.xfailed} xfailed, ${s.skipped} skipped</div>
          </div>
          <div class="kpi-card">
            <div class="kpi-label">Total Duration</div>
            <div class="kpi-value">${s.duration_sec.toFixed(2)}s</div>
            <div class="kpi-sub">Aggregated suite wall time</div>
          </div>
        </div>

        <div class="card">
          <div class="card-body">
            <div style="display:flex;justify-content:space-between;font-size:12px;font-weight:600;margin-bottom:8px">
              <span>Overall Health Distribution</span>
              <span>${s.pass_rate}% Passed</span>
            </div>
            <div class="progress-track" style="height:12px">
              <div class="progress-pass" style="width:${passPct}%"></div>
              <div class="progress-fail" style="width:${failPct}%"></div>
              <div class="progress-warn" style="width:${warnPct}%"></div>
            </div>
          </div>
        </div>

        ${failureSection}

        <div class="card">
          <div class="card-header">
            <h2>Subproject Reports Overview</h2>
            <span class="subtitle">Click any subproject row to open its dedicated report tab</span>
          </div>
          <div style="overflow-x:auto">
            <table>
              <thead>
                <tr>
                  <th>Subproject</th>
                  <th>Architecture</th>
                  <th>Target SUT</th>
                  <th>Status</th>
                  <th>Passed</th>
                  <th>Failed</th>
                  <th>XFail/Skip</th>
                  <th>Pass Rate</th>
                  <th>Duration</th>
                  <th>Last Run</th>
                </tr>
              </thead>
              <tbody>${projectRows}</tbody>
            </table>
          </div>
        </div>

        ${renderDailyHistoryCard()}
      `;
    }

    function toggleDetails(rowKey) {
      if (state.expandedRows.has(rowKey)) {
        state.expandedRows.delete(rowKey);
      } else {
        state.expandedRows.add(rowKey);
      }
      render();
    }

    function setFilter(status) {
      state.filterStatus = status;
      render();
    }

    function setSearch(value) {
      state.searchQuery = value;
      const input = document.getElementById("test-search-input");
      const selStart = input ? input.selectionStart : value.length;
      const selEnd = input ? input.selectionEnd : value.length;
      render();
      const restored = document.getElementById("test-search-input");
      if (restored) {
        restored.focus();
        restored.setSelectionRange(selStart, selEnd);
      }
    }

    function renderProjectTab(p) {
      const failTotal = p.failed + p.errors;
      const warnTotal = p.xfailed + p.skipped;
      const passRate = p.total ? ((p.passed / p.total) * 100).toFixed(1) + "%" : "—";
      const ctx = REPORT_DATA.page_context || {};

      const headerCard = `
        <div class="card">
          <div class="card-header">
            <div>
              <h2>${escapeHtml(p.tab_label)} &nbsp; ${statusBadge(p.status)}</h2>
              <div class="subtitle" style="margin-top:4px">
                Architecture: <strong>${escapeHtml(p.pattern)}</strong> &middot;
                SUT: <a href="${escapeHtml(p.sut_url)}" target="_blank" rel="noopener">${escapeHtml(p.sut_name)}</a> &middot;
                Last Run: <span class="mono">${escapeHtml(p.timestamp)}</span>
              </div>
            </div>
            <div class="cmd-box">
              <span class="mono">${escapeHtml(p.rerun_command)}</span>
              <button class="btn" type="button" onclick="copyText('${escapeHtml(p.rerun_command)}', this)">Copy</button>
            </div>
          </div>
          <div class="card-body">
            <div class="kpi-grid" style="margin-bottom:0">
              <div class="kpi-card">
                <div class="kpi-label">Total</div>
                <div class="kpi-value">${p.total}</div>
              </div>
              <div class="kpi-card">
                <div class="kpi-label">Passed</div>
                <div class="kpi-value val-pass">${p.passed}</div>
              </div>
              <div class="kpi-card">
                <div class="kpi-label">Failed / Error</div>
                <div class="kpi-value ${failTotal > 0 ? "val-fail" : ""}">${failTotal}</div>
              </div>
              <div class="kpi-card">
                <div class="kpi-label">XFail / Skipped</div>
                <div class="kpi-value ${warnTotal > 0 ? "val-warn" : ""}">${warnTotal}</div>
              </div>
              <div class="kpi-card">
                <div class="kpi-label">Pass Rate / Time</div>
                <div class="kpi-value" style="font-size:22px">${passRate} <span class="mono" style="font-size:13px;color:var(--text-muted)">(${p.duration_sec.toFixed(2)}s)</span></div>
              </div>
            </div>
          </div>
        </div>
      `;

      let testCasesCard = "";
      if (!p.has_results) {
        testCasesCard = `
          <div class="card">
            <div class="card-body empty-state">
              <h3>No JUnit XML report found for ${escapeHtml(p.project_id)}</h3>
              <p>Expected file: <code class="mono">${escapeHtml(p.junit_rel_path)}</code></p>
              <p>Run <code class="mono">${escapeHtml(p.rerun_command)}</code> and rebuild this dashboard to populate this tab.</p>
            </div>
          </div>
        `;
      } else {
        const q = state.searchQuery.trim().toLowerCase();
        const filtered = p.testcases.filter((tc) => {
          if (state.filterStatus === "failed" && tc.status !== "failed" && tc.status !== "error") {
            return false;
          }
          if (state.filterStatus === "passed" && tc.status !== "passed") {
            return false;
          }
          if (state.filterStatus === "warn" && tc.status !== "xfailed" && tc.status !== "skipped") {
            return false;
          }
          if (q) {
            const hay = `${tc.classname} ${tc.name} ${tc.message}`.toLowerCase();
            return hay.includes(q);
          }
          return true;
        });

        const rowsHtml = filtered
          .map((tc, idx) => {
            const rowKey = `${p.project_id}:${idx}:${tc.name}`;
            const hasExtra = Boolean(tc.message || tc.details || tc.stdout || tc.stderr);
            const isExpanded = state.expandedRows.has(rowKey);
            let mainRow = `
              <tr class="${hasExtra ? "clickable-row" : ""}" ${hasExtra ? `onclick="toggleDetails('${escapeHtml(rowKey)}')"` : ""}>
                <td>${statusBadge(tc.status)}</td>
                <td>
                  <div class="mono" style="font-weight:600">${escapeHtml(tc.name)}</div>
                  <div class="mono" style="font-size:11px;color:var(--text-muted)">${escapeHtml(tc.classname)}</div>
                  ${tc.message ? `<div style="font-size:12px;color:var(--fail);margin-top:3px">${escapeHtml(tc.message)}</div>` : ""}
                </td>
                <td class="mono">${tc.duration_sec.toFixed(3)}s</td>
                <td>${hasExtra ? `<button class="btn" type="button">${isExpanded ? "Hide Details" : "View Details"}</button>` : "<span style='color:var(--text-muted);font-size:12px'>—</span>"}</td>
              </tr>
            `;
            if (isExpanded && hasExtra) {
              const blocks = [];
              if (tc.details) {
                blocks.push(`<div><strong>Traceback / Details</strong><pre class="log-block">${escapeHtml(tc.details)}</pre></div>`);
              }
              if (tc.stdout) {
                blocks.push(`<div style="margin-top:10px"><strong>Captured stdout / Logs</strong><pre class="log-block">${escapeHtml(tc.stdout)}</pre></div>`);
              }
              if (tc.stderr) {
                blocks.push(`<div style="margin-top:10px"><strong>Captured stderr</strong><pre class="log-block">${escapeHtml(tc.stderr)}</pre></div>`);
              }
              mainRow += `<tr class="details-row"><td colspan="4">${blocks.join("")}</td></tr>`;
            }
            return mainRow;
          })
          .join("");

        testCasesCard = `
          <div class="card">
            <div class="card-header">
              <h2>Test Cases (${filtered.length} / ${p.total})</h2>
            </div>
            <div class="card-body" style="padding-bottom:8px">
              <div class="toolbar">
                <div class="filter-group">
                  <button class="filter-btn ${state.filterStatus === "all" ? "active" : ""}" onclick="setFilter('all')">All (${p.total})</button>
                  <button class="filter-btn ${state.filterStatus === "failed" ? "active" : ""}" onclick="setFilter('failed')">Failed (${failTotal})</button>
                  <button class="filter-btn ${state.filterStatus === "passed" ? "active" : ""}" onclick="setFilter('passed')">Passed (${p.passed})</button>
                  <button class="filter-btn ${state.filterStatus === "warn" ? "active" : ""}" onclick="setFilter('warn')">XFail / Skip (${warnTotal})</button>
                </div>
                <input id="test-search-input" class="search-input" type="search" placeholder="Search test name, module, or error..."
                       value="${escapeHtml(state.searchQuery)}"
                       oninput="setSearch(this.value)" />
              </div>
            </div>
            <div style="overflow-x:auto">
              <table>
                <thead>
                  <tr>
                    <th style="width:100px">Status</th>
                    <th>Test Case &amp; Module</th>
                    <th style="width:100px">Duration</th>
                    <th style="width:130px">Details</th>
                  </tr>
                </thead>
                <tbody>
                  ${rowsHtml || `<tr><td colspan="4" class="empty-state">No test cases match the current filter.</td></tr>`}
                </tbody>
              </table>
            </div>
          </div>
        `;
      }

      let artifactsHtml = "";
      if (p.images.length > 0 || p.traces.length > 0 || p.videos.length > 0) {
        const galleryHtml = p.images.length
          ? `
            <h3 style="margin:0 0 10px 0;font-size:13px">Screenshots &amp; Visual Diffs (${p.images.length})</h3>
            <div class="gallery" style="margin-bottom:18px">
              ${p.images
                .map(
                  (img) => `
                    <div class="thumb-card">
                      ${
                        img.data_uri
                          ? `<img src="${img.data_uri}" alt="${escapeHtml(img.name)}" onclick="openLightbox('${img.data_uri}')" />`
                          : `<div class="empty-state" style="padding:24px">Image &gt; 2MB (${img.size_kb} KB)<br/><span class="mono">${escapeHtml(img.rel_path)}</span></div>`
                      }
                      <div class="thumb-meta">
                        <span class="mono" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap" title="${escapeHtml(img.rel_path)}">${escapeHtml(img.name)}</span>
                        <span class="pill ${img.kind === "visual-diff" ? "pill-warn" : "pill-idle"}">${escapeHtml(img.kind)}</span>
                      </div>
                    </div>
                  `
                )
                .join("")}
            </div>
          `
          : "";

        const traceHint = ctx.run_url
          ? `<div class="subtitle" style="margin-bottom:8px">Download trace ZIPs from the <a href="${escapeHtml(ctx.run_url)}" target="_blank" rel="noopener">GitHub Actions Run Artifacts</a> or open locally:</div>`
          : "";

        const tracesHtml = p.traces.length
          ? `
            <h3 style="margin:0 0 8px 0;font-size:13px">Playwright Traces (${p.traces.length})</h3>
            ${traceHint}
            <div style="display:flex;flex-direction:column;gap:8px;margin-bottom:14px">
              ${p.traces
                .map(
                  (tr) => `
                    <div class="cmd-box" style="justify-content:space-between;width:100%">
                      <span class="mono">${escapeHtml(tr.view_command)}</span>
                      <button class="btn" type="button" onclick="copyText('${escapeHtml(tr.view_command)}', this)">Copy Command</button>
                    </div>
                  `
                )
                .join("")}
            </div>
          `
          : "";

        const videosHtml = p.videos.length
          ? `
            <h3 style="margin:0 0 8px 0;font-size:13px">Failure Recordings (${p.videos.length})</h3>
            <ul class="mono" style="margin:0;padding-left:20px">
              ${p.videos.map((v) => `<li>${escapeHtml(v)}</li>`).join("")}
            </ul>
          `
          : "";

        artifactsHtml = `
          <div class="card">
            <div class="card-header">
              <h2>Playwright Diagnostic Artifacts</h2>
              <span class="subtitle">From ${escapeHtml(p.project_id)}/test-results/</span>
            </div>
            <div class="card-body">
              ${galleryHtml}${tracesHtml}${videosHtml}
            </div>
          </div>
        `;
      }

      let workspaceHtml = "";
      if (p.workspace_docs && p.workspace_docs.length > 0) {
        workspaceHtml = `
          <div class="card">
            <div class="card-header">
              <h2>Onboarding Workspace Deliverables (${p.workspace_docs.length})</h2>
              <span class="subtitle">Generated Markdown reports under qa-onboarding-agent/workspace/</span>
            </div>
            <div class="card-body">
              ${p.workspace_docs
                .map(
                  (doc) => `
                    <details class="doc-drawer">
                      <summary>
                        <span>${escapeHtml(doc.slug)} / <strong>${escapeHtml(doc.filename)}</strong></span>
                        <span class="mono" style="color:var(--text-muted)">${escapeHtml(doc.rel_path)}</span>
                      </summary>
                      <pre class="log-block">${escapeHtml(doc.content)}</pre>
                    </details>
                  `
                )
                .join("")}
            </div>
          </div>
        `;
      }

      return headerCard + testCasesCard + artifactsHtml + workspaceHtml;
    }

    function render() {
      const ctx = REPORT_DATA.page_context || {};
      const dateLabel = ctx.run_date ? `Report ${ctx.run_date} · ` : "";
      document.getElementById("generated-meta").textContent =
        `${dateLabel}Generated ${REPORT_DATA.generated_at} · ${REPORT_DATA.summary.suites_executed}/${REPORT_DATA.summary.suites_total} suites loaded`;
      renderHeaderExtras();
      renderTabBar();

      const main = document.getElementById("main-content");
      if (state.activeTab === "summary") {
        main.innerHTML = renderSummaryTab();
      } else {
        const project = REPORT_DATA.projects.find((p) => p.project_id === state.activeTab);
        main.innerHTML = project ? renderProjectTab(project) : renderSummaryTab();
      }
    }

    function bindThemeToggle() {
      const btn = document.getElementById("theme-toggle");
      if (!btn) return;
      btn.onclick = () => {
        const next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", next);
        try {
          localStorage.setItem("pw-report-theme", next);
        } catch (_) {}
      };
    }

    function initTheme() {
      let saved = null;
      try {
        saved = localStorage.getItem("pw-report-theme");
      } catch (_) {}
      const preferred =
        saved || (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
      document.documentElement.setAttribute("data-theme", preferred);
    }

    function initFromHash() {
      const hash = window.location.hash.replace(/^#/, "");
      const validIds = new Set(["summary", ...REPORT_DATA.projects.map((p) => p.project_id)]);
      if (validIds.has(hash)) {
        state.activeTab = hash;
      }
    }

    window.addEventListener("hashchange", () => {
      initFromHash();
      render();
    });

    initTheme();
    initFromHash();
    render();
  </script>
</body>
</html>
"""


def render_html(payload: dict) -> str:
    """Serialize payload into the self-contained single-file HTML template."""
    safe_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return HTML_TEMPLATE.replace("__REPORT_DATA_JSON__", safe_json)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build a tabbed static HTML test report dashboard across all subprojects."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO_ROOT / "reports" / "index.html",
        help="Output path for single-file local HTML dashboard (default: reports/index.html)",
    )
    parser.add_argument(
        "--site-dir",
        type=Path,
        default=None,
        help="Build a GitHub Pages site directory with latest index.html + rolling daily history/",
    )
    parser.add_argument(
        "--run-date",
        type=str,
        default=None,
        help="Report date in YYYY-MM-DD format (default: today in UTC+8)",
    )
    parser.add_argument(
        "--run-url",
        type=str,
        default="",
        help="Optional GitHub Actions run URL to link from the dashboard header",
    )
    parser.add_argument(
        "--pages-url",
        type=str,
        default="",
        help="Optional GitHub Pages URL to include in the Markdown summary",
    )
    parser.add_argument(
        "--retention-days",
        type=int,
        default=30,
        help="Maximum number of daily snapshots to keep in --site-dir mode (default: 30)",
    )
    parser.add_argument(
        "--markdown-summary",
        type=Path,
        default=None,
        help="Optional path to also write a GitHub-Flavored Markdown summary table",
    )
    parser.add_argument(
        "--open",
        action="store_true",
        help="Open the generated HTML dashboard in the default web browser",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    run_date = _validate_run_date(args.run_date)
    payload = build_payload(REPO_ROOT, run_date=run_date, run_url=args.run_url)

    if args.site_dir is not None:
        latest_path, snapshot_path, kept_runs = publish_site(
            payload,
            args.site_dir,
            run_date=run_date,
            run_url=args.run_url,
            retention_days=args.retention_days,
        )
        open_target = latest_path
        extra_msg = f", snapshot={snapshot_path}, history_days={len(kept_runs)}"
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(render_html(payload), encoding="utf-8")
        open_target = args.output
        extra_msg = ""

    if args.markdown_summary is not None:
        args.markdown_summary.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_summary.write_text(
            render_markdown_summary(payload, pages_url=args.pages_url),
            encoding="utf-8",
        )

    s = payload["summary"]
    print(
        f"Report generated: {open_target} "
        f"(date={run_date}, suites={s['suites_executed']}/{s['suites_total']}, "
        f"passed={s['passed']}/{s['total']}, failed={s['failed'] + s['errors']}, "
        f"duration={s['duration_sec']:.2f}s{extra_msg})"
    )

    if args.open:
        webbrowser.open(open_target.resolve().as_uri())

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
