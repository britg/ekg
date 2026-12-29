# Contributing to ekg

The [Now board](https://github.com/users/britg/projects/1/views/1) shows what’s ready, in progress and under review. [All work](https://github.com/users/britg/projects/1/views/2) also includes the backlog and completed changes.

## Find the code

Start with the [source guide](src/README.md). Put Blood files in the folder for the feature they implement. Run builds and checks from the repository root.

## Make one focused change

1. Pick a ready [issue](https://github.com/britg/ekg/issues) or open one with an observable outcome, acceptance criteria and a way to verify it. Move it to **In progress**.
2. Branch from `main`. Use a separate branch and pull request for each independent change, including work by agents. Keep secrets, live credentials and private paths out of commits and review notes.
3. Verify the result from the user’s perspective. For code changes run `make check test` using the [build prerequisites](docs/setup.md#build-from-source). Exercise the built binary through its CLI, HTTP, MCP or dashboard with disposable state and local destinations. Keep these journeys small. Do not add unit tests, call internal functions or inspect database tables. For documentation, follow the instructions and check the links.
4. Open a pull request to `main` using the [template](.github/pull_request_template.md). Include `Closes #123` with the actual issue number. Move the issue to **In review**.

## Review and merge

The designated maintainer reviews the diff, checks the outcome against the issue and verifies the [build results](https://github.com/britg/ekg/actions/workflows/build.yml) for the submitted commit. A change to the head commit requires another review.

Record the decision on the PR. Use a GitHub review when the reviewer and author have separate accounts. GitHub prevents self-approval, so when both use one account, leave a review comment with the commit SHA, evidence and decision.

The maintainer merges after review and passing checks. Never push directly to `main`. Confirm the linked issue closed and move it to **Done**. The [release notes](https://github.com/britg/ekg/releases) track what’s available to install.
