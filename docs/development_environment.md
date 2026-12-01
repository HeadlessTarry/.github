# 💻 Development Environment

## ⚙️ Pre-Requisites

The following must be installed, and available on your CLI `PATH`:

- [Git](https://git-scm.com/) and Bash (Git Bash on Windows)
- [uv](https://docs.astral.sh/uv/), which installs the hook runner
- [Node.js](https://nodejs.org/), which the Markdown hooks run on

## 🚀 Initial Setup

```bash
# cd <repo root or worktree>
./setup_dev_env.sh --skip-checks
```

This installs [prek](https://github.com/j178/prek), a pre-commit-compatible hook runner, at the version pinned in [setup_dev_env.sh](../setup_dev_env.sh), then installs the `pre-commit` and `commit-msg` git hooks. prek builds each upstream hook's own environment the first time it runs. CI runs the same script before [run_checks.sh](../run_checks.sh). Drop `--skip-checks` to also run [run_checks.sh](../run_checks.sh) straight away.

The git hooks are shared by every worktree of a clone; when commits stop running them, run the script again.

## ✏️ Making Changes

Run [run_checks.sh](../run_checks.sh) at any time to check your changes. See [🏃 Running Checks](running-checks.md) for what it runs.

## 🩺 Troubleshooting

**`git commit` fails with `don't commit to branch`:** you are on `main`. Commit from a worktree on a new branch.

**`prek: command not found`:** uv's tool directory is not on your `PATH`. Run `uv tool update-shell` and open a new shell.
