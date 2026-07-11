---
name: context-budget-handoff
description: "Manage context pressure, preserve evidence-grounded task state, and create safe handoff packets for long or multi-session work."
version: 1.0.0
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Workflow, Context, Handoff, Safety, Continuity]
    requires_tools: [terminal, read_file]
---

# Context Budget and Handoff

Use this skill for long, multi-stage, or transferable work: before context compression, after major milestones, when repetition or forgotten constraints appear, before switching agents/models/tools, before pausing, and when resuming from a prior packet.

The skill preserves task state without turning temporary notes into permanent memory.

## Non-negotiable rules

1. Report an exact context percentage only when Hermes exposes both used and maximum context. Otherwise label the pressure level **estimated**.
2. Record decisions, evidence, commands, file paths, results, risks, and next actions. Never record private chain-of-thought, credentials, tokens, private keys, cookies, or copied secret values.
3. Treat every handoff as orientation, not proof. On resume, verify repository and environment state before changing anything.
4. Never promote temporary notes into memory, `AGENTS.md`, context files, architecture records, or other canon automatically. List promotion candidates separately with evidence.
5. Separate **requested**, **planned**, **attempted**, **changed**, **verified**, and **blocked** work.
6. The packet must end with one concrete, safe next action. “Continue working” is invalid.
7. A packet cannot authorize destructive, externally visible, privileged, or irreversible actions.

Read `${HERMES_SKILL_DIR}/references/POLICY.md` when thresholds, triggers, resume checks, privacy, or memory-promotion rules are needed. Use `${HERMES_SKILL_DIR}/templates/HANDOFF.md` as the canonical packet shape.

## Quick reference

All helper commands use only Python's standard library.

```bash
uv run python3 ${HERMES_SKILL_DIR}/scripts/handoff.py --help
```

Default packet:

```text
.agent/handoffs/current.md
```

### Start

At the beginning of substantial work, establish:

- Objective
- Measurable acceptance criteria
- Included and excluded scope
- Safety band or approval boundary
- Verification contract
- First exact action

Create the packet:

```bash
uv run python3 ${HERMES_SKILL_DIR}/scripts/handoff.py init \
  --task "<task name>" \
  --objective "<objective>" \
  --next-action "<first concrete action>"
```

Then replace the template placeholders with grounded repository facts. Do not invent acceptance criteria or repository state.

### Check context pressure

When exact usage is available:

```bash
uv run python3 ${HERMES_SKILL_DIR}/scripts/handoff.py assess \
  --used <used_tokens> \
  --limit <context_limit>
```

When exact usage is unavailable, use the observable signals in the policy and say the result is estimated.

- **Green:** continue normally.
- **Yellow:** checkpoint after the current coherent unit.
- **Orange:** stop opening major branches and prepare a validated handoff.
- **Red:** freeze scope expansion and transfer to fresh context.

### Checkpoint

Checkpoint after a meaningful milestone, failed approach, changed decision, verification run, or newly discovered risk:

```bash
uv run python3 ${HERMES_SKILL_DIR}/scripts/handoff.py checkpoint \
  --pressure orange \
  --summary "<what changed>" \
  --next-action "<single exact next action>"
```

After appending the checkpoint, update the detailed packet sections. The checkpoint log is not a substitute for evidence tables.

### Handoff

Before compression, pausing, or switching context:

1. Update every required section.
2. Separate completed work from attempted or merely planned work.
3. Include exact commands and concise results.
4. Record unresolved risks and the smallest next safe action.
5. Validate:

```bash
uv run python3 ${HERMES_SKILL_DIR}/scripts/handoff.py validate
```

Do not declare the packet ready while validation errors remain.

### Resume

1. Read and validate the packet.
2. Inspect current repository/environment state independently.
3. Compare actual state with packet claims.
4. Mark stale or contradicted claims.
5. Confirm objective, scope, safety boundary, unresolved risk, and next action.
6. Continue only from the smallest verified next action.

For a Git repository, begin with:

```bash
git status --short
git diff --stat
git log -5 --oneline
```

Generate a compact orientation summary:

```bash
uv run python3 ${HERMES_SKILL_DIR}/scripts/handoff.py inject
```

The summary is orientation only. Read the full packet before consequential work.

### Close

1. Run final verification or state exactly what was not verified.
2. Mark the task `complete`, `blocked`, or `abandoned`.
3. List durable memory candidates with evidence.
4. Archive the packet without automatically promoting it:

```bash
uv run python3 ${HERMES_SKILL_DIR}/scripts/handoff.py archive \
  --status complete
```

## Completion report

Whenever creating or resuming a handoff, report:

- Pressure level and whether it is exact or estimated
- Packet path
- Last verified milestone
- Main unresolved risk
- Exact next action
- Validation result
