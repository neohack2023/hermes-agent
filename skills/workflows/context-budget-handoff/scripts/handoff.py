#!/usr/bin/env python3
"""Create and validate evidence-grounded task handoff packets."""

from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT_PACKET = Path(".agent/handoffs/current.md")
REQUIRED_HEADINGS = (
    "## Metadata",
    "## Objective",
    "## Acceptance Criteria",
    "## Scope",
    "## Canonical Sources",
    "## Verified Current State",
    "## Decisions and Rationale",
    "## Changes Made",
    "## Verification Evidence",
    "## Failed or Rejected Approaches",
    "## Risks and Unknowns",
    "## Permissions and External Effects",
    "## Exact Next Action",
    "## Continuation Commands",
    "## Memory Promotion Candidates",
    "## Checkpoint Log",
)
SECRET_PATTERNS = (
    (re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"), "private key"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), "API-key-like token"),
    (
        re.compile(
            r"(?i)\b(password|passwd|api[_ -]?key|access[_ -]?token|secret)"
            r"\s*[:=]\s*(?!\[REDACTED)[^\s]+"
        ),
        "credential assignment",
    ),
    (
        re.compile(r"(?i)\b(cookie|authorization)\s*:\s*(?!\[REDACTED)[^\n]+"),
        "session or authorization value",
    ),
)


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def repository_root() -> Path:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            check=True,
            capture_output=True,
            text=True,
        )
        return Path(result.stdout.strip())
    except (OSError, subprocess.CalledProcessError):
        return Path.cwd()


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")[:48] or "task"


def template_path() -> Path:
    return Path(__file__).resolve().parent.parent / "templates" / "HANDOFF.md"


