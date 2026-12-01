# 🏃 Running Checks

Run all project checks to confirm changes are working correctly. CI runs the same script.

## ⚡ Quick Reference

```bash
./run_checks.sh
```

## 🧭 Two Tiers

- **Pre-commit is the commit-time guard.** It runs on every commit and aims at about 3 seconds in total for a typical commit. This is a guideline, not an enforced limit.
- **`run_checks.sh` is everything.** It runs every hook on all files, then the Markdown link check with external URLs. CI runs exactly this script, so any CI failure reproduces locally. SonarQube is the one CI-only check: it runs after `run_checks.sh` passes.

## 🪝 Commit-Time Hooks

Each hook's arguments, file filters and versions live in [.pre-commit-config.yaml](../.pre-commit-config.yaml).

| Hook | Guards |
| --- | --- |
| `end-of-file-fixer`, `trailing-whitespace`, `mixed-line-ending` | File hygiene; these fix files in place |
| `check-merge-conflict`, `check-added-large-files`, `check-case-conflict` | Merge-conflict markers, large files, and names that collide on case-insensitive file systems |
| `check-json` | Every JSON file parses, including the org ruleset payloads |
| `check-markdown-links` | Relative Markdown links resolve; external URLs are skipped ([.markdown-link-check-offline.json](../.markdown-link-check-offline.json)) |
| `shellcheck`, `shfmt` | Shell script correctness, plus `[[ ]]` and a default `case` branch; formatting, fixed in place |
| `zizmor`, `actionlint` | Insecure patterns and validity in GitHub workflows; file-wide suppressions in [.github/zizmor.yml](../.github/zizmor.yml) |
| `markdownlint-cli2` | Markdown structure ([.markdownlint-cli2.yaml](../.markdownlint-cli2.yaml)) |
| `yamllint` | YAML syntax and style ([.yamllint](../.yamllint)) |
| `auto-merge-never-runs-pr-code` | The reusable auto-merge workflow never checks out or fetches code, and never reads the pull request head |

These hooks run at other stages:

| Hook | Stage | Guards |
| --- | --- | --- |
| `no-commit-to-branch` | commit | No commits directly to `main` (skipped by `run_checks.sh`) |
| `commit-msg-format` | commit message | The summary line is `type: Summary`, with `type` one of `feat`, `fix`, `docs` or `chore` |
| `check-markdown-links-online` | manual, run by `run_checks.sh` | External URLs in Markdown also respond. Links into the private Token-Effort repo are skipped, since they return 404 without sign-in ([.markdown-link-check-online.json](../.markdown-link-check-online.json)) |

## ➕ Adding a Hook

Add an upstream hook in its section of [.pre-commit-config.yaml](../.pre-commit-config.yaml), or a repo-only hook in the `# Repo-specific` block. Scope each hook's `files:` filter to the files it reads, and add a row to the tables above.
