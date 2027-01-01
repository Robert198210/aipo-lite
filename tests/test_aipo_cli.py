#!/usr/bin/env python3
"""Unit tests for AIPO Lite orchestrator CLI."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

AIPO_CLI = Path(__file__).resolve().parents[1] / ".cursor" / "skills" / "aipo" / "scripts" / "aipo.py"


def run_aipo(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(AIPO_CLI), *args],
        text=True,
        capture_output=True,
        check=False,
    )


def write_valid_spec(proj: Path, change: str) -> None:
    cdir = proj / "openspec" / "changes" / change
    (cdir / "specs" / "demo").mkdir(parents=True, exist_ok=True)
    (cdir / "proposal.md").write_text("# Proposal\n\n## Why\nTest.\n", encoding="utf-8")
    (cdir / "design.md").write_text("# Design\n\nMinimal.\n", encoding="utf-8")
    (cdir / "tasks.md").write_text("# Tasks\n\n- [ ] 1.1 Implement\n", encoding="utf-8")
    (cdir / "specs" / "demo" / "spec.md").write_text(
        "## ADDED Requirements\n\n"
        "### Requirement: Demo behavior\n"
        "The system SHALL return ok.\n\n"
        "#### Scenario: Basic\n"
        "- **WHEN** invoked\n"
        "- **THEN** returns ok\n",
        encoding="utf-8",
    )


class TestAipoCli(unittest.TestCase):
    def test_doctor(self) -> None:
        res = run_aipo("doctor")
        self.assertEqual(res.returncode, 0, res.stderr)
        data = json.loads(res.stdout)
        self.assertTrue(data["version_match"])
        self.assertEqual(data["openspec_version"], "2.4.1")

    def test_gates_rounds_tampering_and_fix_limit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj"
            res = run_aipo("init", str(proj), "--change", "demo-change")
            self.assertEqual(res.returncode, 0, res.stderr)

            # gate-dev must block before ACCEPT
            gd = run_aipo("gate-dev", str(proj))
            self.assertNotEqual(gd.returncode, 0)
            self.assertIn("BLOCKED", gd.stderr)

            # 4 specifier rounds allowed, 5th blocked
            for i in range(1, 5):
                sr = run_aipo("spec-round", str(proj), "--summary", f"round {i}")
                self.assertEqual(sr.returncode, 0, sr.stderr)
            sr5 = run_aipo("spec-round", str(proj), "--summary", "round 5")
            self.assertEqual(sr5.returncode, 2)
            self.assertIn("STOP", sr5.stderr)

            # Write valid OpenSpec artifacts and ACCEPT
            write_valid_spec(proj, "demo-change")
            ac = run_aipo("accept", str(proj), "--by", "owner")
            self.assertEqual(ac.returncode, 0, ac.stderr)

            # gate-dev now passes
            gd2 = run_aipo("gate-dev", str(proj))
            self.assertEqual(gd2.returncode, 0, gd2.stderr)

            # Mutating spec after ACCEPT blocks gate-dev
            prop = proj / "openspec" / "changes" / "demo-change" / "proposal.md"
            orig = prop.read_text(encoding="utf-8")
            prop.write_text(orig + "\nUnauthorized edit.\n", encoding="utf-8")
            gd_tamper = run_aipo("gate-dev", str(proj))
            self.assertEqual(gd_tamper.returncode, 2)
            self.assertIn("changed after ACCEPT", gd_tamper.stderr)
            prop.write_text(orig, encoding="utf-8")

            # Max 2 fix cycles: 3rd failure stops with exit 3
            for cycle in (1, 2):
                self.assertEqual(run_aipo("submit-dev", str(proj), "--summary", f"dev {cycle}").returncode, 0)
                tr = run_aipo("test-result", str(proj), "--status", "FAIL", "--evidence", f"fail {cycle}")
                self.assertEqual(tr.returncode, 0, tr.stderr)
                self.assertEqual(json.loads(tr.stdout)["phase"], "FIX")

            self.assertEqual(run_aipo("submit-dev", str(proj), "--summary", "dev 3").returncode, 0)
            tr3 = run_aipo("test-result", str(proj), "--status", "FAIL", "--evidence", "fail 3")
            self.assertEqual(tr3.returncode, 3)
            self.assertIn("STOP", tr3.stderr)

            st = json.loads(run_aipo("status", str(proj)).stdout)
            self.assertEqual(st["phase"], "STOPPED_NO_PROGRESS")

    def test_happy_path_with_archive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "proj-ok"
            self.assertEqual(run_aipo("init", str(proj), "--change", "ok-change").returncode, 0)
            self.assertEqual(run_aipo("spec-round", str(proj), "--summary", "r1").returncode, 0)
            write_valid_spec(proj, "ok-change")
            self.assertEqual(run_aipo("accept", str(proj), "--by", "owner").returncode, 0)
            self.assertEqual(run_aipo("gate-dev", str(proj)).returncode, 0)
            self.assertEqual(run_aipo("submit-dev", str(proj), "--summary", "implemented").returncode, 0)
            tr = run_aipo("test-result", str(proj), "--status", "PASS", "--evidence", "all green", "--archive")
            self.assertEqual(tr.returncode, 0, tr.stderr)
            out = json.loads(tr.stdout)
            self.assertEqual(out["phase"], "DONE")
            self.assertTrue(out["archived"])


if __name__ == "__main__":
    unittest.main()