def read_packet(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Handoff packet not found: {path}")
    return path.read_text(encoding="utf-8")


def replace_metadata(text: str, field: str, value: str) -> str:
    pattern = re.compile(rf"(?m)^- {re.escape(field)}:.*$")
    replacement = f"- {field}: {value}"
    if pattern.search(text):
        return pattern.sub(replacement, text, count=1)
    return text


def extract_metadata(text: str, field: str, default: str = "unknown") -> str:
    match = re.search(rf"(?m)^- {re.escape(field)}:\s*(.*)$", text)
    return match.group(1).strip() if match else default


def extract_section(text: str, heading: str) -> str:
    pattern = re.compile(rf"(?ms)^{re.escape(heading)}\s*\n(.*?)(?=^##\s|\Z)")
    match = pattern.search(text)
    return match.group(1).strip() if match else ""


def command_init(args: argparse.Namespace) -> int:
    packet = Path(args.packet)
    if packet.exists() and not args.force:
        print(f"Refusing to overwrite existing packet: {packet}", file=sys.stderr)
        print("Archive it first or pass --force after review.", file=sys.stderr)
        return 2

    created = utc_now()
    task_id = f"{created[:10]}-{slugify(args.task)}"
    content = template_path().read_text(encoding="utf-8")
    replacements = {
        "{{TASK_ID}}": task_id,
        "{{TASK_NAME}}": args.task,
        "{{CREATED_UTC}}": created,
        "{{UPDATED_UTC}}": created,
        "{{REPOSITORY_ROOT}}": str(repository_root()),
        "{{OBJECTIVE}}": args.objective,
        "{{NEXT_ACTION}}": args.next_action,
    }
    for marker, value in replacements.items():
        content = content.replace(marker, value)

    packet.parent.mkdir(parents=True, exist_ok=True)
    packet.write_text(content, encoding="utf-8")
    print(f"Created handoff packet: {packet}")
    print(f"Task ID: {task_id}")
    return 0


def command_assess(args: argparse.Namespace) -> int:
    if args.limit <= 0:
        print("--limit must be greater than zero", file=sys.stderr)
        return 2
    if args.used < 0:
        print("--used cannot be negative", file=sys.stderr)
        return 2

    percent = min(100.0, args.used / args.limit * 100)
    if percent < 50:
        level, action = "green", "Continue normally."
    elif percent < 70:
        level, action = "yellow", "Checkpoint after the current coherent unit."
    elif percent < 85:
        level, action = "orange", "Validate a handoff before opening another major workstream."
    else:
        level, action = "red", "Freeze scope expansion and transfer to fresh context."

    print(f"Pressure: {level}")
    print(f"Exact usage: {args.used}/{args.limit} ({percent:.1f}%)")
    print(f"Action: {action}")
    return 0


def command_checkpoint(args: argparse.Namespace) -> int:
    packet = Path(args.packet)
    content = read_packet(packet)
    if "## Checkpoint Log" not in content:
        print("Packet is missing '## Checkpoint Log'. Repair it before checkpointing.", file=sys.stderr)
        return 2

    now = utc_now()
    content = replace_metadata(content, "Pressure", args.pressure)
    content = replace_metadata(content, "Pressure basis", args.pressure_basis)
    content = replace_metadata(content, "Updated UTC", now)
    entry = (
        f"\n- {now} | pressure={args.pressure} | "
        f"{args.summary.strip()} | next={args.next_action.strip()}\n"
    )
    packet.write_text(content.rstrip() + entry, encoding="utf-8")
    print(f"Checkpoint appended: {packet}")
    return 0


def secret_warnings(content: str) -> list[str]:
    return sorted(
        {label for pattern, label in SECRET_PATTERNS if pattern.search(content)}
    )


def command_validate(args: argparse.Namespace) -> int:
    packet = Path(args.packet)
    content = read_packet(packet)
    errors: list[str] = []
    warnings: list[str] = []

    for heading in REQUIRED_HEADINGS:
        if heading not in content:
            errors.append(f"Missing required heading: {heading}")

    if "{{" in content or "}}" in content:
        errors.append("Unresolved template placeholders remain.")

    objective = extract_section(content, "## Objective")
    if not objective or objective.lower() in {"none", "tbd"}:
        errors.append("Objective is empty.")

    next_action = extract_section(content, "## Exact Next Action")
    if not next_action or next_action.lower() in {
        "continue",
        "continue working",
        "none",
        "tbd",
    }:
        errors.append("Exact Next Action is empty or non-actionable.")

    for finding in secret_warnings(content):
        errors.append(f"Possible secret detected: {finding}. Redact it before handoff.")

    if "not run" in extract_section(content, "## Verification Evidence").lower():
        warnings.append("Verification contains an unrun check; report it as unverified.")

    if extract_metadata(content, "Branch/commit") == "unverified":
        warnings.append("Branch/commit remains unverified.")

    if extract_metadata(content, "Pressure basis") not in {"exact", "estimated"}:
        warnings.append("Pressure basis should be 'exact' or 'estimated'.")

    print(f"Packet: {packet}")
    for error in errors:
        print(f"ERROR: {error}")
    for warning in warnings:
        print(f"WARNING: {warning}")

    if errors:
        print(f"Validation failed: {len(errors)} error(s), {len(warnings)} warning(s).")
        return 1

    print(f"Validation passed: 0 errors, {len(warnings)} warning(s).")
    return 0


def one_line(value: str, limit: int = 600) -> str:
    compact = " ".join(value.split())
    return compact if len(compact) <= limit else compact[: limit - 3] + "..."


def command_inject(args: argparse.Namespace) -> int:
    packet = Path(args.packet)
    if not packet.exists():
        print("No current handoff packet.")
        return 0

    content = read_packet(packet)
    fields = (
        ("Task", extract_metadata(content, "Task name")),
        ("Status", extract_metadata(content, "Status")),
        ("Pressure", extract_metadata(content, "Pressure")),
        ("Updated", extract_metadata(content, "Updated UTC")),
        ("Objective", one_line(extract_section(content, "## Objective"))),
        (
            "Verified state",
            one_line(extract_section(content, "## Verified Current State"), 800),
        ),
        ("Main risks", one_line(extract_section(content, "## Risks and Unknowns"), 800)),
        ("Next action", one_line(extract_section(content, "## Exact Next Action"))),
    )

    print("CONTEXT HANDOFF ORIENTATION")
    print("This packet is not proof. Re-check repository and environment state.")
    print(f"Packet: {packet}")
    for label, value in fields:
        print(f"{label}: {value or 'not recorded'}")
    return 0


def command_archive(args: argparse.Namespace) -> int:
    packet = Path(args.packet)
    content = read_packet(packet)
    now = utc_now()
    content = replace_metadata(content, "Status", args.status)
    content = replace_metadata(content, "Updated UTC", now)
    packet.write_text(content, encoding="utf-8")

    task_id = extract_metadata(
        content, "Task ID", slugify(extract_metadata(content, "Task name"))
    )
    archive_dir = Path(args.archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)
    destination = archive_dir / f"{task_id}-{args.status}.md"
    if destination.exists() and not args.force:
        print(f"Archive already exists: {destination}", file=sys.stderr)
        return 2

    shutil.copy2(packet, destination)
    if not args.keep_current:
        packet.unlink()
    print(f"Archived packet: {destination}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Create, assess, validate, summarize, and archive handoff packets."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_parser = subparsers.add_parser("init", help="Create a handoff packet.")
    init_parser.add_argument("--task", required=True)
    init_parser.add_argument("--objective", required=True)
    init_parser.add_argument("--next-action", required=True)
    init_parser.add_argument("--packet", default=str(DEFAULT_PACKET))
    init_parser.add_argument("--force", action="store_true")
    init_parser.set_defaults(func=command_init)

    assess_parser = subparsers.add_parser("assess", help="Calculate exact pressure.")
    assess_parser.add_argument("--used", required=True, type=int)
    assess_parser.add_argument("--limit", required=True, type=int)
    assess_parser.set_defaults(func=command_assess)

    checkpoint_parser = subparsers.add_parser("checkpoint", help="Append a checkpoint.")
    checkpoint_parser.add_argument(
        "--pressure", required=True, choices=["green", "yellow", "orange", "red"]
    )
    checkpoint_parser.add_argument(
        "--pressure-basis", default="estimated", choices=["exact", "estimated"]
    )
    checkpoint_parser.add_argument("--summary", required=True)
    checkpoint_parser.add_argument("--next-action", required=True)
    checkpoint_parser.add_argument("--packet", default=str(DEFAULT_PACKET))
    checkpoint_parser.set_defaults(func=command_checkpoint)

    validate_parser = subparsers.add_parser("validate", help="Validate a packet.")
    validate_parser.add_argument("--packet", default=str(DEFAULT_PACKET))
    validate_parser.set_defaults(func=command_validate)

    inject_parser = subparsers.add_parser("inject", help="Print compact orientation.")
    inject_parser.add_argument("--packet", default=str(DEFAULT_PACKET))
    inject_parser.set_defaults(func=command_inject)

    archive_parser = subparsers.add_parser("archive", help="Archive a packet.")
    archive_parser.add_argument("--packet", default=str(DEFAULT_PACKET))
    archive_parser.add_argument(
        "--archive-dir", default=".agent/handoffs/archive"
    )
    archive_parser.add_argument(
        "--status", default="complete", choices=["complete", "blocked", "abandoned"]
    )
    archive_parser.add_argument("--keep-current", action="store_true")
    archive_parser.add_argument("--force", action="store_true")
    archive_parser.set_defaults(func=command_archive)

    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    try:
        return int(args.func(args))
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("Interrupted.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
