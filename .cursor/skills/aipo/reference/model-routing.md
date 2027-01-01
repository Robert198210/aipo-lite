# Playbook: Model Routing, Decision Records, Performance Registry

Load when routing a material task, escalating, or reviewing routing results.
**Status: specification only.** No code writes, validates or aggregates these records yet.

Files: `mrdr.schema.json` (record format), `routing-policy.example.json` (configurable
policy). Concrete model names belong in a local copy of the policy, never in playbooks.

## Decide

1. Can deterministic software do it (parse, diff, checksum, validate, test, monitor,
   fixed transform)? Use it.
2. Assess complexity, uncertainty, risk, required capabilities, and how detectable a
   wrong result is.
3. Keep only options that have the capabilities and can plausibly meet the
   correctness requirement.
4. Compare expected total cost:
   `attempt + verification + P(fail) x recovery + P(undetected fail) x consequence`.
   Recovery includes retries, rework and escalation.
5. Pick the cheapest expected option that meets the requirement; break ties on time.

Probabilities come from the registry when its evidence level allows; otherwise they
are judgment and must be described as estimates. The cheapest model is not the
default: with high risk, weak verification or costly recovery, start stronger. With
low risk and a deterministic acceptance test, start lighter.

Tiers: `light` (routine, clear criteria), `balanced` (standard engineering),
`advanced` (architecture, hard debugging, ambiguity, high risk). Guidelines only.

## Diagnose before escalating

| `diagnosed_cause` | Action |
|---|---|
| `specification` | Fix or clarify the requirement |
| `missing_context` | Supply the missing evidence; same model |
| `implementation_defect` | Fix it; escalate only if the same model repeatedly cannot |
| `tool_failure` | Repair or retry the tool |
| `evaluation_defect` | Fix the test or rubric, record the change; never loosen silently |
| `model_capability` | Escalate tier or reasoning effort |
| `unknown` | Run one cheap diagnostic first |

A new attempt under a changed decision is a **new** decision with
`previous_decision_id` and `diagnosed_cause`. Escalating for a cause other than
`model_capability` requires the reason in `rationale`. The `/aipo` limit of 2 fix
cycles still applies.

## Records

Append-only JSONL in the target project: `.aipo/routing.jsonl`. Version it (or a
copy) if `.aipo/` is git-ignored.

- `decision`: written **before** execution. Never edited.
- `outcome`: written after. Links by `decision_id` and `decision_sha256`
  (SHA-256 of the decision as JSON with sorted keys, no whitespace, UTF-8).
- Corrections and late findings (for example a defect found after `PASS`) are a new
  outcome with `supersedes`.

**Which tasks:** none for trivial tool calls. `compact` for routine delegated or gated
tasks. `full` for high risk, high complexity, escalations, or expensive work.
Keep text to one or two sentences. No prompts, secrets or personal data.

## Measurement

- Every number is `{value, basis, source}`; basis is `actual` (provider or platform
  reported), `estimated` (state the method) or `unknown` (value `null`, never 0).
- `selection.model_id` is what was requested; `actual_model` is what ran. Unknown
  if the platform does not report it.
- Cost: billed amount is `actual`; tokens x list price is `estimated`; flat
  subscription with no per-request figure is `unknown`. Never mix currencies.
- Providers differ: set `cached_in_input` and `reasoning_in_output` so subsets are
  not added twice.
- Deduplicate by `usage_id`. `self` covers one agent; `inclusive` covers its
  subagents too. For a total use one inclusive figure **or** the sum of self
  entries, never both.
- With missing values report the sum as a lower bound plus coverage (`3 of 5 known`).

## Performance Registry

A **derived** aggregate built by script from outcome records; never edited by hand
and never computed by a model. No database. Planned location in the AIPO repository:
`registry/model-registry.json`, containing numbers and identifiers only.

Key: `model_id`, `model_version`, `reasoning_effort`, `category`; split by
complexity and risk when samples allow.

Per key: samples, chains, verified successes, first-attempt successes, failures by
cause, unverified, escalations, median rework cycles, total and per-success cost and
tokens with coverage, median wall time, first and last date.

Rules:
- **Verified success** = `PASS`, `independent: true`, method
  `deterministic_test`, `independent_review` or `direct_observation`.
  `self_report`, `none` and `UNKNOWN` are not successes.
- A task's whole chain (retries, escalations) is charged to the **first** choice:
  `cost per verified success = chain cost / verified successful chains`.
- Specification, context, tool and evaluation failures stay in cost but are left out
  of the capability success rate. `unknown` causes are reported separately.
- Ranking: first filter on the required correctness, then expected total cost, then
  time. Never rank by tokens alone or by external benchmark scores.
- Evidence level: below `indicative_min_samples` = `insufficient` (no conclusion);
  below `usable_min_samples` = `indicative`; otherwise `usable`. These thresholds
  are heuristics, not statistics.
- Compare only within the same category, complexity and risk. Routing is not
  random: stronger models get harder tasks. A new model version starts empty.

## Context use

Never load the registry or `routing.jsonl` into an agent. Query by category and
return at most `registry_query_max_rows` summary rows, to the Orchestrator only.
Subagents receive their task, not routing history.

## Sources and integration

| Field | Source | Status |
|---|---|---|
| Phase times, fix cycles, verdict text | `.aipo/state.json` history | Available |
| Changed files, revision | Git | Available |
| `model_id`, effort in `model_params` | Cursor hook input | Documented, not tested |
| Subagent model | `subagentStart` hook | Documented, not tested |
| Subagent duration, tool calls | `subagentStop` hook | Documented, not tested |
| Token usage, billed cost | Not in the hooks documentation; dashboard or SDK unchecked | `unknown` |

Hook facts: <https://cursor.com/docs/agent/hooks>, read 2026-12-26. That page lists
`context_tokens` for compaction only, which is window size, not consumption.

Flow: Orchestrator writes the decision before delegating or starting a task; the
outcome is written after `test-result` (or on failure or abandonment); the registry
is rebuilt on demand.
