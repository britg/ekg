[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Install and connect an agent

Start the collector, register MCP, choose read access and check that your project is connected.

- [Install](#install)
- [Run the release in Docker](../deploy/README.md#docker-from-a-release)
- [Build from source](#build-from-source)
- [Open the dashboard](#open-the-dashboard)
- [Connect an agent](#connect-an-agent)
- [Use the CLI with a remote collector](#use-the-cli-with-a-remote-collector)
- [Try the demo](#try-the-demo)

## Install

The default branch can include changes ahead of the latest release. Run `ekg tools` and `ekg skill` for the installed version. Build from source for the newest commands.

For an always-on Linux collector, either generate a reviewable loopback user service plan with `ekg deploy plan` ([standalone Linux service guide](../deploy/README.md#standalone-linux-service)) or [run the prebuilt release with Docker](../deploy/README.md#docker-from-a-release). Both keep loopback as the default and support optional HTTPS and OTLP/gRPC.

The [installer](https://github.com/britg/ekg/releases/latest/download/install.sh) puts one binary in `~/.local/bin` and verifies its archive against the release checksums. It works on Apple silicon (macOS 15+) and 64-bit Linux (x86-64 and arm64, built on Ubuntu 24.04). Use the system libcurl, CA certificates and time zone data.

```sh
curl -fsSL https://github.com/britg/ekg/releases/latest/download/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
ekg version
export EKG_PROJECT=shop
ekg init --json
ekg up --json
ekg doctor --json
```

For manual installation, choose the matching archive on [GitHub Releases](https://github.com/britg/ekg/releases), download `SHA256SUMS`, and verify the archive using `sha256sum` or `shasum -a 256`. Extract `ekg` into a directory on your PATH. To upgrade, back up the data directory and any separate database, stop ekg, install the new binary and restart.

Use `ekg up` to start a local background collector. Repeated calls reuse it. Before sending telemetry, check that `running` and `listener.same_database` are true in `ekg doctor --json`. Replace `shop` with your project slug. Keep `EKG_PROJECT`, `EKG_HOME`, `EKG_DB` and `EKG_PORT` consistent between the collector, CLI and agent. The `--project` flag applies to one invocation. Use `start_command` and `doctor_command` from `ekg init --project shop --json` to carry those settings forward. Only one collector can run per database path.

Use `ekg down` to stop a background collector. Start it again after a reboot or to pick up new environment settings. Use `ekg start` for foreground diagnostics or under a [service manager](../deploy/README.md). Stop a foreground process from its terminal or service manager.

## Build from source

The [source guide](https://github.com/britg/ekg/blob/main/src/README.md) maps the collector, agent tools, dashboard and social integrations to their directories. The executable starts in [`src/main.blood`](https://github.com/britg/ekg/blob/main/src/main.blood).

Build with [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25), Git, Make and Clang 16 or newer. Outbound HTTPS uses the host libcurl. Ubuntu builds need `libcurl4-openssl-dev`.

```sh
git clone https://github.com/britg/ekg
cd ekg
make check test
export PATH="$PWD:$PATH"
ekg up --json
ekg doctor --json
```

`make test` builds the binary and runs end-to-end journeys with temporary homes and a loopback delivery destination. The journeys use curl, sha256sum or shasum, tar and Python 3.9+ (standard library only). They require no social accounts or API keys. To build without running them, use `make build`. Source builds use the repository guides and the GitHub release installer. Run `make site` to generate the [static site and read-only tour](https://github.com/britg/ekg/blob/main/site/README.md) locally.

## Open the dashboard

The remaining examples assume `ekg` is on your PATH. Open [127.0.0.1:7331](http://127.0.0.1:7331/) and sign in with the owner key. The default data directory is `~/.ekg`. Use `ekg key owner` in a private terminal. The separate `reader` key grants read-only tool access. The `ingest` key can submit events and telemetry. Keys cover the entire instance. Projects are filters within it.

On dashboard pages, direct API reads and writes, and OTLP exports, select a project with `?project=shop` or `X-Ekg-Project: shop`. If you supply both or repeat a selector, all names must agree. A conflict returns HTTP 400 before data is read or recorded. With no selector, ekg uses the collector’s default project.

## Connect an agent

Use the registration command from `ekg init --project shop --json` to preserve the executable path, project and collector settings. It starts with the `setup` profile. For a read-only connection, append `--read-only`. These examples use the default installation. Point your agent host at the absolute path of the binary. Stdio shares the database with the running collector. Run `ekg up --json` for background jobs and ingestion. Check `ekg_setup_status.http_running` from the agent.

```sh
codex mcp add ekg -- "$(command -v ekg)" mcp --profile setup
# Or, in Claude Code
claude mcp add --transport stdio ekg -- "$(command -v ekg)" mcp --profile setup
```

For project-specific MCP calls and `/api/tools/*`, pass `project` in the tool arguments, for example `{"project":"shop"}`. These tools use the server’s configured project when the argument is absent. A URL or header does not set the tool’s project.

For Streamable HTTP, connect to your collector’s `/mcp/setup` using a Bearer token from your client’s secret store. The generated HTTP commands expect `EKG_READ_TOKEN`. For explicitly approved changes use the separate `http_owner_cmd` variant and provide `EKG_TOKEN` privately to the MCP client. Neither key belongs in a prompt or a browser snippet.

The collector serves [agent instructions](http://127.0.0.1:7331/llms.txt), a [setup skill](http://127.0.0.1:7331/SKILL.md), a [workflow index](http://127.0.0.1:7331/guides.json) and an [OpenAPI document](http://127.0.0.1:7331/openapi.json). In MCP, read `ekg://setup` and try the `setup` and `life` prompts. Prompts, guides and suggested actions match the active profile and credential.

For the next step, inspect `steps` (`collector`, `profile`, `trace`, `website`, `social`), `other_projects`, `next_step` and `next` in `ekg_setup_status` (or `next` in `ekg_diagnose`). `ekg_setup_status` reports each setup step separately, distinguishes `absent`, intentionally `skipped` (via optional `skip: ["website"]` or `["social"]` without writing), `waiting` and `failed` states, and returns one least-privileged `next_step` so a fresh client can resume without duplicating projects, browser sites, credentials or accounts. Suggestions in `next` are read-only and available on your current connection. Try `ekg_find_tool` with `{"q":"preview a post"}`, then with `{"q":"ekg_post_preview"}` for the exact schema. Use `ekg tools --profiles` to see the available sets. Choose `ekg mcp --profile setup` or connect to `/mcp/setup` for a first install. Each profile filters both discovery and execution on that connection.

### Load one workflow guide

After setup, choose a resource from `ekg://guides` on your MCP connection. For example, use `ekg://guides/incidents` to investigate a failure or `ekg://guides/publishing` to prepare a private draft. The same guides ship in [the skill’s references](../skills/ekg/references). The CLI can show the steps for one profile.

```sh
ekg skill --list
ekg skill incidents --profile observe --read-only
ekg skill publishing --profile drafts
```

Add `--json` to `--list` for machine-readable discovery. With `EKG_COLLECTOR` or `--collector`, plain `ekg skill`, `ekg skill --list` and `ekg skill TOPIC` read public documents from that collector without sending a key. Add `--profile NAME` or `--read-only` to use its authenticated MCP resources and apply the connection’s permissions. Neither mode needs local state.

### Choose a profile

Read `ekg://profiles` for connection paths, `ekg://integrations` for provider capabilities and `ekg://dashboards` for templates where available. For later work, try the `organic`, `costs`, `digest`, `compare`, `incident`, `status`, `ai`, `release`, `launch`, `announce`, `thread`, `correct`, `inbox` and `dashboard` prompts in profiles that list them.

| Profile | Intended work |
| --- | --- |
| `setup` | Instrument a project, connect selected accounts and verify the first observations |
| `pulse` | Follow a delivered launch from clicks to a failed request and trace |
| `observe` | Inspect and manage telemetry, AI usage, product journeys, releases, dashboards, SLOs, uptime and incidents |
| `social` | Manage accounts, publishing, analytics, campaigns and the inbox |
| `drafts` | Inspect and preview. Owners can create and edit local private drafts (including inbox reply drafts and pending suggestions) without scheduling or sending |
| `all` | The full catalog, the default on `/mcp` and stdio |

`pulse`, `observe` and reader connections show launch summaries only after a delivery and public inbox feed health and comment activity counts (`ekg_inbox_feeds`, `ekg_diagnose`, `ekg_pulse`, `ekg_search_signals` with `kind=conversation`). They omit draft bodies, pre-launch readiness checks (`ekg_launch_readiness`), review tokens, reserved links, imported inbox conversations and context (`ekg_inbox`, `ekg_inbox_context`), saved keyword reply rules (`ekg_inbox_rules`, `ekg_inbox_rule_preview`), unpublished reply suggestions (`ekg_inbox_suggestions`, `ekg_inbox_suggestion_preview`), reply previews (`ekg_inbox_preview`) and private direct messages (`ekg_inbox_private_*`, `ekg_inbox_private_reply_*`).

Readers can check delivery states and timing with `ekg_posts_list`, `ekg_thread_get` and `ekg_post_receipts` in profiles that offer them. Those results leave out drafts, copy, attachments and provider notes. Readers may preview new text they supply and get timing suggestions based on past results. Suggestions ignore private bookings. Signal search, facets, rule previews and campaign summaries exclude unpublished delivery attempts for readers. Use an owner connection to preview a `failed_posts` rule or inspect its dashboard value. A thread appears under an account filter only after a part has been sent. Feed health marks queue details as omitted for readers. Use an owner connection to check availability, read pause reasons, inspect saved copy, import calendars, review changes or obtain a publishing approval token.

Reader sessions on `pulse`, `observe`, `social` and `all` also expose `ekg_incident_report` and the `incident` prompt (with optional `id` and `minutes`). Copy the prompt from `/alerts?project=shop&id=ID` to follow the same time window into traces and read-only checks.

To check access after an unknown-tool error, ask `ekg_find_tool` for the exact name, such as `{"q":"ekg_launch_get"}`. It gives the required profile or role without running the tool.

A profile leaves the underlying credential unchanged. Use a reader key or `--read-only` for inspection. Anyone with an owner key can switch to another endpoint. A local agent with shell access can use the CLI.

```sh
ekg doctor --json
ekg tools --json
ekg otel --stack node --project shop --source storefront --version v2 --environment development
ekg call ekg_diagnose '{"project":"shop","range":"24h"}'
```

## Trace a native game or desktop action

Run `ekg otel --stack rust-native --project orbit --source client --environment development` or call `ekg_otel_snippet` with the same arguments. Use a trusted development build. Keep the ingest key out of distributed clients.

1. Apply the exporter settings privately. Use the actual service name and merge the returned resource attributes. Initialize the tracer provider in the process that runs the action, including test executables that bypass normal startup.
2. Pass the returned `traceparent` as `EKG_TRACEPARENT`. Follow `recipe` to extract it and parent an internal span around a real action like opening the market. End the span and flush before the process exits.
3. Run `verify` or call `ekg_verify_trace` with the unchanged `verify_call.arguments`. If only correlated logs arrived, check sampling and the span exporter. A log never proves a trace.
4. To measure completed actions, send `event_example` to `/api/events` from a trusted process using ingest authorization and the project header. Use the actual action name, trace ID and a fresh opaque ID per session. Omit the automation flag for real player actions.

For automated runs set `"attrs":{"game.headless":true}` or `"attrs":{"ekg.automated":true}` on each automated record. Pulse and diagnosis keep the technical signals and report automated actions separately from audience totals. Raw events remain searchable. A parented internal action can produce spans with zero inbound requests.

## Use the CLI with a remote collector

After moving the collector to a server behind HTTPS, you can run ordinary CLI investigations, discovery (`ekg tools`, `ekg find-tool`, `ekg openapi`, `ekg skill`, `ekg skill --list`, `ekg skill TOPIC`), `ekg doctor` and `ekg call` from a laptop without a local database, local collector or shell access to the server.

Point the CLI at the collector’s bare origin using `EKG_COLLECTOR` or the unambiguous global `--collector ORIGIN` option (separate from `--url` on monitors/links and `--origin` on browser sites). HTTPS is required outside loopback; plain `http://` is accepted only for `127.0.0.1`, `localhost` or `[::1]` with an explicit port. Origins with a path, trailing slash, query, fragment or userinfo are rejected, and HTTP redirects are never followed.

Supply an explicit credential from a protected environment variable or an owner-only `0600` regular file (never in command arguments or prompts):

- **Reader access (preferred):** `EKG_READ_TOKEN_FILE` or `EKG_READ_TOKEN`. Reader credentials allow read-only diagnosis, discovery and previews, and are preferred automatically over owner environment variables if both are set.
- **Owner access (approved changes only):** `--token-file PATH` (explicit per-command override), `EKG_TOKEN_FILE` or `EKG_TOKEN`. Append `--read-only` to narrow an owner invocation back to read-only inspection.

```sh
export EKG_COLLECTOR=https://ekg.example.com
export EKG_PROJECT=shop
export EKG_READ_TOKEN_FILE="$HOME/.config/ekg/reader.key"   # chmod 600, regular file

ekg doctor --json
ekg tools --json
ekg diagnose --range 24h
ekg call ekg_diagnose '{"range":"24h"}'

# Per-command override for an explicitly approved local draft on the server:
ekg --collector https://ekg.example.com --token-file "$HOME/.config/ekg/owner.key" \
  post draft --project shop --to studio --text 'Release notes draft'
```

**Account scope and state.** Keys belong to the collector instance; `--project`, `EKG_PROJECT` or the JSON `project` field selects the project on the server (or uses the server’s configured default when omitted). Remote CLI calls never create `~/.ekg`, local keys or a local SQLite database, and never fall back to local state after an error.

**Upload private media from a workstation.** With the owner's approval, select the remote collector and name the project explicitly, even when `EKG_PROJECT` is set.

```sh
ekg media upload ./clip.mp4 --project shop --collector https://ekg.example.com \
  --token-file "$HOME/.config/ekg/owner.key"
```

The CLI checks owner access, then sends the filename and file contents in chunks of up to 4 MiB. Choose a regular file up to 256 MiB. Symlinks are rejected and timed captions must fit in one chunk. The CLI retries short HTTP 429 rate limits up to three times per request. If interrupted, check `ekg media list --project shop` before starting a new upload.

Pass the returned `reference` (`asset:…`) to `ekg_media_info` as `asset` or to `ekg_post_preview` in `media` on `/mcp/social` for the same project. Keep file paths, file contents and credentials out of MCP arguments. Uploading creates no post or public link.

**Local-only operations.** Host and storage operations (`init`, `up`, `down`, `start`, `serve`, `demo`, `env`, `key`, `secret`, `backup`, local stdio `mcp`, `sourcemaps add|remove`, `media add`, `site`, `probe` and `keygen`) fail closed with `local_only_command` when `EKG_COLLECTOR` or `--collector` is active. Run those directly on the collector host.

**Recovery.**

- `invalid_collector` or `redirect_rejected`: use the final canonical bare origin (`https://ekg.example.com`) with no path, trailing slash, userinfo or redirect hop.
- `unauthorized` or `invalid_credential`: verify the key matches the collector (`ekg key reader` or `ekg key owner` in a private terminal on the collector host) and that any token file is a non-symlink regular file with mode `0600`.
- `tool_unavailable`: the active reader key or `--read-only` flag blocked a write or owner-only tool. Keep reader access for investigation and pass an explicit owner credential only for approved changes.
- `remote_unreachable` or `busy`: confirm the collector is running and reachable over HTTPS, wait briefly before retrying safe reads, and check receipts before retrying writes.

## Try the demo

Run `ekg demo` before starting a collector, or use `EKG_PORT=7332 ekg demo` to run it alongside your collector. The demo binds to loopback and starts fresh in memory. Follow a launch from its release marker to an error group and trace, open a funnel for a campaign, compare return cohorts, or preview a post and save a draft. All deliveries are simulated.

## Related guides

- [Send your first trace](telemetry.md)
- [Connect social accounts](accounts.md)
- [Run a private collector](operations.md)
