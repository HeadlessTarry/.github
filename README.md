# 🔄 HeadlessTarry Organization Configuration

This repository contains organization-wide GitHub Actions reusable workflows for the `HeadlessTarry` organization.

## Reusable Workflows

### Auto-Merge

`.github/workflows/auto-merge.yml` — Automatically approves and enables auto-merge for Dependabot pull requests. Consumer repos call this workflow via a per-repo stub.

See [docs/setup-guide.md](docs/setup-guide.md) for instructions on adding this workflow to a new repository.

## 🏛️ Org Rulesets and Actions Policy

`org-settings/` holds the org-level rulesets, and `scripts/apply-org-settings.sh` applies them along with the Actions SHA-pinning policy. See [docs/org-settings.md](docs/org-settings.md).

## 🩺 Default Community Health Files

GitHub serves these files to every `HeadlessTarry` repository that has no copy of its own:

- [`SECURITY.md`](SECURITY.md): report vulnerabilities through GitHub private vulnerability reporting.
- [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md): Contributor Covenant v2.1, with reports sent through GitHub private vulnerability reporting.

A repository that needs a different policy adds its own copy, which replaces the default. [`LICENSE`](LICENSE) is not inherited: each public repository carries its own.

## Security

- Stubs reference this workflow by **full commit SHA**, not a branch name. A compromised `main` branch does not propagate to consumer repos.
- Dependabot automatically PRs SHA bumps when the workflow is updated, and those PRs flow through the auto-merge system itself (using the old pinned version).
- The roster repo has strict branch protection (required reviews + CI on `main`).
