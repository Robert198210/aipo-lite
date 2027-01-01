# Adapted Superpowers Discipline (AIPO Lite Subset)

Attribution: Distilled from [obra/superpowers](https://github.com/obra/superpowers) v7.1.0 (commit `522986d`, MIT License, Copyright Jesse Vincent).
Only three execution/verification skills are adapted here. `brainstorming`, `writing-plans`, `using-superpowers`, and session hooks are intentionally excluded to avoid duplicating OpenSpec and AIPO Orchestrator.

## 1. Test-Driven Development (Developer)

- Write a failing test before writing production code for every new behavior.
- Watch it fail for the expected reason (Red).
- Write the minimal code to make it pass (Green).
- Refactor only while tests remain green.
- Never skip the failing-test step for non-trivial logic.

## 2. Systematic Debugging (Developer / Fix Cycle)

- Never guess or apply random patches.
- Phase 1 (Root Cause): Reproduce the failure, read the exact error/stack trace, inspect recent changes, trace data flow to the origin.
- Phase 2 (Hypothesis): State one clear hypothesis before editing.
- Phase 3 (Fix): Write a regression test reproducing the bug, apply the minimal fix, verify the test passes.
- If a fix cycle fails twice with no measurable progress, STOP and escalate to the operator (AIPO max 2 fix cycles).

## 3. Verification Before Completion (Independent Tester)

- Iron Law: No completion claims without fresh verification evidence.
- Run the actual verification command (tests, CLI execution, exit codes) in the current state — never rely on previous runs, mocks, or "should work".
- Report exact commands run, exit codes, and observed outputs.
- Independent Tester must evaluate against the accepted OpenSpec scenarios (`specs/**/*.md`), not against the Developer's summary.
