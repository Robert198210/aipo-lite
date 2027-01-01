---
name: aipo
description: >
  AIPO Lite — minimal, domain-agnostic AI Project Orchestrator skill for Cursor.
  Enforces Specifier (max 4 rounds) -> ACCEPT (spec hash seal) -> Developer ->
  Independent Tester (max 2 fix cycles) -> DONE using OpenSpec v2.4.1,
  tree-of-work, incremental-implementation, and adapted Superpowers discipline.
---

# `/aipo` — AIPO Lite Project Orchestrator

## Principles

1. **Reuse First:** Uses OpenSpec v2.4.1 (`OPENSPEC_TELEMETRY=0`) for specs/changes, `tree-of-work` for focus/recovery, `incremental-implementation` for thin slices, and `reference/superpowers-adapted.md` for TDD, debugging, and verification.
2. **Role Separation:**
   - **Orchestrator:** Owns goal, scope, phase transitions, progress, and budget/iteration limits. **Does NOT write application code.**
   - **Specifier:** Clarifies requirements in **at most 4 rounds** and authors OpenSpec artifacts (`proposal.md`, `design.md`, `tasks.md`, `specs/**/*.md`).
   - **Developer:** Implements approved tasks in thin slices using TDD. **Blocked until `ACCEPT`.**
   - **Independent Tester:** Verifies implementation against accepted OpenSpec scenarios with fresh evidence.
3. **Budget & Iteration Control:** If exact token counts are unavailable in the Cursor runtime, report `tokens: unavailable` explicitly and enforce deterministic iteration caps (`max_specifier_rounds = 4`, `max_fix_cycles = 2`).
4. **Goal First:** Every significant task advances the approved goal, reduces a material risk, or unblocks a dependency. Stop when the Definition of Done is met.
5. **Proceed Autonomously** inside approved scope. Ask only for material ambiguity, scope/budget/architecture change, security or production risk, destructive action, or a business decision. A local blocker does not stop independent work.
6. **Evidence Over Claims:** Separate done from verified; report `UNKNOWN` when evidence is missing. Diagnose the failure class before redesigning or switching to a stronger model.
7. **Smallest Sufficient Effort:** Fewest agents, cheapest adequate model or a script, context loaded on demand, process proportional to risk.
8. **Keep State Current:** Update the checkpoint on milestones, changed results, new blockers, decisions, pauses and handoffs.

## Playbooks (load only the one the task needs)

Paths are relative to this skill directory.

| Read | When |
|---|---|
| `reference/orchestration.md` | Planning, delegating, checking cost |
| `reference/model-routing.md` | Routing a material task, escalating, reviewing model results |
| `reference/context-and-state.md` | Writing instructions, handoff, pause, resume, documentation |
| `reference/verification-and-learning.md` | Judging results, failures, comparisons, lessons |
| `reference/superpowers-adapted.md` | Implementing, debugging, testing |

## Engine CLI

Run the deterministic state-machine gatekeeper (`scripts/aipo.py` in this skill directory):

```bash
python3 .cursor/skills/aipo/scripts/aipo.py <command> [args]
```

Commands:
- `doctor [--project <dir>]` — Verify OpenSpec v2.4.1 binary, telemetry opt-out, and project state.
- `init <project_dir> --change <kebab-name>` — Initialize OpenSpec (`--tools cursor --scope project`), create change scaffold, and create `.aipo/state.json`.
- `spec-round <project_dir> --summary "<text>"` — Record a Specifier round (hard stop after 4).
- `accept <project_dir> --by "<owner>"` — Run `openspec validate <change> --json`, seal SHA-256 of spec artifacts, unlock `DEVELOP`.
- `gate-dev <project_dir>` — Verify `DEVELOP`/`FIX` phase, unmutated spec hash, and fix-cycle cap before any code edit.
- `submit-dev <project_dir> --summary "<text>"` — Hand off from Developer to Independent Tester (`TEST` phase).
- `test-result <project_dir> --status PASS|FAIL --evidence "<text>" [--archive]` — Record Independent Tester verdict. `PASS` -> `DONE` (with optional `openspec archive -y`). `FAIL` -> `FIX` (or `STOPPED_NO_PROGRESS` after 2 fix cycles).
- `status <project_dir>` — Print current state JSON for context recovery.

## Workflow

1. **SPECIFY:** Orchestrator runs `init`. Specifier runs up to 4 rounds (`spec-round`), writes OpenSpec artifacts, and presents the final spec to the user.
2. **ACCEPT:** User explicitly approves (`ACCEPT`). Orchestrator runs `accept` to validate and seal the spec hash.
3. **DEVELOP:** Developer runs `gate-dev`, implements tasks incrementally (`incremental-implementation` + TDD from `reference/superpowers-adapted.md`), and runs `submit-dev`.
4. **TEST (Independent):** Tester verifies against `specs/**/*.md` with fresh commands and records `test-result`.
5. **FIX (max 2 cycles):** On `FAIL`, Developer debugs systematically (`reference/superpowers-adapted.md`), fixes, and re-submits. After 2 failed fix cycles -> **STOP** and report blocker to operator.
6. **DONE:** Update user-facing documentation to match what was built, then on `PASS` archive the OpenSpec change (`--archive`) and report `DONE, VERIFIED, BLOCKED, NEXT`.

## Known gate defects (v0.1.0, confirmed 2026-12-26) - work around until fixed

- Do not tick `tasks.md` checkboxes between `ACCEPT` and the verdict, even if an OpenSpec apply skill says to: it breaks the spec seal. Track progress in the checkpoint.
- `test-result` does not recheck the seal (and `gate-dev` refuses `TEST`). Before recording `PASS`, the Tester compares the hash from this command with `approved_spec_sha256` in `status`:
  `python3 -c "import sys,pathlib; sys.path.insert(0,'.cursor/skills/aipo/scripts'); import aipo; print(aipo.compute_spec_hash(pathlib.Path('.'),'<change>')[0])"`
- Never run `init` on a project that already has `.aipo/state.json`: it resets phase, fix-cycle count and history.
