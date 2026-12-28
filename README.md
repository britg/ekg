# ekg

**Does your project have life?** See how a release affected reliability, where the launch traveled and what visitors did next. One self-hosted [Blood](https://blood-lang.org/) binary runs the collector, scheduler, MCP server and dashboard. Data lives in SQLite on your machine.

## Give this to your agent

> Set up ekg for my project using https://raw.githubusercontent.com/britg/ekg/main/skills/ekg/SKILL.md. Inspect the repo, connect OpenTelemetry and verify a real trace. Help me connect social accounts using secure credential input. Keep sample posts as drafts. Show me whether my project has life.

[Website](https://ekg-blood.vercel.app) · [MCP guide](https://ekg-blood.vercel.app/mcp) · [Read the skill](skills/ekg/SKILL.md) · [Source license](LICENSE) · [Builds](https://github.com/britg/ekg/actions/workflows/build.yml)

## Start locally

Build with [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25), Git, Make and Clang 16 or newer. Outbound HTTPS uses the host libcurl. Ubuntu builds need `libcurl4-openssl-dev`.

```sh
git clone https://github.com/britg/ekg
cd ekg
make check test build
./ekg init --json
./ekg start
```

Open [127.0.0.1:7331](http://127.0.0.1:7331/) and sign in with the owner key. The default data directory is `~/.ekg`. Use `./ekg key owner` in a private terminal. The separate `reader` key grants read-only tool access. The `ingest` key can submit events and telemetry. Keys cover the entire instance. Projects are filters within it.

## Try the demo

Run `./ekg demo` in place of `./ekg start`, or use `EKG_PORT=7332 ./ekg demo` to run it alongside your collector. The demo binds to loopback and starts fresh in memory. Follow a launch from its release marker to an error group and trace, compare follower changes with signups, or preview a post and save a draft. All deliveries are simulated.

## Connect an agent

Run `./ekg mcp` for local stdio or `./ekg mcp --read-only` for diagnosis. Point your agent host at the absolute path of the binary. Stdio shares the database with the running collector. Keep `ekg start` running for background jobs and ingestion.

```sh
codex mcp add ekg -- "$PWD/ekg" mcp
# Or, in Claude Code
claude mcp add --transport stdio ekg -- "$PWD/ekg" mcp
```

For Streamable HTTP, connect to `/mcp` with a reader or owner Bearer token using your client's secret store. The collector serves [agent instructions](http://127.0.0.1:7331/llms.txt), a [skill](http://127.0.0.1:7331/SKILL.md) and an [OpenAPI document](http://127.0.0.1:7331/openapi.json). Try the MCP prompts `setup` and `life`.

```sh
./ekg doctor --json
./ekg tools --json
./ekg otel --stack node --project shop
./ekg call ekg_diagnose '{"project":"shop","range":"24h"}'
```

## Send the first signals

Start an instrumented server with these variables in the same private shell. The exporter supports OTLP/HTTP protobuf or JSON and gzip at `/v1/traces`, `/v1/logs` and `/v1/metrics`. Run one real request, allow time for the SDK to flush and look for the trace. Keep shell tracing disabled when handling keys.

```sh
eval "$(./ekg env --otel --project shop --reveal)"
export OTEL_SERVICE_NAME=storefront
# Start the instrumented application here.
./ekg search --project shop --kind span --limit 5
```

Send product events, such as signups, with a campaign shared by your posts and landing pages.

```sh
./ekg record --project shop --name signup --source web --campaign launch
./ekg diagnose --project shop --range 24h
./ekg integrations --json
```

Agents can preview a post, save drafts and inspect the schedule. Scheduling a post through MCP requires explicit confirmation and an idempotency key. Check each destination before retrying a delivery with an uncertain outcome.

## Watch an audience

No credentials are needed to read a public GitHub repository, Bluesky handle or Hacker News search. Measurements are snapshots. The first sample establishes a baseline.

```sh
./ekg accounts add --project shop --account repo --network github --actor britg/ekg
./ekg accounts sync --project shop --account repo
./ekg social --project shop --range 24h
```

Check `./ekg integrations` for private networks. Register the account first. Pipe credentials from a secret manager into `./ekg secret set ACCOUNT --stdin` on the collector host. They are stored in owner-only files and omitted from the database and tool responses. Use `./ekg accounts remove --account ACCOUNT` to disconnect and `./ekg secret remove ACCOUNT` to erase the local credential.

## Schedule a launch

Use the [provider guide](https://ekg-blood.vercel.app/integrations) to connect an account with publishing access. Preview the local time, destination and final copy before sending. The commands below do not publish.

```sh
./ekg slots add --project shop --account studio --days mon,wed,fri --local-time 09:30 --timezone America/Chicago
./ekg slots next --project shop --account studio
./ekg post preview --project shop --to studio --text 'Now live' --campaign v2 --next-slot
./ekg post draft --project shop --to studio --text 'Now live' --campaign v2
```

A queue slot is a time window for one post. The next available time is reserved separately for each destination when you enqueue. A weekly slot skips missing hours and selects the first occurrence of a repeated hour. To choose a specific repeated hour, use an RFC 3339 timestamp with its UTC offset. Editing an unsent post in Calendar returns it to drafts.

For links, set `EKG_ORIGIN` to your public HTTPS origin. Run `./ekg links add --help` to create a campaign redirect. Preserve `utm_campaign` and `ekg_link` in your landing page integration. Redirects count clicks, while conversion events come from your application.

## Investigate an incident

```sh
./ekg search --project shop --sort slowest --min-ms 500
./ekg issues --project shop --range 24h
./ekg incidents --project shop
./ekg health --project shop
```

Slow requests are root spans. Add `--span-scope all` for downstream operations. The Errors view groups failures by source and message. Resolving a group hides it until a new failure occurs. Ignored groups stay quiet. Raw counts preserve every occurrence. Configure `EKG_ALERT_WEBHOOK` for incident notifications and opt into a public availability page with `EKG_PUBLIC_STATUS=1`. The public page shows monitor names from the default project.

## Operate privately

Set `EKG_HOME` to choose a private directory, `EKG_PORT` for the listener, `EKG_PROJECT` for the default project and `EKG_RETENTION_DAYS` for signal retention (30 days by default). The default bind address is loopback. Use a TLS reverse proxy and set `EKG_ORIGIN` to the public HTTPS origin for remote access. Use `ekg serve` for environment-managed deployments with `EKG_TOKEN`, `EKG_READ_TOKEN` and `EKG_INGEST_TOKEN`. Use distinct keys generated by `ekg keygen`.

This project is early software on a pre-alpha toolchain. Keep backups, strip secrets before exporting telemetry and verify provider permissions before sending live content. See [MIT](LICENSE) and [third-party notices](licenses/).
