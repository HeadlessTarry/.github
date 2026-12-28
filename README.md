# 🔄 HeadlessTarry Organization Configuration

[![Quality Gate Status](https://sonarcloud.io/api/project_badges/measure?project=HeadlessTarry_.github&metric=alert_status)](https://sonarcloud.io/summary/new_code?id=HeadlessTarry_.github)

## 🧭 About

The shared GitHub configuration for the `HeadlessTarry` organization: reusable workflows that auto-merge Dependabot PRs and refresh `uv` lockfiles, the shared pre-commit hooks, the org rulesets and Actions policy, and the default community health files.

## 🗂️ Layout

| Path | Holds |
| --- | --- |
| [`.github/workflows/auto-merge.yml`](.github/workflows/auto-merge.yml) | The reusable workflow that approves and enables auto-merge for Dependabot PRs, and updates the next one that is behind after each push to `main`. Each org repo runs it from a final `auto-merge` job in its `ci.yml`, after `🚦 Required Checks` succeeds. |
| [`.github/workflows/update-deps.yml`](.github/workflows/update-deps.yml) | The reusable workflow that refreshes `uv.lock` behind the 20-day cooldown and opens or updates one PR for manual review. Each Python repo runs it from a weekly caller workflow. |
| [`.pre-commit-hooks.yaml`](.pre-commit-hooks.yaml), [`src/headlesstarry_hooks/`](src/headlesstarry_hooks/) | The shared pre-commit hooks every org repo pins, and the Markdown link checker behind them |
| [`org-settings/`](org-settings/) | The org rulesets, as JSON payloads |
| [`scripts/apply-org-settings.sh`](scripts/apply-org-settings.sh) | Applies the org rulesets and the Actions SHA-pinning policy |
| [`SECURITY.md`](SECURITY.md), [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) | Default community health files |
| [`LICENSE`](LICENSE) | This repo's MIT licence |

## 📚 Documentation

- [docs/setup-guide.md](docs/setup-guide.md): add the auto-merge workflow to a repo
- [docs/shared-hooks.md](docs/shared-hooks.md): pin the shared pre-commit hooks in a repo
- [docs/org-settings.md](docs/org-settings.md): the org rulesets and Actions policy, and how to apply them
- [docs/development_environment.md](docs/development_environment.md): set up local development
- [docs/running-checks.md](docs/running-checks.md): what each check validates
- [AGENTS.md](AGENTS.md): instructions for coding agents

## 🩺 Default Community Health Files

GitHub serves these files to every `HeadlessTarry` repository that has no copy of its own:

- [`SECURITY.md`](SECURITY.md): report vulnerabilities through GitHub private vulnerability reporting.
- [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md): Contributor Covenant v2.1, with reports sent through GitHub private vulnerability reporting.

A repository that needs a different policy adds its own copy, which replaces the default. [`LICENSE`](LICENSE) is not inherited: each public repository carries its own.

## 🔐 Security

- Callers reference a reusable workflow by **full commit SHA**, not a branch name, so a compromised `main` branch does not reach other repos.
- Dependabot raises PRs to bump that SHA when a workflow changes, and those PRs go through the auto-merge workflow at the old pinned version.
- Every auto-merge caller runs it from `pull_request` and `push`, never `pull_request_target`, which GitHub blocks by default in public repos. The workflow holds an App token that can approve and merge, so it never checks out or runs pull request code. The `auto-merge-never-runs-pr-code` hook enforces this.
- The lockfile refresh workflow pushes and opens PRs with the `headlesstarry-auto-prs` App token, never `GITHUB_TOKEN`, and never approves or auto-merges its own PR.
- The org rulesets require a reviewed pull request and passing checks for every change to `main` (see [docs/org-settings.md](docs/org-settings.md)).
