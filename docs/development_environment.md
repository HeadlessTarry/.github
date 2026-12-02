# 💻 Development Environment

## ⚙️ Pre-Requisites

The following must be installed, and available on your CLI `PATH`:

- [Git](https://git-scm.com/) and Bash (Git Bash on Windows)
- [uv](https://docs.astral.sh/uv/), which installs Python (the version in [.python-version](../.python-version)) and the locked dependencies
- [Node.js](https://nodejs.org/), which the Markdown lint hook runs on

## 🚀 Initial Setup

```bash
# cd <repo root or worktree>
./setup_dev_env.sh --skip-checks
```

This runs `uv sync --locked --no-build`, which installs the dependencies pinned in [uv.lock](../uv.lock) and this repo's own package (the shared hooks' link checker) into `.venv/`. It then installs the `pre-commit` and `commit-msg` git hooks with `uv run --locked --no-build pre-commit install`. pre-commit builds each upstream hook's own environment the first time it runs. CI runs the same script before [run_checks.sh](../run_checks.sh). Drop `--skip-checks` to also run [run_checks.sh](../run_checks.sh) straight away.

The git hooks are shared by every worktree of a clone; when commits stop running them, run the script again.

## ✏️ Making Changes

Run [run_checks.sh](../run_checks.sh) at any time to check your changes. See [🏃 Running Checks](running-checks.md) for what it runs.

## 🩺 Troubleshooting

**`git commit` fails with `don't commit to branch`:** you are on `main`. Commit from a worktree on a new branch.

**`git commit` fails with `Executable /bin/sh not found`:** the clone still holds git hooks from the prek runner this repo used before, which `pre-commit install` kept as `.git/hooks/*.legacy`. Delete those `.legacy` files.

**`uv sync` fails with `The lockfile at uv.lock needs to be updated`:** `pyproject.toml` changed without a matching lockfile. Run `uv lock` and commit `uv.lock` with the change.
