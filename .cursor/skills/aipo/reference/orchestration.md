# Playbook: Orchestration, Model Selection, Cost

Load when planning work, delegating, choosing a model, or checking spend.
This is guidance for the agent. `aipo.py` enforces none of it unless stated.

## Goal control

Keep visible: end goal, business and technical outcome, Definition of Done, current
and remaining milestones, acceptance criteria.

A significant task must advance the goal, reduce a material risk, or unblock a
dependency. Before adding work, answer: why, what value, what cost, what if
skipped, is there a simpler way, does it block the goal? Park what fails the test.
Milestones serve the goal; they are not the goal.

## Autonomy

Continue without asking for routine, reversible decisions inside approved scope.
Ask the owner only for: a material ambiguity, a significant scope or architecture
change, budget overrun, significant security or production risk, irreversible or
destructive action, an unresolvable dependency, or a business decision.

A local blocker does not stop independent work. Gates and authorization rules are
never bypassed. Stricter rules of the host project take precedence.

## Agents

Use the fewest agents that can do the work. Roles are responsibilities, not
necessarily separate invocations: Orchestrator and Specifier may share a session.
Inside the `/aipo` gated flow the Tester stays separate from the Developer. Trivial
work does not need `/aipo`.

Before launching a subagent state: objective, deliverable, required context, model,
dependencies, budget if relevant, acceptance criteria, and why one agent is not enough.

Parallelize only independent tasks; isolate workspaces for concurrent edits. No
duplicate analysis unless independent verification is worth its cost. No reviewer
chains. Stop delegation that produces no progress. The Orchestrator integrates.

## Model selection

Deterministic software first; then the cheapest option expected to meet correctness
and risk. Routing policy, decision records and the performance registry:
`model-routing.md`.

## Tokens and cost

Target: correct engineering outcome per total tokens, money and time - not minimum tokens.

Record, where the platform reports it, per agent, task, model, milestone, project:
input, output, cached input, cache creation, reasoning tokens; model invocations,
retries, subagents, tool calls, wall time, billed cost or provider usage.

Rules:
- Label each figure `actual`, `estimated` or `unavailable`. Never invent a value.
- Aggregate with scripts from provider data; do not ask a model to count its own tokens.
- Count each usage once: a parent total may already include its subagents.
- Separate engineering work from process overhead.
- Set limits where the platform can enforce them; warn early only on reliable data.
- When spend grows without progress, change the approach.

Common waste: large startup context, rereading files, large tool output, duplicated
research, unnecessary subagents or documents, repeated failed attempts, wrong model,
long history, redundant verification.

**Current enforcement:** iteration caps only (4 Specifier rounds, 2 fix cycles).
No token measurement or budget limit exists. Report `tokens: unavailable`.
