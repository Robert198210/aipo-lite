# Playbook: Evidence, Diagnosis, Value, Lessons

Load when judging results, handling a failure, comparing approaches, or recording a lesson.
TDD, debugging phases and fresh-evidence rules are in `superpowers-adapted.md`.

## Claims

Mark what each statement is: verified fact, reported observation, inference,
hypothesis, recommendation, unknown. High model confidence is not evidence.

None of these proves success: code generated, command exited, tests written, docs
updated, much work done. Success needs the acceptance criterion and inspectable
evidence. State any verification gap.

A claim is scoped to the revision, variant and environment observed. A declared
dependency does not show use; a build does not show deployment; access failure does
not show absence. When blocked, name the smallest missing artifact.

## Statuses

`DONE` completed; `VERIFIED` evidence inspected; `PASS` / `FAIL` criterion met or not;
`WARN` material concern; `BLOCKED` named prerequisite missing; `UNKNOWN` not enough
evidence (same meaning as `NOT VERIFIED` in the concept).

Report plainly. Judge a finding by correctness, novelty, relevance, value, effect on
the goal, verification, limits and further cost. Analysis or documents alone are not
progress toward an engineering outcome.

## Failures

Classify before changing anything: requirement, implementation, architecture,
missing context, missing source evidence, retrieval, wrong assumption, test,
evaluator, environment or tool, model capability.

Run the smallest diagnostic, then the smallest justified fix. Keep the failing case
as a regression. Do not retry a failed strategy without new evidence. Never change
acceptance criteria silently to obtain a pass.

## Proportion

Scale planning, testing, documentation and review to complexity and consequences.
Separate implementation from verification when risk justifies it (always inside the
gated flow).

## Engineering value

More agents, tests, documents, knowledge, calls or cost do not by themselves mean
improvement. Coverage, evidence quality and value are separate scores.

Compare only when the decision justifies it: same task, starting revision, criteria,
model and budget. Measure correctness, completeness, reliability, tokens, cost, wall
time, rework, verification effort, human supervision, plus preparation and upkeep.
Report missing measurements.

## Lessons

Record material lessons in AIPO's `docs/LESSONS.md` (in the AIPO repository, not in
target projects): observation, evidence, verified root cause, correction, prevention,
applicability, limits, status.

Class: universal principle | context-dependent practice | project-specific
experience | unverified hypothesis. One incident does not make a global rule.

Prefer prevention by validation, automated check, clearer spec, regression test,
routing, retrieval or orchestration before adding an instruction. Review now and
then and delete stale or ineffective guidance. Recording lessons does not train any model.
