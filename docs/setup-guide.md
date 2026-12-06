# 📖 Setup Guide: Adding Auto-Merge to a Repository

This guide walks through adding Dependabot auto-merge to a repository in the `HeadlessTarry` organization. To pin the shared pre-commit hooks instead, see [shared-hooks.md](shared-hooks.md). To add the weekly lockfile refresh to a Python repository, see [Adding the lockfile refresh](#-adding-the-lockfile-refresh).

## 📋 Prerequisites

- Repository must be in the `HeadlessTarry` organization
- You must have admin access to the repository
- The repository must have CI checks defined in a GitHub Actions workflow
- The `headlesstarry-auto-prs` GitHub App must be installed on the repository (see [Step 2](#-step-2-install-the-github-app))

## 🧩 Step 1: Add the caller workflow

Create `.github/workflows/auto-merge.yml` in your repository with the following content, replacing `<full-commit-sha>` with the latest commit SHA from this repo:

```yaml
---
name: Auto-Merge

on:  # yamllint disable-line rule:truthy
  pull_request:
    types: [opened, synchronize]

permissions: {}

jobs:
  auto-merge:
    uses: HeadlessTarry/.github/.github/workflows/auto-merge.yml@<full-commit-sha>
    permissions: {}
    secrets:
      AUTO_PRS_PRIVATE_KEY: ${{ secrets.AUTO_PRS_PRIVATE_KEY }}
```

This matches the caller in the "CI" section of the Baseline (`docs/golden-path/baseline.md` in `HeadlessTarry/Token-Effort`). The caller uses `pull_request`, not `pull_request_target`: GitHub blocks `pull_request_target` by default in public repositories, and `pull_request` is the lower-risk trigger.

To find the latest commit SHA, visit [HeadlessTarry/.github](https://github.com/HeadlessTarry/.github) and copy the full commit hash from the latest commit on the `main` branch.

## 🧩 Step 2: Install the GitHub App

The `headlesstarry-auto-prs` GitHub App is required for approving Dependabot PRs and enabling auto-merge. GitHub's built-in `GITHUB_TOKEN` cannot approve PRs on the same repository.

1. Go to **HeadlessTarry org Settings** → **GitHub Apps** → **headlesstarry-auto-prs**
2. Click **Install App**
3. Select the repository (or all repositories)
4. Grant the requested permissions

## 🧩 Step 3: Add repository secrets

Add the following secrets to your repository (**Settings** → **Secrets and variables** → **Actions** → **New repository secret**):

| Secret name | Value |
| --- | --- |
| `AUTO_PRS_PRIVATE_KEY` | The PEM private key for the `headlesstarry-auto-prs` GitHub App |

Add the same secret, with the same value, as a **Dependabot** secret (**Settings** → **Secrets and variables** → **Dependabot** → **New repository secret**). A run that Dependabot triggers reads only Dependabot secrets, so auto-merge needs this copy.

The lockfile refresh also needs the following **variable** (**Settings** → **Secrets and variables** → **Actions** → **Variables** tab → **New repository variable**). Auto-merge does not read it: the reusable workflow carries the client ID inline.

| Variable name | Value |
| --- | --- |
| `AUTO_PRS_CLIENT_ID` | The Client ID of the `headlesstarry-auto-prs` GitHub App (starts with `Iv`) |

> **Note:** In the `HeadlessTarry` org these are configured once, as an org Actions secret, an org Dependabot secret and an org variable, all accessible to every repo, rather than per repo. The reusable workflow resolves them from the calling repository's context.

## 🧩 Step 4: Enable auto-merge in repository settings

1. Go to your repository on GitHub
2. Navigate to **Settings** → **General**
3. Scroll to **Pull Requests**
4. Check **Allow auto-merge**
5. Set the default merge method to **Squash merge**

## 🛡️ Step 5: Rely on the org rulesets

Branch rules are set once, at org level, for every repository. Do not create repository rulesets for them. See [org-settings.md](org-settings.md) for the full configuration and how it is applied.

- **Pull Requests are Mandatory** requires a pull request, with one approval, for changes to the default branch. Its only bypass actors are **OrganizationAdmin** and the `headlesstarry-release-manager` GitHub App.
- **Required Checks** requires `🚦 Required Checks` and `SonarCloud Code Analysis` to pass on an up-to-date branch. Its only bypass actor is `headlesstarry-release-manager`. Your CI must emit a job named `🚦 Required Checks`.

The `headlesstarry-auto-prs` GitHub App is not a bypass actor on either ruleset, and must not be added. Its approval satisfies the review rule like any reviewer's, and GitHub merges the PR once the required checks pass.

Check which rules apply to your repository's default branch:

```bash
gh api repos/HeadlessTarry/<repo>/rules/branches/main --jq '.[] | {type, ruleset_source}'
```

### ⚠️ Do NOT enable "Restrict updates"

If any ruleset enables **Restrict updates**, auto-merge is blocked. The error message is: *"Merging is blocked: Cannot update this protected ref."*

This is because GitHub's auto-merge system uses an internal service to perform the merge, not the GitHub App's identity.

The **Require a pull request before merging** rule is sufficient to prevent direct pushes to `main`.

## 🧩 Step 6: Verify the setup

1. Wait for Dependabot to create a PR (or trigger one manually by updating a dependency)
2. Check that the **Auto-Merge** workflow runs on the PR
3. Verify the PR shows an approval from `headlesstarry-auto-prs[bot]`
4. Verify the PR shows "Auto-merge enabled" with the squash merge strategy
5. Confirm the PR is merged automatically after all required checks pass

## 🔧 Troubleshooting

### "GitHub Actions is not permitted to approve pull requests"

This error means the `GITHUB_TOKEN` is being used for the approval step instead of the GitHub App token. Ensure:

- The reusable workflow references `${{ secrets.AUTO_PRS_PRIVATE_KEY }}` (not `GITHUB_TOKEN`) for the approval step
- The caller workflow passes the secret through: `secrets: AUTO_PRS_PRIVATE_KEY: ${{ secrets.AUTO_PRS_PRIVATE_KEY }}`

### "The 'private-key' input must be set to a non-empty string"

The `AUTO_PRS_PRIVATE_KEY` secret is not accessible to the workflow. For reusable workflows, secrets must be explicitly declared and passed through — they are not inherited automatically. Ensure:

- The reusable workflow declares `secrets: AUTO_PRS_PRIVATE_KEY: required: true` in `workflow_call`
- The caller workflow passes the secret: `secrets: AUTO_PRS_PRIVATE_KEY: ${{ secrets.AUTO_PRS_PRIVATE_KEY }}`
- The secret exists as an **organization secret** or **repository secret** on the consumer repo

### "At least 1 approving review is required by reviewers with write access"

The GitHub App needs both `pull-requests: write` **and** `contents: write` permissions in its GitHub App settings. The `contents: write` permission is required for GitHub to consider the approval as coming from a "reviewer with write access."

The reusable workflow asks for exactly these two permissions when it creates the app token (`permission-pull-requests` and `permission-contents`), so the token never carries any other permission the app is granted.

After updating the app's permissions, you must re-approve the app installation on the repository for the new permissions to take effect.

### "Cannot update this protected ref"

The **Restrict updates** rule is enabled on the ruleset targeting `main`. This rule is incompatible with GitHub's native auto-merge. Disable it — the **Require a pull request before merging** rule is sufficient to prevent direct pushes.

### Auto-merge workflow skipped

The workflow runs only when `dependabot[bot]` both opened the PR and sent the event that triggered the run (`github.event.pull_request.user.login` and `github.event.sender.login`). It skips:

- PRs opened by anyone other than Dependabot
- runs triggered by a push from anyone other than Dependabot, such as a human pushing a fix to a Dependabot PR's branch

That push also dismisses the earlier approval, because the org review ruleset dismisses stale reviews. The PR then needs a human approval before it merges.

### PR not merging even with auto-merge and all checks passing

Verify that:

- The PR shows an approval from `headlesstarry-auto-prs[bot]`
- Your CI emits `🚦 Required Checks`, and it and `SonarCloud Code Analysis` have passed on an up-to-date branch
- **Restrict updates** is not enabled on any ruleset targeting `main`
- **Allow auto-merge** is enabled in repository settings

### New version of the reusable workflow

Dependabot will automatically create a PR to bump the SHA in your caller workflow. That PR will go through the auto-merge system itself, using the old pinned version. Once merged, future PRs will use the new version.

GitHub treats a `pull_request` run that Dependabot triggers like a run from a fork: it gets a read-only `GITHUB_TOKEN` and only Dependabot secrets. So `AUTO_PRS_PRIVATE_KEY` must also be a Dependabot secret (see [Step 3](#-step-3-add-repository-secrets)), and the reusable workflow carries the App's client ID inline instead of reading `vars.AUTO_PRS_CLIENT_ID`.

## 🔒 Adding the lockfile refresh

A Python golden-path repository also calls the reusable `update-deps.yml` workflow. Every Monday it refreshes `uv.lock` behind the 20-day cooldown and opens or updates one pull request from `headlesstarry-auto-prs` for manual review. That pull request is never auto-approved or auto-merged.

1. Complete [Step 2](#-step-2-install-the-github-app) and [Step 3](#-step-3-add-repository-secrets). The refresh uses the same GitHub App, secret and variable as auto-merge.
2. Add the caller, `.github/workflows/update-deps.yml`. Copy it from the `update-deps.yml` block in the Python golden path (`docs/golden-path/python.md` in `HeadlessTarry/Token-Effort`), replacing `<sha>` with the latest commit SHA from this repo, as in [Step 1](#-step-1-add-the-caller-workflow).
3. Run the **Update Dependencies** workflow once by hand (**Actions** → **Update Dependencies** → **Run workflow**). It succeeds with no pull request when `uv.lock` is already fresh.
