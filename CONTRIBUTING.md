# Contributing to ekg

Every change to `ekg`—authored by a human or an agent—follows the same issue-first, branch-and-PR workflow.

## 1. Pick or open an issue

Work is tracked in the public roadmap: **[ekg · Roadmap](https://github.com/users/britg/projects/1)**.

- **[Now](https://github.com/users/britg/projects/1/views/1)** shows queued ready work, active branches and open reviews.
- **[All work](https://github.com/users/britg/projects/1/views/2)** lists the full backlog and completed issues.

### Status columns

| Status | Meaning |
| --- | --- |
| **Backlog** | Tracked work not yet queued for active delivery. |
| **Ready** | Scoped with acceptance criteria and an end-to-end verification path; ready to pick up. |
| **In progress** | Active implementation on a non-`main` branch. |
| **In review** | Open pull request linked to the issue, awaiting checks and owner review. |
| **Done** | Merged into `main` and verified. Release milestones track public availability separately. |

Pick an existing [issue](https://github.com/britg/ekg/issues) in **Ready**, or open a focused issue with acceptance criteria and end-to-end verification before starting work.

## 2. Work on a focused branch

- Do not commit or push directly to `main`.
- Create a dedicated branch from `main` (or an isolated worktree) for one issue.
- Keep each pull request focused on a single issue and coherent outcome.
- Never include secrets, live credentials, or local machine paths in commits, logs, or PR descriptions.

## 3. Validate end to end

Validate changes through top-level, user-facing end-to-end journeys against public entry points (CLI, HTTP, MCP, or UI) using disposable local state and loopback stubs.

- Do not add unit tests or implementation-shaped helper tests.
- Do not use live credentials or publish to real external accounts during validation.
- Run `make check` and `make test` before opening or updating a PR (see [Makefile](Makefile) and [README.md](README.md) for build prerequisites).
- For documentation or workflow changes, verify all links, file paths, and instructions directly.
- Document any check or journey that could not be run under **Material limitations** in the PR.

## 4. Open a pull request

- Use [`.github/pull_request_template.md`](.github/pull_request_template.md) with short, concrete bullets.
- Include `Closes #<number>` so merging automatically closes the linked issue.
- Move the issue to **In review** once the PR is open and ready for evaluation.
- Wait for the [Build ekg](https://github.com/britg/ekg/actions/workflows/build.yml) checks to pass on the submitted revision.

## 5. Review and merge

Agent-authored changes follow the exact same rules as human changes. Agents must not push to `main`, bypass checks, or merge pull requests.

- **Review the exact revision:** The repository owner reviews the submitted head commit SHA against the issue's acceptance criteria and end-to-end verification. Any new push invalidates prior review and requires re-review of the updated head SHA.
- **Record the decision on the PR:**
  - If the reviewer uses a different GitHub account than the PR author, record the decision with a GitHub review (`Approve` or `Request changes`).
  - If the owner and PR author share the same GitHub account (GitHub does not allow authors to approve their own PRs), post a substantive review comment on the PR stating the reviewed head SHA, what was verified, and the merge decision.
- **Merge independently:** Only the repository owner merges into `main`, after required checks pass and the review decision is captured on the [pull request](https://github.com/britg/ekg/pulls).
- After merge, confirm `Closes #<number>` closed the issue and the project item is **Done**.
