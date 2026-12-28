"""The branch update step of `auto-merge.yml`, run as the workflow runs it, against a fake `gh`.

The fake `gh` holds a list of pull requests, applies the step's own `--jq` filters with the real `jq`, and logs each branch it is asked to update.
"""

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tests.workflow_steps import BASH, step_script

STEP_NAME = "Update the next Dependabot PR that is behind"

FAKE_GH = """#!/usr/bin/env bash
set -euo pipefail
command="$1 $2"
filter=.
expected_head_sha=
for ((i = 1; i <= $#; i++)); do
  next=$((i + 1))
  case "${!i}" in
  --jq) filter="${!next}" ;;
  expected_head_sha=*) expected_head_sha="${!i#*=}" ;;
  *) ;;
  esac
done
case "$*" in
"pr list "*"--author app/dependabot"*) jq -r "$filter" "$STUB_PRS" | tr -d '\\r' ;;
"api repos/org/repo/compare/main..."*)
  sha="${2##*...}"
  jq -r --arg sha "$sha" '.[] | select(.headRefOid == $sha) | {behind_by}' "$STUB_PRS" | jq -r "$filter" | tr -d '\\r'
  ;;
"api "*"-X PUT"*"/update-branch"*)
  number="$(grep -oE 'pulls/[0-9]+' <<<"$*" | cut -d/ -f2)"
  error="$(jq -r --argjson n "$number" --arg sha "$expected_head_sha" '.[] | select(.number == $n and .headRefOid == $sha) | .error' "$STUB_PRS" | tr -d '\\r')"
  if [[ -n "$error" ]]; then
    echo "gh: $error" >&2
    exit 1
  fi
  echo "$number" >> "$STUB_LOG"
  ;;
*)
  echo "unexpected gh call: $*" >&2
  exit 2
  ;;
esac
"""

CONFLICT = "merge conflict between base and head (HTTP 422)"
MOVED = "expected head sha didn't match current head ref. (HTTP 422)"
REFUSED = "refusing to allow a GitHub App to create or update workflow without `workflows` permission (HTTP 403)"

pytestmark = pytest.mark.skipif(BASH is None or shutil.which("jq") is None, reason="the workflow step runs under bash, and its fake gh needs jq")


def pull(number: int, *, behind_by: int = 1, auto_merge: bool = True, error: str = "") -> dict[str, Any]:
    """An open Dependabot PR. A higher number was updated more recently."""
    return {
        "number": number,
        "headRefOid": f"sha{number}",
        "updatedAt": f"2026-12-28T07:00:{number:02}Z",
        "autoMergeRequest": {"mergeMethod": "SQUASH"} if auto_merge else None,
        "behind_by": behind_by,
        "error": error,
    }


def run_step(tmp_path: Path, pulls: list[dict[str, Any]]) -> tuple[subprocess.CompletedProcess[str], list[int]]:
    """Runs the step against `pulls`; returns the process and the PRs whose branch it updated."""
    fake_gh = tmp_path / "gh"
    fake_gh.write_text(FAKE_GH, encoding="utf-8", newline="\n")
    fake_gh.chmod(0o755)
    prs = tmp_path / "prs.json"
    prs.write_text(json.dumps(pulls), encoding="utf-8")
    log = tmp_path / "updated.log"
    log.touch()
    env = {
        **os.environ,
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "REPO": "org/repo",
        "BASE": "main",
        "STUB_PRS": str(prs),
        "STUB_LOG": str(log),
    }
    script = step_script("auto-merge.yml", STEP_NAME)
    result = subprocess.run([BASH or "bash", "-e", "-c", script], cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8", check=False)
    return result, [int(line) for line in log.read_text(encoding="utf-8").split()]


def test_updates_only_the_least_recently_updated_pr_that_is_behind(tmp_path: Path) -> None:
    """One at a time: its merge pushes to the default branch, which starts the next update."""
    result, updated = run_step(tmp_path, [pull(48), pull(45), pull(46)])

    assert result.returncode == 0, result.stderr
    assert updated == [45]


def test_skips_a_pr_that_is_up_to_date_or_has_no_auto_merge(tmp_path: Path) -> None:
    result, updated = run_step(tmp_path, [pull(1, behind_by=0), pull(2, auto_merge=False), pull(3)])

    assert result.returncode == 0, result.stderr
    assert updated == [3]


def test_succeeds_when_no_pr_needs_an_update(tmp_path: Path) -> None:
    result, updated = run_step(tmp_path, [])

    assert result.returncode == 0, result.stderr
    assert updated == []


@pytest.mark.parametrize("error", [CONFLICT, MOVED])
def test_moves_on_from_a_pr_that_dependabot_is_due_to_rebase(tmp_path: Path, error: str) -> None:
    result, updated = run_step(tmp_path, [pull(1, error=error), pull(2)])

    assert result.returncode == 0, result.stderr
    assert updated == [2]


def test_fails_when_github_refuses_an_update(tmp_path: Path) -> None:
    """A refusal would otherwise leave the PRs stuck without a sign. The other PRs still get their chance."""
    result, updated = run_step(tmp_path, [pull(1, error=REFUSED), pull(2)])

    assert result.returncode == 1
    assert REFUSED in result.stdout
    assert updated == [2]
