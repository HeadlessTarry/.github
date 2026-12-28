# 🏃 Running Checks

Run all project checks to confirm changes are working correctly. CI runs the same script.

## ⚡ Quick Reference

```bash
./run_checks.sh
```

## 🧭 Two Tiers

- **The commit-time hooks are the guard.** They run on every commit and aim at about 3 seconds in total for a typical commit. This is a guideline, not an enforced limit.
- **`run_checks.sh` is everything.** It runs every hook on all files, then the Markdown link check with external URLs, then the tests with a 90% coverage gate. CI runs exactly this script, so any CI failure reproduces locally. SonarQube is the one CI-only check: it runs after `run_checks.sh` passes.

## 🪝 Commit-Time Hooks

Each hook's arguments, file filters and versions live in [.pre-commit-config.yaml](../.pre-commit-config.yaml).

| Hook | Guards |
| --- | --- |
| `end-of-file-fixer`, `trailing-whitespace`, `mixed-line-ending` | File hygiene; these fix files in place |
| `check-merge-conflict`, `check-added-large-files`, `check-case-conflict` | Merge-conflict markers, large files, and names that collide on case-insensitive file systems |
| `check-json` | Every JSON file parses, including the org ruleset payloads |
| `check-markdown-links` | Relative Markdown links. A [shared hook](shared-hooks.md), run here from this repo's own code |
| `ruff-check`, `ruff-format` | Python lint, fixed where safe; formatting, fixed in place |
| `mypy` | Python types, in strict mode |
| `shellcheck`, `shfmt` | Shell script correctness, plus `[[ ]]` and a default `case` branch; formatting, fixed in place |
| `zizmor`, `actionlint` | Insecure patterns and validity in GitHub workflows |
| `markdownlint-cli2` | Markdown structure ([.markdownlint-cli2.yaml](../.markdownlint-cli2.yaml)) |
| `yamllint` | YAML syntax and style ([.yamllint](../.yamllint)) |
| `auto-merge-never-runs-pr-code` | The reusable auto-merge workflow, which holds an App token that can approve and merge, never checks out or fetches code, and never reads the pull request head |

These hooks run at other stages:

| Hook | Stage | Guards |
| --- | --- | --- |
| `no-commit-to-branch` | commit | No commits directly to `main` (skipped by `run_checks.sh`) |
| `commit-msg-format` | commit message | The commit summary line's format. A [shared hook](shared-hooks.md) |
| `check-markdown-links-online` | manual, run by `run_checks.sh` | Relative Markdown links and external URLs. A [shared hook](shared-hooks.md). A link into a private repo returns 404 to it, so name private repo files as plain text instead of linking them |

## 🧪 Tests

`run_checks.sh` ends with `pytest`, which fails below 90% coverage of `src/headlesstarry_hooks/` and writes `coverage.xml` for SonarQube.

- `tests/test_check_markdown_links.py` runs the link checker against a local HTTP stub, never the internet.
- `tests/test_auto_merge_workflow.py` and `tests/test_update_deps_workflow.py` run a reusable workflow's inline script against a fake `gh` or `uv`. The first needs `jq` on `PATH` and is skipped without it.
- `tests/test_shared_hooks.py` runs each shared hook through `prek try-repo`, as a consuming repo would. It builds the hook's Python environment, so it takes about ten seconds.

## ➕ Adding a Hook

Add an upstream hook in its section of [.pre-commit-config.yaml](../.pre-commit-config.yaml), or a repo-only hook in the `# Repo-specific` block. Scope each hook's `files:` filter to the files it reads, and add a row to the tables above. To add or change a shared hook, see [shared-hooks.md](shared-hooks.md).
