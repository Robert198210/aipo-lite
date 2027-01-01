# Playbook: Context Engineering and Project State

Load when writing instructions, handing off work, pausing, or resuming.
Use this playbook for local development and handoffs between operators or agent sessions.

## Startup context

- Keep always-loaded instructions concise, specific, verifiable, consistent, relevant
  to most tasks, and free of duplicates.
- About 200 lines per instruction file is a guideline, not a hard limit.
- Measure the aggregate: imported files, inherited and project rules, skill
  descriptions, duplicates. Moving text into another auto-loaded file saves nothing.
- If tokens cannot be measured, report bytes or lines and call the figure an estimate.

## Layers and retrieval

1. Essential instructions and objective.
2. Skill and playbook metadata.
3. The procedure for the current task.
4. References, sources, decisions, evidence - on demand.

Retrieve by path, symbol, requirement ID, commit, decision record or excerpt. Check
indexes before whole documents. Widen only when evidence is insufficient. Keep the
route back to the authoritative source.

## Long projects

Keep a compact checkpoint. Replace obsolete working context with accurate summaries.
Keep decisions with rationale, open questions, dependencies and evidence locators.
Summaries must not drop requirements, limitations or mandatory acceptance criteria.

## Tools and instructions

Few non-overlapping tools; bounded, targeted, structured output. Enforce mandatory
checks with scripts or hooks rather than prose. Add an example to a skill only after
an observed failure. Delete redundant, obsolete or contradictory instructions.

## Where project state lives

One owner per fact. Reuse the project's existing files; do not create a parallel set.

| Information | Authoritative location |
|---|---|
| Objective, scope, acceptance criteria | `openspec/changes/<change>/` (sealed at ACCEPT) |
| Design decisions | `design.md`; later decisions in the project's decision log or checkpoint |
| Phase, gates, verdict evidence | `.aipo/state.json` (written only by `aipo.py`) |
| Checkpoint: now, next step, blockers | `.agent/tree-of-work/current-state.md` |
| Roadmap, milestones, backlog, issues | existing project roadmap or task file |
| Resources and model decisions | checkpoint, until the CLI records them |
| History | Git |

If checkpoint or state files are git-ignored in a project, they are local only:
copy anything that must survive into a versioned file.

## A checkpoint answers

Objective; current milestone; position toward the goal; done; verified (with
evidence); unmet criteria; in progress; new risks and dependencies; open questions;
decisions and why; blockers; next executable step; remaining necessary work.

## Update triggers

Significant task or milestone done; verification result changed; new material
problem or dependency; decision or plan changed; pause, handoff, session end. Not
after every tool call.

Classify each new finding: blocks the goal / do in this milestone / defer / history
only / discard.

State reality, not intent. Keep completed separate from verified. Mark obsolete
entries. Link to evidence instead of copying it. A new session must be able to
resume from these files without the chat history.
