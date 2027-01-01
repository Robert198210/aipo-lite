# AIPO Lite v0.1.0 — Experimental

AIPO Lite is an experimental, local project orchestrator for Cursor. It separates specification, implementation, and independent verification so that work does not start before an operator approves a spec. The CLI works without Cursor; Cursor supplies the agent-facing workflow, not the state machine.

## Architecture

- **Cursor skill** (`.cursor/skills/aipo/SKILL.md`): playbooks for an orchestrator, a specifier, a developer, and an independent tester. These are instructions, not a sandbox or an access-control system.
- **Python CLI** (`.cursor/skills/aipo/scripts/aipo.py`): tracks phases in `.aipo/state.json`, limits specification and repair rounds, and checks whether approved spec files have changed before development. The CLI uses the Python standard library and does not call model APIs.
- **OpenSpec**: installed separately. AIPO invokes it to scaffold, validate, and archive changes. The wrapper sets `OPENSPEC_TELEMETRY=0` and `CI=true` for those calls.
- **Model-routing reference**: optional, advisory documentation, with a JSON Schema, example policy, and synthetic records. The CLI does not implement automatic model selection or billing.

## Installation

Use Python 3.10 or later, Git, and OpenSpec 2.4.1 on `PATH`. If installing OpenSpec with npm, its package requires Node.js 22.20.0 or later:

```sh
npm install --global @fission-ai/openspec@2.4.1
python3 .cursor/skills/aipo/scripts/aipo.py doctor
```

Alternatively, point `OPENSPEC_BIN` to a trusted existing executable. Run commands from the AIPO directory. For Cursor integration, place the `.cursor/skills/aipo/` directory under the workspace root. Neither Cursor nor model credentials are required for the CLI tests.

## Usage

Start with a disposable project directory on a local workstation or a development runner. No server, database, or hosted account is needed. The `init` command creates a Git repository in the target directory if it does not already have one; it does not create a commit.

```sh
AIPO=.cursor/skills/aipo/scripts/aipo.py
PROJECT=./demo-project
python3 "$AIPO" init "$PROJECT" --change add-text-export
python3 "$AIPO" spec-round "$PROJECT" --summary 'Document plain-text export behavior'
```

Fill in `proposal.md`, `design.md`, `tasks.md`, and the scenario specs under `$PROJECT/openspec/changes/add-text-export/`. After an operator reviews the specification:

```sh
python3 "$AIPO" accept "$PROJECT" --by operator
python3 "$AIPO" gate-dev "$PROJECT"
# Implement only the approved change, then hand it to an independent tester.
python3 "$AIPO" submit-dev "$PROJECT" --summary 'Implemented plain-text export'
# Run the accepted scenarios; record PASS only after collecting fresh evidence.
python3 "$AIPO" test-result "$PROJECT" --status PASS --evidence 'See the local scenario test log' --archive
python3 "$AIPO" status "$PROJECT"
```

Run the included tests with `python3 -B -m unittest discover -s tests -v`. Tests require the real OpenSpec CLI and create disposable projects under the system temporary directory.

## Known security and integrity limitations

**Experimental release.** Use AIPO Lite only in local development workspaces with trusted operators. Do not expose it as a service or use it as a production approval control.

- **No authentication or sandbox.** Approval labels are self-reported, and role separation depends on the operator and agent host. The state file and history are writable local JSON, not tamper-evident audit records. Keep workspace write access limited to trusted users.
- **The specification seal is checked at the development gate, not at `PASS` or archive.** It checks selected specification files, not implementation code or test evidence. Do not edit sealed files, including task checkboxes, after approval. Before recording `PASS`, independently verify the accepted scenarios and recheck the seal as described in the [skill guide](.cursor/skills/aipo/SKILL.md).
- **Local inputs and tools must be trusted.** Use simple, operator-selected change names and trusted workspace paths. Change paths are not confined to a security boundary. AIPO runs the selected OpenSpec executable with the caller's permissions; use a trusted installation and do not accept executable paths from untrusted input.
- **State can be reset.** Do not rerun `init` on an in-progress project. Keep approval evidence outside the mutable runtime state if it must be retained.

See [SECURITY.md](SECURITY.md) for private vulnerability reporting.

## Licensing

AIPO-authored material is available under the [MIT License](LICENSE). See [Third-Party Notices](THIRD_PARTY_NOTICES.md) for separate upstream terms and required attribution.
