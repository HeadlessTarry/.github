# 🏢 HeadlessTarry/.github

This repo holds the `HeadlessTarry` org's shared GitHub configuration. It contains the reusable Dependabot auto-merge workflow, the org rulesets and the script that applies them, and the default community health files. Terms are defined in [GLOSSARY.md](GLOSSARY.md); review rules live in [CODING_STANDARDS.md](CODING_STANDARDS.md).

The cross-repo conventions (issues, labels, commits, worktrees, pull requests) are in the Home repo's [AGENTS.md](https://github.com/HeadlessTarry/Token-Effort/blob/main/AGENTS.md).

## 🧭 Overview

- **`.github/workflows/auto-merge.yml`**: the reusable workflow that approves and auto-merges Dependabot PRs. Every org repo calls it from a `pull_request_target` trigger. Each caller suppresses zizmor's `dangerous-triggers` finding on the condition that this workflow never checks out or runs pull request code. The `auto-merge-never-runs-pr-code` hook keeps that true, so keep any change to this workflow within that rule.
- **`org-settings/`** and **`scripts/apply-org-settings.sh`**: the org rulesets and the Actions SHA-pinning policy. See [docs/org-settings.md](docs/org-settings.md).
- **`SECURITY.md`**, **`CODE_OF_CONDUCT.md`**: defaults that GitHub serves to every org repo that has no copy of its own.

The repo follows the Baseline with no golden path (see [.golden-path.yml](.golden-path.yml)). It differs from the Baseline in these ways:

- **Hook runner**: the Baseline names no runner for a repo with no golden path. This repo uses a standalone [prek](https://github.com/j178/prek), installed with `uv tool install`.
- **No coverage**: the repo holds no unit-testable code, so CI uploads no coverage report and has no coverage floor. SonarQube Cloud still scans it, because the org checks ruleset requires `SonarCloud Code Analysis`.
- **Stand-in hooks**: `commit-msg-format` is a repo-local hook, and the Markdown link checks use `markdown-link-check` with `.markdown-link-check-offline.json` and `.markdown-link-check-online.json`. HeadlessTarry/.github#2 replaces them with the shared hooks from this repo.
- **Caller name**: this repo's own caller is `.github/workflows/dependabot-auto-merge.yml`, because the reusable workflow already uses the Baseline's `auto-merge.yml` name.
- **zizmor config**: `.github/zizmor.yml` suppresses the pre-existing `github-app` finding on the reusable workflow, since an inline ignore cannot share a line with the `# vX.Y.Z` pin comment.
- **prek pin**: Dependabot does not track the prek version pinned in `setup_dev_env.sh`. Bump it by hand.

## 🚦 Gate

**Before making changes:** run `./setup_dev_env.sh --skip-checks` in your worktree.

**Before committing:** run `./run_checks.sh` and fix all failures. CI runs the same script.

## 📚 Documentation

- **[docs/development_environment.md](docs/development_environment.md)**: when setting up or troubleshooting local dev
- **[docs/running-checks.md](docs/running-checks.md)**: when a check fails, or when adding or changing a hook or check
- **[docs/agents/domain.md](docs/agents/domain.md)**: when naming a domain concept or recording a decision
- **[docs/setup-guide.md](docs/setup-guide.md)**: when adding the auto-merge workflow to a repo
- **[docs/org-settings.md](docs/org-settings.md)**: when changing the org rulesets or the Actions policy
- **[CODING_STANDARDS.md](CODING_STANDARDS.md)**: when writing agent-facing docs, any doc, or config and permissions
