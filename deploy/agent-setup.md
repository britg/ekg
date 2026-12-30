# Verify setup with an agent

Give your coding agent the [setup prompt](../README.md#give-this-to-your-agent) from your application directory. The first useful result is a trace from a request you made. If you connect a public repository, you’ll also see the first audience reading alongside it.

Use an existing collector when one is running. For a release check, start with an empty directory in a clean shell. These settings keep the installation and data separate from your usual collector. Pick an unused port and keep this shell open.

```sh
export EKG_HOME="$PWD/collector data" EKG_INSTALL_DIR="$PWD/bin"
export EKG_PORT=17476 EKG_PROJECT=pilot
export PATH="$EKG_INSTALL_DIR:$PATH"
curl -fsSL https://github.com/britg/ekg/releases/latest/download/install.sh -o install.sh
less install.sh
sh install.sh
ekg version
ekg skill
ekg init --project "$EKG_PROJECT" --json
```

Compare `ekg skill` with `skills/ekg/SKILL.md` in the release archive. No other guide is needed to finish setup.

## Connect one client

Run the returned `start_command` and `doctor_command`. Check `running` and `listener.same_database`. If another project owns the port, verify the project and data directory before reusing it, or select another port and rerun initialization.

- **Local stdio** — Use `mcp_stdio_cmd`, or the Claude or Codex command for your client. The `setup` profile can register a source.
- **Streamable HTTP** — Use `mcp_http_url` with a reader token from the client’s secret store. Use HTTPS away from loopback. The generated HTTP registration commands refer to environment variables. Keep key values out of chat and tool arguments.

Call `ekg_setup_status` with `{"project":"pilot"}`. Inspect `next_step` when present. Follow the permitted calls in `next`. If a tool is missing, search `ekg_find_tool` on this connection. For example, a reader can check a trace. An approved account connection needs local setup access or an owner session.

## Verify an application request

Call `ekg_otel_snippet` with the actual runtime and service labels. For a disposable CommonJS example use the following arguments.

```json
{"project":"pilot","stack":"node","source":"pilot-api","version":"1.2.3","environment":"development"}
```

Inspect the returned `local_setup` and run it privately in the application shell with tracing off. It loads an ingest credential. In an empty example directory, start this local service with Node and npm.

```sh
npm init -y
npm install @opentelemetry/api @opentelemetry/auto-instrumentations-node
node --require @opentelemetry/auto-instrumentations-node/register -e \
  'require("node:http").createServer((req,res)=>res.end("hello")).listen(3000,"127.0.0.1")'
```

From another terminal, run `request_example` against this service. It sends a `traceparent` to the application. Keep the original `verify_call.arguments` and call `ekg_verify_trace` until the batch arrives. If it stays pending, check exporter logs, project headers and `ekg_ingest_freshness` before retrying. Requesting another snippet generates another trace ID.

## Add an optional audience baseline

Call `ekg_accounts_list` first. With permission, try this public GitHub example through the local setup profile. It needs no provider token.

| Tool | Arguments |
| --- | --- |
| `ekg_account_add` | `{"project":"pilot","account":"repo","network":"github","actor":"britg/ekg"}` |
| `ekg_account_sync` | `{"project":"pilot","account":"repo"}` |

Check `success_ms` and `error`. A single reading establishes a baseline. If the owner skips social setup, leave the account list empty and report the missing signal. For private profiles, guide the owner to the collector’s local connection page or a secret manager. Keep sample posts as drafts.

## Check that setup resumes

Repeat `ekg init --project pilot --json` and the start and doctor commands. Verify that the original trace still matches, the same account appears once, and the original reader can still call `ekg_diagnose` on `/mcp/pulse`. Report the verified service and audience coverage separately.

## Open a guide for a later task

Run `ekg skill --list` and compare `ekg skill incidents` with `skills/ekg/references/incidents.md` in the archive. On the reader’s `pulse` connection, open `ekg://guides` and read `ekg://guides/incidents`. Compare it with `ekg skill incidents --profile pulse --read-only`. The reader can investigate an incident and hand off changes to an owner.

Stop the example with Ctrl+C and run `ekg down` in the collector shell when finished.
