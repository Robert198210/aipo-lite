#!/usr/bin/env python3
"""AIPO Lite deterministic orchestrator & gatekeeper CLI (stdlib only)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

EXPECTED_OPENSPEC_VERSION = "2.4.1"
MAX_SPECIFIER_ROUNDS = 4
MAX_FIX_CYCLES = 2
STATE_REL = Path(".aipo/state.json")


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def find_openspec_bin() -> str | None:
    env_bin = os.environ.get("OPENSPEC_BIN")
    if env_bin and Path(env_bin).is_file() and os.access(env_bin, os.X_OK):
        return env_bin
    on_path = shutil.which("openspec")
    if on_path:
        return on_path
    local_bin = Path.home() / ".local" / "bin" / "openspec"
    if local_bin.is_file() and os.access(local_bin, os.X_OK):
        return str(local_bin)
    return None


def run_openspec(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    binary = find_openspec_bin()
    if not binary:
        raise SystemExit("ERROR: openspec binary not found. Set OPENSPEC_BIN or add to PATH.")
    env = os.environ.copy()
    env["OPENSPEC_TELEMETRY"] = "0"
    env["CI"] = "true"
    return subprocess.run(
        [binary, *args],
        cwd=str(cwd),
        env=env,
        text=True,
        capture_output=True,
        check=False,
    )


def compute_spec_hash(project_dir: Path, change_name: str) -> tuple[str, list[str]]:
    change_dir = project_dir / "openspec" / "changes" / change_name
    if not change_dir.is_dir():
        raise FileNotFoundError(f"OpenSpec change directory not found: {change_dir}")
    files: list[Path] = []
    for rel in ("proposal.md", "design.md", "tasks.md"):
        p = change_dir / rel
        if p.is_file():
            files.append(p)
    specs_dir = change_dir / "specs"
    if specs_dir.is_dir():
        files.extend(sorted(p for p in specs_dir.rglob("*.md") if p.is_file()))
    if not files:
        raise ValueError(f"No spec artifacts found in {change_dir}")
    h = hashlib.sha256()
    rel_names: list[str] = []
    for path in sorted(files):
        rel = path.relative_to(change_dir).as_posix()
        rel_names.append(rel)
        h.update(rel.encode("utf-8"))
        h.update(b"\0")
        h.update(path.read_bytes())
        h.update(b"\0")
    return h.hexdigest(), rel_names


def load_state(project_dir: Path) -> dict:
    state_path = project_dir / STATE_REL
    if not state_path.is_file():
        raise SystemExit(f"ERROR: AIPO state not found at {state_path}. Run `aipo.py init` first.")
    return json.loads(state_path.read_text(encoding="utf-8"))


def save_state(project_dir: Path, state: dict) -> None:
    state_path = project_dir / STATE_REL
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state["updated_at"] = _now_iso()
    state_path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def cmd_doctor(args: argparse.Namespace) -> int:
    binary = find_openspec_bin()
    report: dict = {
        "openspec_bin": binary,
        "openspec_version": None,
        "version_match": False,
        "telemetry_opt_out": "enforced_by_wrapper (OPENSPEC_TELEMETRY=0, CI=true)",
        "tokens_accounting": "unavailable_in_cursor_runtime (iteration_limits_enforced)",
    }
    if binary:
        res = run_openspec(["--version"], cwd=Path.cwd())
        ver = res.stdout.strip()
        report["openspec_version"] = ver
        report["version_match"] = ver == EXPECTED_OPENSPEC_VERSION
    if args.project:
        proj = Path(args.project).resolve()
        report["project_dir"] = str(proj)
        report["openspec_dir_exists"] = (proj / "openspec").is_dir()
        report["aipo_state_exists"] = (proj / STATE_REL).is_file()
    print(json.dumps(report, indent=2))
    return 0 if report["version_match"] else 1


def cmd_init(args: argparse.Namespace) -> int:
    proj = Path(args.project).resolve()
    proj.mkdir(parents=True, exist_ok=True)
    if not (proj / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=str(proj), check=True)
    if not (proj / "openspec").is_dir():
        res = run_openspec(["init", "--tools", "cursor", "--scope", "project", "--force"], cwd=proj)
        if res.returncode != 0:
            print(res.stderr or res.stdout, file=sys.stderr)
            return res.returncode
    change_dir = proj / "openspec" / "changes" / args.change
    if not change_dir.is_dir():
        res = run_openspec(["new", "change", args.change], cwd=proj)
        if res.returncode != 0:
            print(res.stderr or res.stdout, file=sys.stderr)
            return res.returncode
    state = {
        "aipo_version": "lite-0.1",
        "change": args.change,
        "phase": "SPECIFY",
        "specifier_round": 0,
        "max_specifier_rounds": MAX_SPECIFIER_ROUNDS,
        "fix_cycle": 0,
        "max_fix_cycles": MAX_FIX_CYCLES,
        "approved_spec_sha256": None,
        "approved_by": None,
        "approved_at": None,
        "approved_files": [],
        "tokens": "unavailable (iteration limits enforced)",
        "history": [
            {"at": _now_iso(), "event": "init", "change": args.change}
        ],
    }
    save_state(proj, state)
    print(json.dumps(state, indent=2))
    return 0


def cmd_spec_round(args: argparse.Namespace) -> int:
    proj = Path(args.project).resolve()
    state = load_state(proj)
    if state["phase"] != "SPECIFY":
        print(f"ERROR: spec-round only allowed in SPECIFY phase (current: {state['phase']})", file=sys.stderr)
        return 2
    next_round = state["specifier_round"] + 1
    if next_round > state["max_specifier_rounds"]:
        print(
            f"STOP: Specifier round limit reached ({state['max_specifier_rounds']}). "
            "Present best specification with explicit assumptions for ACCEPT/REVISE/REJECT.",
            file=sys.stderr,
        )
        return 2
    state["specifier_round"] = next_round
    state["history"].append(
        {"at": _now_iso(), "event": "spec_round", "round": next_round, "summary": args.summary}
    )
    save_state(proj, state)
    print(json.dumps({"phase": state["phase"], "specifier_round": next_round, "max": state["max_specifier_rounds"]}))
    return 0


def cmd_accept(args: argparse.Namespace) -> int:
    proj = Path(args.project).resolve()
    state = load_state(proj)
    if state["phase"] != "SPECIFY":
        print(f"ERROR: accept only allowed in SPECIFY phase (current: {state['phase']})", file=sys.stderr)
        return 2
    val = run_openspec(["validate", state["change"], "--json"], cwd=proj)
    if val.returncode != 0:
        print("ERROR: OpenSpec validation failed before ACCEPT:", file=sys.stderr)
        print(val.stdout or val.stderr, file=sys.stderr)
        return 2
    digest, files = compute_spec_hash(proj, state["change"])
    state["phase"] = "DEVELOP"
    state["approved_spec_sha256"] = digest
    state["approved_by"] = args.by
    state["approved_at"] = _now_iso()
    state["approved_files"] = files
    state["history"].append(
        {"at": _now_iso(), "event": "accept", "by": args.by, "spec_sha256": digest}
    )
    save_state(proj, state)
    print(json.dumps({"phase": "DEVELOP", "approved_spec_sha256": digest, "files": files}, indent=2))
    return 0


def cmd_gate_dev(args: argparse.Namespace) -> int:
    proj = Path(args.project).resolve()
    state = load_state(proj)
    if state["phase"] not in {"DEVELOP", "FIX"}:
        print(f"BLOCKED: Implementation not allowed in phase {state['phase']}.", file=sys.stderr)
        return 2
    if not state.get("approved_spec_sha256"):
        print("BLOCKED: No approved specification hash recorded.", file=sys.stderr)
        return 2
    if state["fix_cycle"] > state["max_fix_cycles"]:
        print("BLOCKED: Fix cycle limit exceeded. Escalate to operator.", file=sys.stderr)
        return 2
    current_hash, _ = compute_spec_hash(proj, state["change"])
    if current_hash != state["approved_spec_sha256"]:
        print(
            "BLOCKED: Specification changed after ACCEPT. Re-approval required.\n"
            f"  approved: {state['approved_spec_sha256']}\n"
            f"  current:  {current_hash}",
            file=sys.stderr,
        )
        return 2
    print(json.dumps({"allowed": True, "phase": state["phase"], "fix_cycle": state["fix_cycle"]}))
    return 0


def cmd_submit_dev(args: argparse.Namespace) -> int:
    proj = Path(args.project).resolve()
    state = load_state(proj)
    if state["phase"] not in {"DEVELOP", "FIX"}:
        print(f"ERROR: submit-dev only allowed in DEVELOP/FIX (current: {state['phase']})", file=sys.stderr)
        return 2
    state["phase"] = "TEST"
    state["history"].append(
        {"at": _now_iso(), "event": "submit_dev", "fix_cycle": state["fix_cycle"], "summary": args.summary}
    )
    save_state(proj, state)
    print(json.dumps({"phase": "TEST", "fix_cycle": state["fix_cycle"]}))
    return 0


def cmd_test_result(args: argparse.Namespace) -> int:
    proj = Path(args.project).resolve()
    state = load_state(proj)
    if state["phase"] != "TEST":
        print(f"ERROR: test-result only allowed in TEST phase (current: {state['phase']})", file=sys.stderr)
        return 2
    verdict = args.status.upper()
    if verdict == "PASS":
        archived = None
        if args.archive:
            res = run_openspec(["archive", state["change"], "-y", "--json"], cwd=proj)
            if res.returncode != 0:
                print("ERROR: OpenSpec archive failed:", file=sys.stderr)
                print(res.stdout or res.stderr, file=sys.stderr)
                return 2
            archived = json.loads(res.stdout)
        state["phase"] = "DONE"
        state["history"].append(
            {"at": _now_iso(), "event": "test_pass", "evidence": args.evidence, "archived": bool(archived)}
        )
        save_state(proj, state)
        print(json.dumps({"phase": "DONE", "archived": bool(archived)}, indent=2))
        return 0

    next_fix = state["fix_cycle"] + 1
    state["fix_cycle"] = next_fix
    if next_fix > state["max_fix_cycles"]:
        state["phase"] = "STOPPED_NO_PROGRESS"
        state["history"].append(
            {"at": _now_iso(), "event": "test_fail_stop", "fix_cycle": next_fix, "evidence": args.evidence}
        )
        save_state(proj, state)
        print(
            f"STOP: Independent Tester failed after {state['max_fix_cycles']} fix cycles. "
            "Escalate to operator.",
            file=sys.stderr,
        )
        return 3

    state["phase"] = "FIX"
    state["history"].append(
        {"at": _now_iso(), "event": "test_fail", "fix_cycle": next_fix, "evidence": args.evidence}
    )
    save_state(proj, state)
    print(json.dumps({"phase": "FIX", "fix_cycle": next_fix, "max_fix_cycles": state["max_fix_cycles"]}))
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    proj = Path(args.project).resolve()
    state = load_state(proj)
    print(json.dumps(state, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="aipo", description="AIPO Lite deterministic orchestrator CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    d = sub.add_parser("doctor")
    d.add_argument("--project", default=None)
    d.set_defaults(func=cmd_doctor)

    i = sub.add_parser("init")
    i.add_argument("project")
    i.add_argument("--change", required=True)
    i.set_defaults(func=cmd_init)

    sr = sub.add_parser("spec-round")
    sr.add_argument("project")
    sr.add_argument("--summary", required=True)
    sr.set_defaults(func=cmd_spec_round)

    ac = sub.add_parser("accept")
    ac.add_argument("project")
    ac.add_argument("--by", required=True)
    ac.set_defaults(func=cmd_accept)

    gd = sub.add_parser("gate-dev")
    gd.add_argument("project")
    gd.set_defaults(func=cmd_gate_dev)

    sd = sub.add_parser("submit-dev")
    sd.add_argument("project")
    sd.add_argument("--summary", required=True)
    sd.set_defaults(func=cmd_submit_dev)

    tr = sub.add_parser("test-result")
    tr.add_argument("project")
    tr.add_argument("--status", choices=["PASS", "FAIL"], required=True)
    tr.add_argument("--evidence", required=True)
    tr.add_argument("--archive", action="store_true")
    tr.set_defaults(func=cmd_test_result)

    st = sub.add_parser("status")
    st.add_argument("project")
    st.set_defaults(func=cmd_status)
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
