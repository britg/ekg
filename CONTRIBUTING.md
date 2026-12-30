# Contributing to ekg

The [Now board](https://github.com/users/britg/projects/1/views/1) shows what’s ready, in progress and under review. [All work](https://github.com/users/britg/projects/1/views/2) also includes the backlog and completed changes.

## Find the code

Start with the [source guide](src/README.md). Put Blood files in the folder for the feature they implement. Run builds and checks from the repository root.

## Make one focused change

1. Pick a ready [issue](https://github.com/britg/ekg/issues) or open one with an observable outcome, acceptance criteria and a way to verify it. Move it to **In progress**.
2. Branch from `main`. Use a separate branch and pull request for each independent change, including work by agents. Keep secrets, live credentials and private paths out of commits and review notes.
3. Verify the result from the user’s perspective. Use the [build prerequisites](docs/setup.md#build-from-source) and the local checks below. Exercise the built binary through its CLI, HTTP, MCP or dashboard with disposable state and local destinations. Keep these journeys small. Do not add unit tests, call internal functions or inspect database tables. For documentation, follow the instructions and check the links.
4. After verifying the commit locally, open a pull request to `main` using the [template](.github/pull_request_template.md). Include `Closes #123` with the actual issue number. Move the issue to **In review**.

## Local feedback

- Check the file you changed with `blood check path/to/file.blood`. With rsync installed, run `make quick ONLY=launch` for one journey or `make quick` for the full development suite. Other choices are `short_video`, `lifecycle`, `installer`, `reports`, `status`, `heartbeats`, `error_groups`, `accounts`, `connect_modes`, `private_inbox` and `youtube_moderation`. Each journey runs on disposable local state. Set `EKG_TEST_PORT` for a fixed port and serial execution.
- Before opening a PR, commit the change and run `make ci`. It runs `make check test` on a clean export. Include the printed SHA, platform, results and relevant limitations in the PR. Recheck after changing the commit. If the base moved, check the combined tree for conflicts and rerun affected journeys.
- For the optional [connection service](connect/README.md), run its HTTP tests when it changes. For [packaging](deploy/RELEASING.md), rehearse the affected targets locally. Each agent should work in a separate checkout. Only one Connect test run can own the fixed backend ports at a time.
- Inspect unfamiliar changes before running them locally. Use an isolated environment without credentials for untrusted contributions.

## Review and merge

The designated maintainer reviews the diff, checks the outcome against the issue and verifies the local results match the submitted commit. A change to the head commit requires another review.

Record the decision on the PR. Use a GitHub review when the reviewer and author have separate accounts. GitHub prevents self-approval, so when both use one account, leave a review comment with the commit SHA, evidence and decision.

The maintainer merges after review and passing checks. Never push directly to `main`. Confirm the linked issue closed and move it to **Done**. The [release notes](https://github.com/britg/ekg/releases) track what’s available to install.
