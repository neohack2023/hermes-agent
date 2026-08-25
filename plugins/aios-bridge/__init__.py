"""AIOS bootstrap plugin for Hermes.

The plugin contributes only a small routing hint. Canon and live project state
remain in their declared authority surfaces and are fetched just in time.
"""

from __future__ import annotations

import re
from pathlib import Path


_PLUGIN_DIR = Path(__file__).resolve().parent
_SKILL_PATH = _PLUGIN_DIR / "skills" / "aios-orchestrator" / "SKILL.md"

_AIOS_SIGNALS = re.compile(
    r"(?:"
    r"::AIOS|AI_MEMORY_OS|AI_KNOWLEDGE_SYSTEM|\bAIOS\b|"
    r"Ne0\s*Hack|Lexi\s*Con|Girls\s+of\s+Gaming|"
    r"\bLooper\b|Daily\s+Derail|Sora\s+video|"
    r"Ubuntu(?:/|\s+)ML|autonomic\s+OS|contractor\s+systems"
    r")",
    re.IGNORECASE,
)

_BOOTSTRAP_CONTEXT = """\
AIOS routing is available for this task. Load the bundled skill
`aios-bridge:aios-orchestrator` before retrieving project context.

Use the connected Notion tools to resolve exact page/database titles. Start
with `AIOS_MASTER_OPERATOR — v0.1` and `00_AGENT_WORKFLOW_ROUTER`; query the
Project Scope Registry and Capability Registry only as needed. Retrieve the
smallest current handoff/packet. Notion owns governed memory, Drive owns its
declared runtime/control-plane surfaces, GitHub owns live repository facts,
and chat/Hermes memory is transient. `::AIOS` grants routing authority only,
never destination-write authority. Never persist conversation content as
canon or bypass STONE → MASON governance.
"""


def _should_inject(user_message: str) -> bool:
    return bool(user_message and _AIOS_SIGNALS.search(user_message))


def _inject_aios_context(user_message: str = "", **kwargs):
    """Inject a compact router pointer only for AIOS-related turns."""
    if not _should_inject(user_message):
        return None
    return {"context": _BOOTSTRAP_CONTEXT}


def _aios_status(raw_args: str = "") -> str:
    payload = raw_args.strip()
    suffix = f" Task payload: {payload}" if payload else ""
    return (
        "AIOS bootstrap is active. Invoke it naturally with `::AIOS <task>`. "
        "Hermes will resolve scope through the registered Notion router and "
        "remain read-only until the applicable governance path authorizes a "
        f"specific write.{suffix}"
    )


def register(ctx) -> None:
    """Register the AIOS routing hook, status command, and bundled skill."""
    ctx.register_hook("pre_llm_call", _inject_aios_context)
    ctx.register_command(
        "aios",
        _aios_status,
        description="Show AIOS routing status and invocation guidance",
        args_hint="[task]",
    )
    ctx.register_skill("aios-orchestrator", _SKILL_PATH)

