from __future__ import annotations

import subprocess
import sys
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = (
    REPO_ROOT
    / "skills"
    / "workflows"
    / "context-budget-handoff"
    / "scripts"
    / "handoff.py"
)


def run_helper(*args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )


def test_init_validate_and_inject_packet(tmp_path: Path) -> None:
    packet = tmp_path / ".agent" / "handoffs" / "current.md"

    initialized = run_helper(
        "init",
        "--task",
        "Verify continuity",
        "--objective",
        "Preserve grounded task state",
        "--next-action",
        "Inspect the repository status",
        "--packet",
        str(packet),
        cwd=tmp_path,
    )
    assert initialized.returncode == 0, initialized.stderr
    assert packet.exists()

    validated = run_helper("validate", "--packet", str(packet), cwd=tmp_path)
    assert validated.returncode == 0, validated.stdout + validated.stderr
    assert "Validation passed" in validated.stdout

    injected = run_helper("inject", "--packet", str(packet), cwd=tmp_path)
    assert injected.returncode == 0
    assert "CONTEXT HANDOFF ORIENTATION" in injected.stdout
    assert "Preserve grounded task state" in injected.stdout


def test_assess_uses_expected_pressure_bands(tmp_path: Path) -> None:
    result = run_helper(
        "assess", "--used", "75", "--limit", "100", cwd=tmp_path
    )
    assert result.returncode == 0
    assert "Pressure: orange" in result.stdout
    assert "(75.0%)" in result.stdout


def test_validate_rejects_secret_like_values(tmp_path: Path) -> None:
    packet = tmp_path / "current.md"
    initialized = run_helper(
        "init",
        "--task",
        "Secret scan",
        "--objective",
        "Reject credential material",
        "--next-action",
        "Run packet validation",
        "--packet",
        str(packet),
        cwd=tmp_path,
    )
    assert initialized.returncode == 0
    packet.write_text(
        packet.read_text(encoding="utf-8")
        + "\naccess_token = secret-value-that-must-not-pass\n",
        encoding="utf-8",
    )

    validated = run_helper("validate", "--packet", str(packet), cwd=tmp_path)
    assert validated.returncode == 1
    assert "Possible secret detected" in validated.stdout
