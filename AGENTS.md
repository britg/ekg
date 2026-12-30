## CRITICAL — Never take over the user's mouse or keyboard

Keep the user in control of their desktop at all times. Never move the system pointer, send desktop clicks or keystrokes, take focus, switch windows or tabs, or automate the user's active browser profile. Restoring focus afterward still interrupts the user.

Use CLI, API or HTTP checks, or an isolated headless browser with its own temporary profile. Keep clicks and typing inside that browser. If a step needs a foreground interaction, leave that step to the user and continue other work.

## Development

Keep `package.blood` and `package.lock` at the root. Put application files under `src/` by feature and keep `namespace ekg`. See the [source guide](src/README.md).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `make check test` after edits. Keep tests small and end to end. Use the built executable through its CLI, HTTP, MCP or dashboard interfaces with temporary state and local destinations. Do not add unit tests or tests that depend on internal functions or database tables.

Use `make quick ONLY=launch` or another relevant journey while editing. Before opening a PR, run `make ci` on the submitted commit. It runs `make check test` on a clean export. Include the local result and commit in the PR. Check the PR head against that evidence before merging. Keep builds, tests and packaging on local machines. See [Contributing](CONTRIBUTING.md) and [Releasing](deploy/RELEASING.md).
