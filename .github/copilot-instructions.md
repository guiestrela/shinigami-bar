# GitHub Copilot instructions

Follow the repository-wide contracts and workflows in [AGENTS.md](../AGENTS.md).

## Validation workflow

- Before any test run, invoke the independent `client-agent` first when that role is available. It performs an exploratory pass as a user and reports findings to the team leader without implementing fixes. If unavailable in this harness, state that and perform the user-perspective pass first; if no user-facing surface exists or is accessible, report that limitation before technical tests.
- Run tests in an isolated sandbox or project-supported fixture whenever available; never use production state as a test environment. Iterate through test, diagnosis, fix, and rerun of relevant checks until they pass or a concrete blocker remains.
- When validation finishes, tell the user which checks passed, failed, or were not run; do not imply that unrun checks passed.
- After a project change is validated, review the existing project `AGENTS.md` and update it when the change affects durable guidance, contracts, or workflows. Do not create one where none exists unless asked.
