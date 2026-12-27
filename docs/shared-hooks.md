# 🪝 Shared Hooks

This repo publishes the pre-commit hooks that every `HeadlessTarry` repo runs, in [.pre-commit-hooks.yaml](../.pre-commit-hooks.yaml):

| Hook | Stage | Checks |
| --- | --- | --- |
| `commit-msg-format` | commit message | The summary line is `type: Summary`, with `type` one of `feat`, `fix`, `docs` or `chore`. A scope, as in `feat(x): ...`, fails |
| `check-markdown-links` | commit | Every relative link in a Markdown file resolves on disk. Links inside code fences, pure `#anchor` links and any link with a URI scheme (`https:`, `mailto:`) are skipped |
| `check-markdown-links-online` | manual | The same check, plus every external `http(s)` URL responds. Each URL is fetched once, with one retry, and the last attempt decides the result. A 403 or 429 means that the site refused the request: it is printed as `unverified link` with the status and never fails. Any other HTTP error, a timeout or a connection failure is printed as `dead link` with the reason, and fails. A `github.com/HeadlessTarry/...` URL is not fetched: it is printed as `skipped link` and never fails, because GitHub answers 404 to an anonymous request for a private repo and only a token could check it |

The link checker is the `check-markdown-links` console script from this repo's `headlesstarry-hooks` package, in [src/headlesstarry_hooks/](../src/headlesstarry_hooks/). It needs Python 3.14 or later; prek refuses to install it on an older interpreter.

## 📌 Pinning the hooks in a repo

Add this block to the repo's `.pre-commit-config.yaml`, replacing `<full-commit-sha>` with the latest commit SHA on this repo's `main` branch. The hooks take no extra arguments.

```yaml
  # Shared HeadlessTarry hooks: commit message format and Markdown links
  - repo: https://github.com/HeadlessTarry/.github
    rev: <full-commit-sha>
    hooks:
      - id: commit-msg-format
      - id: check-markdown-links
      - id: check-markdown-links-online
```

`commit-msg-format` runs only when the `commit-msg` git hook is installed, so the config also needs:

```yaml
default_install_hook_types: [pre-commit, commit-msg]
```

`check-markdown-links-online` runs only at the `manual` stage, so the repo's `run_checks.sh` calls it explicitly:

```bash
<runner> run check-markdown-links-online --all-files --hook-stage manual
```

Dependabot's `pre-commit` ecosystem raises a pull request to bump the SHA when this repo changes.

To try the hooks from another repo before pinning them:

```bash
prek try-repo https://github.com/HeadlessTarry/.github check-markdown-links --all-files
```

## 🔧 Changing a shared hook

This repo runs the same three hooks from its own code, through `repo: local` entries in [.pre-commit-config.yaml](../.pre-commit-config.yaml). A change to a hook's ID, stage, entry or file filter goes into both files.

[tests/test_shared_hooks.py](../tests/test_shared_hooks.py) runs each hook through `prek try-repo`, as a consuming repo does, so it covers `.pre-commit-hooks.yaml` itself.
