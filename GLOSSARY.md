# 📖 Glossary

**Reusable workflow**:
A `workflow_call` workflow in this repo that other repos run through a caller: `auto-merge.yml` or `update-deps.yml` (see [AGENTS.md](AGENTS.md)).
_Avoid_: roster workflow, shared action

**Caller**:
A repo's own workflow, or a job in its `ci.yml`, that runs a reusable workflow, pinned by full commit SHA. The auto-merge caller is the final `auto-merge` job in `ci.yml`. The golden paths give each caller's exact contents.
_Avoid_: stub (older docs), consumer workflow

**Org rulesets**:
The branch rulesets set once at org level ("Pull Requests are Mandatory" and "Required Checks") that cover every repo's default branch.
_Avoid_: branch protection, repo rulesets

**Shared hook**:
A pre-commit hook published from this repo that every org repo pins by commit SHA.
_Avoid_: stand-in hook (the local copy a shared hook replaces), common hook

**Default community health file**:
A file such as `SECURITY.md` that GitHub serves from this repo to every org repo that has no copy of its own.
_Avoid_: inherited file, template
