"""The lockfile refresh step of `update-deps.yml`, run as the workflow runs it, against a fake `uv`.

The reusable workflow runs in a caller's checkout, so its logic is inline in the YAML.
These tests extract the "Upgrade dependencies behind the cooldown" step, run it with bash in a throwaway folder, and put a fake `uv` first on PATH.
The fake `uv lock` fails the way the real one does when a package that something requires has no version older than the cutoff.
It succeeds only when the call exempts that package with `--exclude-newer-package <name>=false`.
"""

import os
import shutil
import subprocess
import sys
import textwrap
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "update-deps.yml"
STEP_NAME = "Upgrade dependencies behind the cooldown"
COOLDOWN_DAYS = 20

# Answers `uv run ... python -` with the test's own interpreter, logs every `uv lock`, and fails a cutoff lock that does not exempt each package in STUB_NEEDS_EXEMPTION.
FAKE_UV = """#!/usr/bin/env bash
if [[ "$1" == "run" ]]; then
  while [[ "$1" != "python" ]]; do shift; done
  shift
  exec "$STUB_PYTHON" "$@"
fi
echo "$*" >> "$STUB_LOG"
if [[ "$*" == *--exclude-newer\\ * ]]; then
  for name in ${STUB_NEEDS_EXEMPTION//,/ }; do
    if [[ "$*" != *"--exclude-newer-package $name=false"* ]]; then
      echo "error: No solution found: only $name versions older than the cutoff are available" >&2
      exit 1
    fi
  done
fi
"""

# The `bash` first on PATH, not the one Windows finds first (the WSL stub in System32).
BASH = shutil.which("bash")

pytestmark = pytest.mark.skipif(BASH is None, reason="the workflow step runs under bash")


def step_script() -> str:
    """The step's `run:` block, as the runner would hand it to bash."""
    lines = WORKFLOW.read_text(encoding="utf-8").splitlines()
    name_line = next(i for i, line in enumerate(lines) if "- name:" in line and STEP_NAME in line)
    run_line = next(i for i in range(name_line, len(lines)) if lines[i].strip() == "run: |")
    run_indent = len(lines[run_line]) - len(lines[run_line].lstrip())
    body: list[str] = []
    for line in lines[run_line + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) <= run_indent:
            break
        body.append(line)
    return textwrap.dedent("\n".join(body))


def stamp(days_ago: float) -> str:
    return (datetime.now(UTC) - timedelta(days=days_ago)).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def package(name: str, *upload_days_ago: float) -> str:
    """A `uv.lock` package entry whose first file is the sdist and whose others are wheels."""
    files = [f'{{ url = "https://files.example/{name}-{i}", hash = "sha256:00", size = 1, upload-time = "{stamp(days)}" }}' for i, days in enumerate(upload_days_ago)]
    return f'[[package]]\nname = "{name}"\nversion = "1.0.0"\nsource = {{ registry = "https://pypi.org/simple" }}\nsdist = {files[0]}\nwheels = [{", ".join(files[1:])}]\n'


def upgrades(lock_call: str, name: str) -> bool:
    """Whether a `uv lock` call asks to upgrade `name`, one package at a time or all at once."""
    return f"--upgrade-package {name}" in lock_call or "--upgrade" in lock_call.split()


def run_step(tmp_path: Path, packages: list[str], needs_exemption: list[str]) -> tuple[subprocess.CompletedProcess[str], list[str]]:
    """Runs the step on a lockfile of `packages`; returns the process and the arguments of each `uv lock` call."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake_uv = bin_dir / "uv"
    fake_uv.write_text(FAKE_UV, encoding="utf-8", newline="\n")
    fake_uv.chmod(0o755)
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "uv.lock").write_text("version = 1\n\n" + "\n".join(packages), encoding="utf-8", newline="\n")
    log = tmp_path / "uv.log"
    log.touch()
    env = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "COOLDOWN_DAYS": str(COOLDOWN_DAYS),
        "RUNNER_TEMP": str(tmp_path),
        "STUB_PYTHON": sys.executable,
        "STUB_LOG": str(log),
        "STUB_NEEDS_EXEMPTION": ",".join(needs_exemption),
    }
    result = subprocess.run([BASH or "bash", "-e", "-c", step_script()], cwd=workspace, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
    return result, log.read_text(encoding="utf-8").splitlines()


def test_holds_a_package_locked_past_the_cutoff_that_a_requirement_needs(tmp_path: Path) -> None:
    """The failure in HeadlessTarry/.github#23: `prek>=0.6.1` was locked at a version newer than the cutoff, and the first lock had no solution."""
    result, locks = run_step(tmp_path, [package("prek", 7, 7), package("old", 90, 90)], needs_exemption=["prek"])

    assert result.returncode == 0, result.stderr
    assert "--exclude-newer-package prek=false" in locks[0]
    assert "--exclude-newer-package old=false" not in locks[0]
    assert upgrades(locks[0], "old")
    assert not upgrades(locks[0], "prek")


def test_upgrades_every_package_when_none_is_locked_past_the_cutoff(tmp_path: Path) -> None:
    result, locks = run_step(tmp_path, [package("old", 90, 90), package("older", 60, 60)], needs_exemption=[])

    assert result.returncode == 0, result.stderr
    assert "--exclude-newer-package" not in locks[0]
    assert upgrades(locks[0], "old")
    assert upgrades(locks[0], "older")


def test_does_not_hold_a_package_with_a_file_uploaded_before_the_cutoff(tmp_path: Path) -> None:
    """A release with one file inside the cutoff still locks, so it is not held."""
    result, locks = run_step(tmp_path, [package("mixed", 90, 3)], needs_exemption=[])

    assert result.returncode == 0, result.stderr
    assert "--exclude-newer-package" not in locks[0]


def test_ends_with_a_plain_lock_that_drops_the_cutoff(tmp_path: Path) -> None:
    result, locks = run_step(tmp_path, [package("prek", 7, 7)], needs_exemption=["prek"])

    assert result.returncode == 0, result.stderr
    assert locks[-1] == "lock"
