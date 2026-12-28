"""Runs a workflow step's inline script in a test, as the runner would.

The reusable workflows run in a caller's repo, so their logic is inline in the YAML.
"""

import shutil
import textwrap
from pathlib import Path

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"

# The `bash` first on PATH, not the one Windows finds first (the WSL stub in System32).
BASH = shutil.which("bash")


def step_script(workflow: str, step_name: str) -> str:
    """The step's `run:` block, as the runner would hand it to bash."""
    lines = (WORKFLOWS / workflow).read_text(encoding="utf-8").splitlines()
    name_line = next(i for i, line in enumerate(lines) if "- name:" in line and step_name in line)
    run_line = next(i for i in range(name_line, len(lines)) if lines[i].strip() == "run: |")
    run_indent = len(lines[run_line]) - len(lines[run_line].lstrip())
    body: list[str] = []
    for line in lines[run_line + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) <= run_indent:
            break
        body.append(line)
    return textwrap.dedent("\n".join(body))
