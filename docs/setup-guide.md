# 📖 Setup Guide: Adding Auto-Merge to a Repository

This guide walks through adding Dependabot auto-merge to a repository in the `HeadlessTarry` organization. To pin the shared pre-commit hooks instead, see [shared-hooks.md](shared-hooks.md). To add the weekly lockfile refresh to a Python repository, see [Adding the lockfile refresh](#-adding-the-lockfile-refresh).

## 📋 Prerequisites

- Repository must be in the `HeadlessTarry` organization
- You must have admin access to the repository
- The repository must have CI checks defined in a GitHub Actions workflow
- The `headlesstarry-auto-prs` GitHub App must be installed on the repository (see [Step 2](#-step-2-install-the-github-app))

## 🧩 Step 1: Add the caller job

Add a final `auto-merge` job to your repository's `.github/workflows/ci.yml`, after the `required-checks` job that emits `🚦 Required Checks`. Replace `<full-commit-sha>` with the latest commit SHA from this repo:

```yaml
  auto-merge:
    name: 🔄 Auto-Merge
    needs: [required-checks]
    # Without this, a job skipped by its own `if:` would also skip this one,
    # although the gate passes.
    if: ${{ !cancelled() && needs.required-checks.result == 'success' }}
    permissions: {}
    uses: HeadlessTarry/.github/.github/workflows/auto-merge.yml@<full-commit-sha>
    secrets:
      AUTO_PRS_PRIVATE_KEY: ${{ secrets.AUTO_PRS_PRIVATE_KEY }}
```

This matches the caller in the "CI" section of the Baseline (`docs/golden-path/baseline.md` in `HeadlessTarry/Token-Effort`). The job runs inside the `pull_request` run of `ci.yml`, not `pull_request_target`: GitHub blocks `pull_request_target` by default in public repositories, and `pull_request` is the lower-risk trigger. It starts only after `🚦 Required Checks` succeeds, so a pull request with failing or cancelled checks is never approved or auto-merged. On a push to `main` it updates the next Dependabot PR that is behind instead (see [How open PRs stay up to date](#-how-open-prs-stay-up-to-date)), so `ci.yml` must also run on pushes to `main`.

If `ci.yml` has a SonarQube scan job, make `🚦 Required Checks` cover Sonar's verdict: give the job `timeout-minutes: 5` and pass `-Dsonar.qualitygate.wait=${{ github.event_name == 'pull_request' }}` as the scan action's `args`. If the verdict arrives after the cap, use **Re-run failed jobs**.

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

No variable is needed. The reusable workflows carry the App's client ID inline, because it is a public identifier.

> **Note:** In the `HeadlessTarry` org the key is configured once, as an org Actions secret and an org Dependabot secret, both accessible to every repo, rather than per repo. The reusable workflow resolves it from the calling repository's context.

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
2. Wait for `🚦 Required Checks` to finish. The **Auto-Merge** job runs only after it succeeds
3. Verify the PR shows an approval from `headlesstarry-auto-prs[bot]`
4. Verify the PR is either merged already or shows "Auto-merge enabled" with the squash merge strategy. When the PR is already mergeable, `gh pr merge --auto` merges it immediately without enabling auto-merge, so both outcomes are correct
5. If the PR shows "Auto-merge enabled", confirm it is merged automatically after all required checks pass

## 🔁 How open PRs stay up to date

The **Required Checks** ruleset needs an up-to-date branch, but GitHub's auto-merge never updates one, and Dependabot rebases a PR by itself only when it conflicts. So after every push to `main` with green checks, the **Update Next PR** job merges `main` into one Dependabot PR: the least recently updated one that has auto-merge enabled and is behind. CI runs again, the PR merges, and that merge is the push that updates the next PR.

- The earlier approval still counts, because the update does not change the PR's diff.
- A PR that conflicts with `main` is skipped, because Dependabot rebases it.
- If the updated PR's checks fail, the queue waits for the next push to `main`, which updates a different PR.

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

### Auto-merge job skipped

The `auto-merge` job runs only after `🚦 Required Checks` succeeds, so it is skipped when that job failed or was cancelled. The reusable workflow also skips the job when `dependabot[bot]` did not open the PR (`github.event.pull_request.user.login`), which covers human PRs. On a push to `main` only the **Update Next PR** job runs.

When a human pushes a fix to a Dependabot PR's branch, green CI still enables auto-merge, but the bot does not approve. The step runs only when `dependabot[bot]` sent the event (`github.event.sender.login`). That push also dismisses the earlier approval, because the org review ruleset dismisses stale reviews, so the PR needs a human approval before it merges.

A failed approval fails the job.

### PR not merging even with auto-merge and all checks passing

Verify that:

- The PR shows an approval from `headlesstarry-auto-prs[bot]`
- Your CI emits `🚦 Required Checks`, and it and `SonarCloud Code Analysis` have passed on an up-to-date branch
- The last CI run on `main` passed, and its **Update Next PR** job did not report that GitHub refused the update. To restart a stalled queue, click **Update branch** on one PR
- **Restrict updates** is not enabled on any ruleset targeting `main`
- **Allow auto-merge** is enabled in repository settings

### New version of the reusable workflow

Dependabot will automatically create a PR to bump the SHA in your caller workflow. That PR will go through the auto-merge system itself, using the old pinned version. Once merged, future PRs will use the new version.

GitHub treats a `pull_request` run that Dependabot triggers like a run from a fork: it gets a read-only `GITHUB_TOKEN` and only Dependabot secrets. So `AUTO_PRS_PRIVATE_KEY` must also be a Dependabot secret (see [Step 3](#-step-3-add-repository-secrets)). `vars.*` is not documented as readable in such a run, so the reusable workflows carry the App's client ID inline instead of in a variable.

## 🔒 Adding the lockfile refresh

A Python golden-path repository also calls the reusable `update-deps.yml` workflow. Every Monday it refreshes `uv.lock` behind the 20-day cooldown and opens or updates one pull request from `headlesstarry-auto-prs` for manual review. That pull request is never auto-approved or auto-merged.

1. Complete [Step 2](#-step-2-install-the-github-app) and [Step 3](#-step-3-add-repository-secrets). The refresh uses the same GitHub App and Actions secret as auto-merge.
2. Add the caller, `.github/workflows/update-deps.yml`. Copy it from the `update-deps.yml` block in the Python golden path (`docs/golden-path/python.md` in `HeadlessTarry/Token-Effort`), replacing `<sha>` with the latest commit SHA from this repo, as in [Step 1](#-step-1-add-the-caller-job).
3. Run the **Update Dependencies** workflow once by hand (**Actions** → **Update Dependencies** → **Run workflow**). It succeeds with no pull request when `uv.lock` is already fresh.
