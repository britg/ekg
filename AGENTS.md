Keep `package.blood` and `package.lock` at the root. Put application files under `src/` by feature and keep `namespace ekg`. See the [source guide](src/README.md).
Run `blood guide` for syntax/laws, `blood guide std` for typed stdlib signatures, and `blood guide list` for all topics.
Run `make check test` after edits. Keep tests small and end to end. Use the built executable through its CLI, HTTP, MCP or dashboard interfaces with temporary state and local destinations. Do not add unit tests or tests that depend on internal functions or database tables.
