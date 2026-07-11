# Context Budget and Handoff Policy

## Pressure model

Exact percentages are valid only when the runtime exposes both used context and maximum context.

| Level | Exact range | Required behavior |
|---|---:|---|
| Green | 0–49% | Continue normally |
| Yellow | 50–69% | Checkpoint after the current coherent unit |
| Orange | 70–84% | Stop opening major workstreams and validate a handoff |
| Red | 85–100% | Freeze scope expansion and transfer to fresh context |

These are operational defaults, not claims about hidden model behavior.

## Estimated pressure signals

When exact usage is unavailable, classify pressure from observable continuity signals and label it **estimated**.

### Green

- Objective and acceptance criteria remain clear.
- Few files or subproblems are active.
- Current evidence and next action are easy to name.
- No repeated corrections or forgotten decisions.

### Yellow

- Several files, branches, or subproblems are active.
- One earlier decision had to be re-read.
- Tool output is becoming difficult to track.
- A meaningful milestone passed without a checkpoint.

### Orange

- Searches, questions, or explanations are being repeated.
- Earlier constraints are omitted or contradicted.
- Failed approaches are mixed with the current approach.
- The task is crossing repositories, agents, models, or execution environments.
- A major new workstream would start before current state is consolidated.

### Red

- Verified work cannot be distinguished from attempted work.
- The objective or next action changes without an explicit decision.
- Important constraints have been forgotten repeatedly.
- Repository state and conversational claims disagree.
- Compression, termination, or forced switching is imminent.

Do not average away a Red signal. One serious continuity failure is enough to require handoff.

## Mandatory handoff triggers

Create or refresh a packet:

- Before context compression when practical
- After a major milestone
- Before changing agent, model, toolchain, repository, or machine
- Before a destructive, privileged, externally visible, or irreversible action
- Before pausing a multi-stage task
- After discovering a material contradiction
- At Orange or Red pressure
- When the user requests a recap, continuation packet, pause-safe state, or session transfer

## Packet quality contract

A valid packet distinguishes:

- **Requested:** required by the user, issue, or task
- **Planned:** intended but not performed
- **Attempted:** performed without proof of success
- **Changed:** files or state actually modified
- **Verified:** supported by tests, commands, inspection, or authoritative evidence
- **Blocked:** prevented by a named dependency, permission, or decision
- **Next:** one concrete safe action

Avoid narrative diaries. Preserve state transitions and evidence.

## Fresh-context resume protocol

A new agent must:

1. Validate packet structure.
2. Inspect current working state.
3. Re-run cheap, high-value checks.
4. Identify stale claims.
5. Confirm scope and approval boundaries.
6. Continue from the smallest verified next action.

Never trust these claims without rechecking:

- Branch and commit
- Working-tree cleanliness
- Test status
- Running services
- External resources
- Account or deployment state
- File existence
- Time-sensitive research

## Memory promotion

Temporary task state may be promoted only when it is:

- Durable across future tasks
- Supported by evidence
- Not a duplicate of existing canon
- Scoped to the correct knowledge layer
- Reviewed for contradictions and superseded guidance

| Candidate | Destination |
|---|---|
| Cross-agent project rule | `AGENTS.md` or project context |
| Hermes-specific procedure | Skill |
| Architectural decision | ADR |
| Testable requirement | Verification contract or CI |
| Failed experiment with future value | Experiment archive |
| Temporary continuation state | Do not promote |

## Privacy and safety

Never store:

- Passwords, API keys, tokens, session cookies, private keys, or recovery codes
- Full environment dumps containing secrets
- Private chain-of-thought
- Unnecessary personal data
- Large raw logs when a concise excerpt or file reference is enough

Record the presence of a secret as `[REDACTED: credential present]`, never its value.
