[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Install and connect an agent

Start the collector, register MCP, choose read access and check that your project is connected.

- [Install](#install)
- [Run the release in Docker](../deploy/README.md#docker-from-a-release)
- [Build from source](#build-from-source)
- [Open the dashboard](#open-the-dashboard)
- [Connect an agent](#connect-an-agent)
- [Try the demo](#try-the-demo)

## Install

The default branch can include changes ahead of the latest release. Run `ekg tools` and `ekg skill` for the installed version. Build from source for the newest commands.

For an always-on Linux collector, [run the prebuilt release with Docker](../deploy/README.md#docker-from-a-release). Choose a loopback listener or a Compose deployment with HTTPS and optional OTLP/gRPC.

The [installer](https://ekg-blood.vercel.app/install.sh) puts one binary in `~/.local/bin` and verifies its archive against the release checksums. It works on Apple silicon (macOS 15+) and 64-bit Linux (x86-64 and arm64, built on Ubuntu 24.04). Use the system libcurl, CA certificates and time zone data.

```sh
curl -fsSL https://ekg-blood.vercel.app/install.sh | sh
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

`make test` builds the binary and runs end-to-end journeys with temporary homes and a loopback delivery destination. The journeys use curl, sha256sum or shasum, tar and Python 3.9+ (standard library only). They require no social accounts or API keys. To build without running them, use `make build`.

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

For Streamable HTTP, connect to your collector’s `/mcp/setup` using a Bearer token from your client’s secret store. The generated HTTP commands expect `EKG_READ_TOKEN`. For explicitly approved changes use the separate `http_owner_cmd` variant and provide `EKG_TOKEN` privately to the MCP client. Neither key belongs in a prompt or a browser snippet. The collector serves [agent instructions](http://127.0.0.1:7331/llms.txt), a [skill](http://127.0.0.1:7331/SKILL.md) and an [OpenAPI document](http://127.0.0.1:7331/openapi.json). Try the MCP prompts `setup`, `life`, `organic`, `digest`, `compare`, `incident`, `status`, `ai`, `release`, `launch`, `announce`, `thread`, `correct`, `inbox` and `dashboard`. Read `ekg://setup`, `ekg://profiles`, `ekg://integrations` and `ekg://dashboards` for the bundled guides.

For the next step, inspect `steps` (`collector`, `profile`, `trace`, `website`, `social`), `other_projects`, `next_step` and `next` in `ekg_setup_status` (or `next` in `ekg_diagnose`). `ekg_setup_status` reports each setup step separately, distinguishes `absent`, intentionally `skipped` (via optional `skip: ["website"]` or `["social"]` without writing), `waiting` and `failed` states, and returns one least-privileged `next_step` so a fresh client can resume without duplicating projects, browser sites, credentials or accounts. Suggestions in `next` are read-only and available on your current connection. Try `ekg_find_tool` with `{"q":"preview a post"}`, then with `{"q":"ekg_post_preview"}` for the exact schema. Use `ekg tools --profiles` to see the available sets. Choose `ekg mcp --profile setup` or connect to `/mcp/setup` for a first install. Each profile filters both discovery and execution on that connection.

| Profile | Intended work |
| --- | --- |
| `setup` | Instrument a project, connect selected accounts and verify the first observations |
| `pulse` | Follow a delivered launch from clicks to a failed request and trace |
| `observe` | Inspect and manage telemetry, AI usage, product journeys, releases, dashboards, SLOs, uptime and incidents |
| `social` | Manage accounts, publishing, analytics, campaigns and the inbox |
| `drafts` | Inspect and preview. The only writes are creating private drafts |
| `all` | The full catalog, the default on `/mcp` and stdio |

`pulse`, `observe` and reader connections show launch summaries only after a delivery. They omit draft bodies, pre-launch readiness checks (`ekg_launch_readiness`), review tokens, reserved links and inbox conversations.

Reader sessions on `pulse`, `observe`, `social` and `all` also expose `ekg_incident_report` and the `incident` prompt (with optional `id` and `minutes`). Copy the prompt from `/alerts?project=shop&id=ID` to follow the same time window into traces and read-only checks.

To check access after an unknown-tool error, ask `ekg_find_tool` for the exact name, such as `{"q":"ekg_launch_get"}`. It gives the required profile or role without running the tool.

A profile leaves the underlying credential unchanged. Use a reader key or `--read-only` for inspection. Anyone with an owner key can switch to another endpoint. A local agent with shell access can use the CLI.

```sh
ekg doctor --json
ekg tools --json
ekg otel --stack node --project shop --source storefront --version v2 --environment development
ekg call ekg_diagnose '{"project":"shop","range":"24h"}'
```

## Try the demo

[Explore Orbit in your browser](https://ekg-blood.vercel.app/demo). Follow a release through the publishing queue, [compare signups](https://ekg-blood.vercel.app/demo/impact), then open an [audience reply](https://ekg-blood.vercel.app/demo/inbox) and inspect a [nearby failed trace](https://ekg-blood.vercel.app/demo/trace). The public tour uses fixed sample data and is read-only.

Run `ekg demo` before starting a collector, or use `EKG_PORT=7332 ekg demo` to run it alongside your collector. The demo binds to loopback and starts fresh in memory. Follow a launch from its release marker to an error group and trace, open a funnel for a campaign, compare return cohorts, or preview a post and save a draft. All deliveries are simulated.

## Related guides

- [Send your first trace](telemetry.md)
- [Connect social accounts](accounts.md)
- [Run a private collector](operations.md)
