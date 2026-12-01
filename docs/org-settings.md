# 🏛️ Org Rulesets and Actions Policy

The `HeadlessTarry` org enforces branch rules and the Actions SHA-pinning policy once, at org level, for every repo. The payloads live in `org-settings/`, and `scripts/apply-org-settings.sh` applies them.

## 📋 What is configured

| Setting | Scope | Rules | Bypass |
| --- | --- | --- | --- |
| **Pull Requests are Mandatory** ruleset | Default branch of every repo | Pull request required: 1 approval, squash merge only, stale reviews dismissed, threads resolved | `OrganizationAdmin` (always), `headlesstarry-release-manager` (exempt) |
| **Required Checks** ruleset | Default branch of every repo | `🚦 Required Checks` (from GitHub Actions) and `SonarCloud Code Analysis` (from SonarQube Cloud) must pass, on a branch that is up to date | `headlesstarry-release-manager` (always) only |
| Actions permissions | Every repo | `sha_pinning_required: true`: actions and reusable workflows must be referenced by full commit SHA | None |

These match the Token-Effort Baseline's [Org-level settings](https://github.com/HeadlessTarry/Token-Effort/blob/main/docs/golden-path/baseline.md#-org-level-settings-set-once), with one deliberate difference: the review ruleset also sets `require_extra_approval_for_unattributed_changes: true` and `required_reviewers: []`, which the live ruleset already has, so updating it does not silently change them.

There is no merge queue rule. The Team plan offers no merge queue for private repos.

The IDs in the payloads:

| ID | Actor |
| --- | --- |
| `3282290` | `headlesstarry-release-manager` GitHub App |
| `15368` | GitHub Actions app, the source of `🚦 Required Checks` |
| `12526` | `sonarqubecloud` app, the source of `SonarCloud Code Analysis` |

## ⚠️ Disabling the checks ruleset until repos are retrofitted

The checks ruleset is `active` in its payload, because that is the intended state. While it is active it blocks every merge into a repo whose CI does not emit `🚦 Required Checks`, and org admins cannot bypass it. Until every repo emits that check, disable it by hand straight after the script creates it, and enable it again once they all do. Org rulesets on the Team plan cannot use `evaluate` mode.

```bash
gh api orgs/HeadlessTarry/rulesets --jq '.[] | select(.name == "Required Checks") | .id'
gh api -X PUT orgs/HeadlessTarry/rulesets/<id> -f enforcement=disabled   # or active, to enable it
```

## 🚀 Applying

The maintainer runs this, because it needs a token with the `admin:org` scope. `--dry-run` needs it too, because it still reads the org's current rulesets and Actions policy:

```bash
gh auth refresh -h github.com -s admin:org
./scripts/apply-org-settings.sh --dry-run   # print what would be sent
./scripts/apply-org-settings.sh
```

The script is safe to rerun. It updates a ruleset that already has the same name rather than creating a second one. An existing ruleset keeps its live enforcement, so a checks ruleset disabled by hand stays disabled.

## 🔧 The exact `gh api` commands

The script runs these commands. Run them by hand if you need to.

List the org rulesets, to find an existing ruleset's ID:

```bash
gh api --paginate orgs/HeadlessTarry/rulesets
```

Create a ruleset, or update one by ID:

```bash
gh api -X POST orgs/HeadlessTarry/rulesets --input org-settings/review-ruleset.json
gh api -X POST orgs/HeadlessTarry/rulesets --input org-settings/checks-ruleset.json
gh api -X PUT orgs/HeadlessTarry/rulesets/<ruleset-id> --input org-settings/review-ruleset.json
```

Require SHA pinning. The PUT requires `enabled_repositories`, so read the current policy first and send its `enabled_repositories` and `allowed_actions` back unchanged:

```bash
gh api orgs/HeadlessTarry/actions/permissions
gh api -X PUT orgs/HeadlessTarry/actions/permissions \
  -f enabled_repositories=<current value> \
  -f allowed_actions=<current value> \
  -F sha_pinning_required=true
```

## ✅ Verifying

```bash
gh api orgs/HeadlessTarry/rulesets --jq '.[] | {id, name, enforcement}'
gh api orgs/HeadlessTarry/actions/permissions --jq .sha_pinning_required
gh api repos/HeadlessTarry/<repo>/rules/branches/main --jq '.[] | {type, ruleset_source}'
```

The last command needs no `admin:org` scope, and shows the rules that apply to one repo's default branch.

## 🧹 Per-repo rulesets

Once these exist, each repo's own rulesets that duplicate them (such as a repo-level "Required Status Checks" ruleset) should be deleted. That happens in each repo's retrofit, not here.
