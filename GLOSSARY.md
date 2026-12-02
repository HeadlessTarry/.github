# 📖 Glossary

**Reusable workflow**:
The `workflow_call` workflow in this repo that approves and auto-merges Dependabot PRs. Other repos run it through a caller.
_Avoid_: roster workflow, shared action

**Caller**:
A repo's own `pull_request_target` workflow that runs the reusable workflow, pinned by full commit SHA.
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
