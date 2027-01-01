#!/usr/bin/env python3
"""Reproducible E2E test of AIPO Lite on a synthetic JSON-backed todo CLI."""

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


class TestAipoE2ETodo(unittest.TestCase):
    def test_full_e2e_lifecycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp) / "e2e-todo-cli"
            self.assertEqual(run_aipo("init", str(proj), "--change", "add-todo-cli").returncode, 0)
            self.assertEqual(
                run_aipo("spec-round", str(proj), "--summary", "Round 1: add/list JSON CLI").returncode, 0
            )

            # Specifier authors OpenSpec artifacts
            cdir = proj / "openspec" / "changes" / "add-todo-cli"
            (cdir / "specs" / "todo-cli").mkdir(parents=True, exist_ok=True)
            (cdir / "proposal.md").write_text("# Proposal\n\n## Why\nE2E.\n", encoding="utf-8")
            (cdir / "design.md").write_text("# Design\n\nStdlib JSON CLI.\n", encoding="utf-8")
            (cdir / "tasks.md").write_text("# Tasks\n\n- [ ] 1.1 Implement todo.py\n", encoding="utf-8")
            (cdir / "specs" / "todo-cli" / "spec.md").write_text(
                "## ADDED Requirements\n\n"
                "### Requirement: Add and list tasks\n"
                "The CLI SHALL persist tasks to JSON and print them.\n\n"
                "#### Scenario: Add and list\n"
                "- **WHEN** user runs add then list\n"
                "- **THEN** task is printed with ID 1\n",
                encoding="utf-8",
            )

            # Pre-ACCEPT gate must block
            self.assertNotEqual(run_aipo("gate-dev", str(proj)).returncode, 0)

            # ACCEPT seals spec
            ac = run_aipo("accept", str(proj), "--by", "operator-e2e")
            self.assertEqual(ac.returncode, 0, ac.stderr)
            self.assertEqual(run_aipo("gate-dev", str(proj)).returncode, 0)

            # Developer implements minimal todo.py
            (proj / "todo.py").write_text(
                "import argparse, json, pathlib, sys\n"
                "p = argparse.ArgumentParser()\n"
                "p.add_argument('--store', required=True)\n"
                "s = p.add_subparsers(dest='cmd', required=True)\n"
                "a = s.add_parser('add'); a.add_argument('title')\n"
                "s.add_parser('list')\n"
                "args = p.parse_args()\n"
                "st = pathlib.Path(args.store)\n"
                "items = json.loads(st.read_text()) if st.is_file() else []\n"
                "if args.cmd == 'add':\n"
                "    it = {'id': len(items)+1, 'title': args.title}\n"
                "    items.append(it); st.write_text(json.dumps(items))\n"
                "    print(f\"{it['id']}: {it['title']}\")\n"
                "else:\n"
                "    print('(empty)' if not items else '\\n'.join(f\"{i['id']}: {i['title']}\" for i in items))\n",
                encoding="utf-8",
            )
            self.assertEqual(run_aipo("submit-dev", str(proj), "--summary", "Implemented todo.py").returncode, 0)

            # Independent Tester verifies CLI behavior
            store = proj / "tasks.json"
            r1 = subprocess.run(
                [sys.executable, str(proj / "todo.py"), "--store", str(store), "add", "Buy milk"],
                text=True,
                capture_output=True,
                check=True,
            )
            r2 = subprocess.run(
                [sys.executable, str(proj / "todo.py"), "--store", str(store), "list"],
                text=True,
                capture_output=True,
                check=True,
            )
            self.assertEqual(r1.stdout.strip(), "1: Buy milk")
            self.assertEqual(r2.stdout.strip(), "1: Buy milk")

            tr = run_aipo("test-result", str(proj), "--status", "PASS", "--evidence", "CLI verified", "--archive")
            self.assertEqual(tr.returncode, 0, tr.stderr)
            self.assertEqual(json.loads(tr.stdout)["phase"], "DONE")


if __name__ == "__main__":
    unittest.main()
