# 🏢 HeadlessTarry/.github

This repo holds the `HeadlessTarry` org's shared GitHub configuration. It contains the reusable Dependabot auto-merge and lockfile refresh workflows, the shared pre-commit hooks, the org rulesets and the script that applies them, and the default community health files. Terms are defined in [GLOSSARY.md](GLOSSARY.md); review rules live in [CODING_STANDARDS.md](CODING_STANDARDS.md).

The cross-repo conventions (issues, labels, commits, worktrees, pull requests) are in the Home repo's `AGENTS.md` (`HeadlessTarry/Token-Effort`).

## 🧭 Overview

- **`.github/workflows/auto-merge.yml`**: the reusable workflow that approves and auto-merges Dependabot PRs and, on a push to `main`, updates the next one that is behind. Every org repo calls it from a final job in its `ci.yml` that runs only after `🚦 Required Checks` succeeds, on the `pull_request` and `push` triggers, never `pull_request_target`. A run that Dependabot triggers reads only Dependabot secrets, so `AUTO_PRS_PRIVATE_KEY` is also an org Dependabot secret. The App's client ID is inline in both reusable workflows, never in `vars`. The workflow never checks out or runs pull request code. The `auto-merge-never-runs-pr-code` hook keeps that true, so keep any change to this workflow within that rule.
- **`.github/workflows/update-deps.yml`**: the reusable workflow that refreshes `uv.lock` behind the 20-day cooldown and opens or updates one pull request for manual review. Every Python golden-path repo calls it from a scheduled caller. It is generic: keep anything specific to one repo out of it.
- **`.pre-commit-hooks.yaml`** and **`src/headlesstarry_hooks/`**: the shared hooks (`commit-msg-format`, `check-markdown-links`, `check-markdown-links-online`) that every org repo pins by commit SHA, and the Markdown link checker behind them. This repo runs the same hooks from its own code; before changing one, read [docs/shared-hooks.md](docs/shared-hooks.md).
- **`org-settings/`** and **`scripts/apply-org-settings.sh`**: the org rulesets and the Actions SHA-pinning policy. See [docs/org-settings.md](docs/org-settings.md).
- **`SECURITY.md`**, **`CODE_OF_CONDUCT.md`**: defaults that GitHub serves to every org repo that has no copy of its own.

The repo follows the Baseline and the Python golden path (see [.golden-path.yml](.golden-path.yml)). It differs from them in these ways:

- **Caller names**: the reusable workflows already use the golden paths' caller names, so this repo's own lockfile refresh caller is `.github/workflows/refresh-lockfile.yml` (for the Python golden path's `update-deps.yml`). Its auto-merge caller is the `auto-merge` job in `ci.yml`.

## 🚦 Gate

**Before making changes:** run `./setup_dev_env.sh --skip-checks` in your worktree.

**Before committing:** run `./run_checks.sh` and fix all failures. CI runs the same script.

## 📚 Documentation

- **[docs/development_environment.md](docs/development_environment.md)**: when setting up or troubleshooting local dev
- **[docs/running-checks.md](docs/running-checks.md)**: when a check fails, or when adding or changing a hook or check
- **[docs/agents/domain.md](docs/agents/domain.md)**: when naming a domain concept or recording a decision
- **[docs/setup-guide.md](docs/setup-guide.md)**: when adding the auto-merge workflow to a repo
- **[docs/shared-hooks.md](docs/shared-hooks.md)**: when changing a shared hook, or pinning the shared hooks in a repo
- **[docs/org-settings.md](docs/org-settings.md)**: when changing the org rulesets or the Actions policy
- **[CODING_STANDARDS.md](CODING_STANDARDS.md)**: when writing agent-facing docs, any doc, or config and permissions
