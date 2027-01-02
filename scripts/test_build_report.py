"""Offline unit tests for scripts/build_report.py (stdlib unittest, zero deps)."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import build_report  # noqa: E402


SAMPLE_JUNIT_MIXED = """<?xml version="1.0" encoding="utf-8"?>
<testsuites>
  <testsuite name="pytest" errors="1" failures="1" skipped="2" tests="5" time="4.25" timestamp="2027-01-02T08:00:00+08:00">
    <testcase classname="tests.test_smoke" name="test_loads" time="0.50" />
    <testcase classname="tests.test_crud" name="test_broken" time="1.20">
      <failure message="AssertionError: expected 2">Traceback line 1</failure>
      <system-out>Captured log output</system-out>
    </testcase>
    <testcase classname="tests.test_crud" name="test_setup_err" time="0.30">
      <error message="RuntimeError: fixture failed">Error trace</error>
    </testcase>
    <testcase classname="tests.test_bug" name="test_known_sut_bug" time="0.15">
      <skipped type="pytest.xfail" message="SUT bug: 500 on checkout" />
    </testcase>
    <testcase classname="tests.test_misc" name="test_optional" time="0.05">
      <skipped type="pytest.skip" message="Skipped on CI" />
    </testcase>
  </testsuite>
</testsuites>
"""

SAMPLE_JUNIT_EMPTY = """<?xml version="1.0" encoding="utf-8"?>
<testsuites>
  <testsuite name="pytest" errors="0" failures="0" skipped="0" tests="0" time="0.01" />
</testsuites>
"""


class TestBuildReport(unittest.TestCase):
    """Verify JUnit parsing, empty-XML guarding, and GitHub Pages rolling history."""

    def test_parse_mixed_outcomes_and_empty_xml_guard(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proj1_results = root / "01-feature-based" / "test-results"
            proj1_results.mkdir(parents=True)
            (proj1_results / "junit.xml").write_text(SAMPLE_JUNIT_MIXED, encoding="utf-8")

            # Empty JUnit XML from --collect-only should be treated as not_run
            proj2_results = root / "02-classic-pom" / "test-results"
            proj2_results.mkdir(parents=True)
            (proj2_results / "junit.xml").write_text(SAMPLE_JUNIT_EMPTY, encoding="utf-8")

            payload = build_report.build_payload(
                root, run_date="2027-01-02", run_url="https://github.com/example/repo/actions/runs/1"
            )

            s = payload["summary"]
            self.assertEqual(s["suites_executed"], 1)
            self.assertEqual(s["overall_status"], "failed")
            self.assertEqual(s["total"], 5)
            self.assertEqual(s["passed"], 1)
            self.assertEqual(s["failed"], 1)
            self.assertEqual(s["errors"], 1)
            self.assertEqual(s["xfailed"], 1)
            self.assertEqual(s["skipped"], 1)

            by_id = {p["project_id"]: p for p in payload["projects"]}
            self.assertEqual(by_id["01-feature-based"]["status"], "failed")
            self.assertEqual(by_id["02-classic-pom"]["status"], "not_run")
            self.assertFalse(by_id["02-classic-pom"]["has_results"])

    def test_publish_site_rolling_history_upsert_and_pruning(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site_dir = root / "_site"
            proj1_results = root / "01-feature-based" / "test-results"
            proj1_results.mkdir(parents=True)
            (proj1_results / "junit.xml").write_text(SAMPLE_JUNIT_MIXED, encoding="utf-8")

            # Publish 3 consecutive days with retention_days=2
            for day in ("2027-01-01", "2027-01-02", "2027-01-03"):
                payload = build_report.build_payload(root, run_date=day)
                build_report.publish_site(
                    payload, site_dir, run_date=day, retention_days=2
                )

            # Re-run same day (2027-01-03) -> must upsert, not duplicate
            payload_rerun = build_report.build_payload(root, run_date="2027-01-03")
            latest_path, snap_path, kept_runs = build_report.publish_site(
                payload_rerun, site_dir, run_date="2027-01-03", retention_days=2
            )

            self.assertTrue((site_dir / ".nojekyll").exists())
            self.assertTrue(latest_path.exists())
            self.assertTrue(snap_path.exists())
            self.assertEqual([r["date"] for r in kept_runs], ["2027-01-03", "2027-01-02"])

            # Oldest day (2027-01-01) must be pruned from disk and manifest
            self.assertFalse((site_dir / "history" / "2027-01-01").exists())
            self.assertTrue((site_dir / "history" / "2027-01-02" / "index.html").exists())
            self.assertTrue((site_dir / "history" / "2027-01-03" / "index.html").exists())

            manifest = json.loads((site_dir / "history" / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual([r["date"] for r in manifest["runs"]], ["2027-01-03", "2027-01-02"])

            latest_html = latest_path.read_text(encoding="utf-8")
            snap_html = snap_path.read_text(encoding="utf-8")
            self.assertNotIn("__REPORT_DATA_JSON__", latest_html)
            self.assertIn('"mode": "latest"', latest_html)
            self.assertIn('"mode": "snapshot"', snap_html)
            self.assertIn('"latest_href": "../../index.html"', snap_html)

    def test_markdown_summary_includes_pages_url(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            payload = build_report.build_payload(Path(tmp), run_date="2027-01-02")
            md = build_report.render_markdown_summary(
                payload, pages_url="https://example.github.io/demo/"
            )
            self.assertIn("https://example.github.io/demo/", md)
            self.assertIn("2027-01-02", md)


if __name__ == "__main__":
    unittest.main()
