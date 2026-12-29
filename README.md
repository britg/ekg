# ekg

**Does your project have life?** See how a release affected reliability, where the launch traveled and what visitors did next. One self-hosted [Blood](https://blood-lang.org/) binary runs the collector, scheduler, MCP server and dashboard. Data lives in SQLite on your machine.

## Give this to your agent

> Set up ekg for my project using https://ekg-blood.vercel.app/SKILL.md. Inspect the repo, connect OpenTelemetry and verify a real trace. Help me connect social accounts using secure credential input. Keep sample posts as drafts. Show me whether my project has life.

[Website](https://ekg-blood.vercel.app) · [MCP guide](https://ekg-blood.vercel.app/mcp) · [Read the skill](skills/ekg/SKILL.md) · [Verify setup](deploy/agent-setup.md) · [Source license](LICENSE) · [Builds](https://github.com/britg/ekg/actions/workflows/build.yml)

## Install

The default branch can include changes ahead of the latest release. Run `ekg tools` and `ekg skill` for the installed version. Build from source for the newest commands.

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

Use `ekg down` to stop a background collector. Start it again after a reboot or to pick up new environment settings. Use `ekg start` for foreground diagnostics or under a [service manager](deploy/README.md). Stop a foreground process from its terminal or service manager.

### Build from source

The [source guide](src/README.md) maps the collector, agent tools, dashboard and social integrations to their directories. The executable starts in [`src/main.blood`](src/main.blood).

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

The remaining examples assume `ekg` is on your PATH. Open [127.0.0.1:7331](http://127.0.0.1:7331/) and sign in with the owner key. The default data directory is `~/.ekg`. Use `ekg key owner` in a private terminal. The separate `reader` key grants read-only tool access. The `ingest` key can submit events and telemetry. Keys cover the entire instance. Projects are filters within it.

## Try the demo

[Explore Orbit in your browser](https://ekg-blood.vercel.app/demo). Follow a release through the publishing queue, [compare signups](https://ekg-blood.vercel.app/demo/impact), then open an [audience reply](https://ekg-blood.vercel.app/demo/inbox) and inspect a [nearby failed trace](https://ekg-blood.vercel.app/demo/trace). The public tour uses fixed sample data and is read-only.

Run `ekg demo` before starting a collector, or use `EKG_PORT=7332 ekg demo` to run it alongside your collector. The demo binds to loopback and starts fresh in memory. Follow a launch from its release marker to an error group and trace, open a funnel for a campaign, compare return cohorts, or preview a post and save a draft. All deliveries are simulated.

## Connect an agent

Use the registration command from `ekg init --project shop --json` to preserve the executable path, project and collector settings. It starts with the `setup` profile. For a read-only connection, append `--read-only`. These examples use the default installation. Point your agent host at the absolute path of the binary. Stdio shares the database with the running collector. Run `ekg up --json` for background jobs and ingestion. Check `ekg_setup_status.http_running` from the agent.

```sh
codex mcp add ekg -- "$(command -v ekg)" mcp --profile setup
# Or, in Claude Code
claude mcp add --transport stdio ekg -- "$(command -v ekg)" mcp --profile setup
```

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

`pulse` and `observe` show launch summaries only after a delivery. They omit draft bodies, reserved links and inbox conversations. To check access after an unknown-tool error, ask `ekg_find_tool` for the exact name, such as `{"q":"ekg_launch_get"}`. It gives the required profile or role without running the tool.

A profile leaves the underlying credential unchanged. Use a reader key or `--read-only` for inspection. Anyone with an owner key can switch to another endpoint. A local agent with shell access can use the CLI.

```sh
ekg doctor --json
ekg tools --json
ekg otel --stack node --project shop --source storefront --version v2 --environment development
ekg call ekg_diagnose '{"project":"shop","range":"24h"}'
```

## Send the first signals

Start an instrumented server with these variables in the same private shell. The collector accepts OTLP/HTTP `application/x-protobuf` (`application/protobuf`) or `application/json` at `/v1/traces`, `/v1/logs` and `/v1/metrics` (with optional trailing `/`), with a single `Content-Encoding` of `identity`, `gzip`, `deflate` (RFC 1950 zlib) or `zstd`, up to 4 MiB on the wire and decoded. Unsupported types or encodings return non-retryable `415`, oversized wire or decoded bodies return `413` and malformed compressed payloads return `400`. Run one real request, allow time for the SDK to flush and look for the trace. Keep shell tracing disabled when handling keys.

```sh
otel_env=$(ekg env --otel --project shop --source storefront --version v2 --environment development --reveal) &&
  [ -n "$otel_env" ] && eval "$otel_env" && unset otel_env
# Start the instrumented application in this shell.
```

In another shell, generate a probe with `ekg otel --stack node --project shop --source storefront --version v2 --environment development`. Use your actual service, version and environment in both commands. The shell form appends to `OTEL_RESOURCE_ATTRIBUTES`. If these keys already exist in your SDK configuration, merge the values there instead.

1. Send the generated `traceparent` to a safe, dynamic route of your application using `request_example`. Change the host, port and path first.
2. Wait for export, then run the returned `verify` command. An agent can call `ekg_verify_trace` with `verify_call.arguments` unchanged. Only a new span in this project with the expected service, trace and supplied labels can match. A pending result can mean a batch is still buffered. Keep the same probe.
3. Follow `ekg_trace` and `ekg_audit_setup`. If the app replaces incoming trace context, inspect propagation and sampling. A synthetic event or unrelated request cannot prove this check.

Use `--stack node-esm` for the [OpenTelemetry loader and ESM preload](https://github.com/open-telemetry/opentelemetry-js/blob/main/doc/esm-support.md), or `--stack nextjs` for the [Next.js instrumentation hook](https://nextjs.org/docs/app/guides/open-telemetry). Keep all exporter settings server-side. Python, Go, Rust, Blood and browser setup recipes are available too.

Send product events, such as signups, with a campaign shared by your posts and landing pages.

```sh
ekg record --project shop --name signup --source web --campaign launch
ekg diagnose --project shop --range 24h
ekg integrations --json
```

Agents can preview a post, save drafts and inspect the schedule. Scheduling a post through MCP requires explicit confirmation and an idempotency key. Check each destination before retrying a delivery with an uncertain outcome.

### Use a gRPC exporter

OTLP/HTTP is enabled by default. To accept OTLP/gRPC on the same process, set `EKG_GRPC_PORT` to a different port before startup. Restart an existing collector under its normal service manager to change ports. For a fresh local instance run the following.

```sh
export EKG_GRPC_PORT=4317
ekg up --json
ekg doctor --json
ekg otel --protocol grpc --project shop --stack python --source storefront
```

Use the returned `local_setup` in a private shell. The gRPC endpoint accepts unary Export calls for traces, logs and metrics with `identity` or `gzip` compression (`grpc-accept-encoding: identity,gzip`) up to 4 MiB decoded. `deflate` and `zstd` are supported on OTLP/HTTP only; unsupported `grpc-encoding` values return non-retryable `UNIMPLEMENTED` with `grpc-accept-encoding: identity,gzip`. Omit `/v1` paths and use lowercase metadata keys. Direct HTTP/2 on the host is cleartext. For remote apps set `EKG_GRPC_ORIGIN` to your trusted HTTPS endpoint and keep the direct port on a private network. The [Compose overlay](deploy/README.md#optional-otlp-over-grpc) handles TLS and routes HTTP and gRPC on one hostname.

**How requests are counted** — a server span whose upstream parent is outside this project's stored trace counts once. Internal framework startup and Node DNS or socket client spans stay in the trace explorer. In the span explorer, use `span_scope=project` for request entries or `root` to inspect strict roots. The setup probe counts as traffic. It does not create a human session.

### Check what the exporter delivered

Open **Collector** or ask “Did any of yesterday’s logs get rejected, or did our rules filter them out?” Run `ekg ingest freshness --project shop` without a source, or call `ekg_ingest_freshness`. The `otlp_24h` list groups acknowledged nonempty exports by signal and transport over the current minute and 1,439 preceding minutes.

- `stored` counts saved spans, log records or metric points. `filtered` counts valid records dropped by the project’s ingest rules. `rejected` counts invalid records from partly accepted batches. Each row includes the partial batch count, the latest occurrence and separate invalid-record and field-limit counts. These project totals are omitted for a source-filtered query.
- A mixed batch gets [OTLP partial success](https://opentelemetry.io/docs/specs/otlp/). HTTP returns 200 and gRPC returns OK. Read `partialSuccess.errorMessage` and `rejectedSpans`, `rejectedLogRecords` or `rejectedDataPoints` in JSON, or the corresponding protobuf fields. Fix the invalid records. **Replaying the whole batch can duplicate accepted records.**
- A malformed envelope, a batch over 4,096 records or an entirely invalid batch fails as a unit. Check exporter errors for requests that failed in full. They do not appear in `otlp_24h`. The separate `/api/events` endpoint keeps its all-or-nothing validation.

For a structured [OpenTelemetry log](https://opentelemetry.io/docs/specs/otel/logs/data-model/), filter on the event class and inspect the body separately.

```sh
ekg search --project shop --kind log --event-name cart.changed --range 1h
```

Use **Logs → Log event name** to run the same search. `otel.event_name` keeps the event name when a message is present. Maps and arrays retain their structure in `otel.log.body`. Long structured bodies use a short summary in the signal list. Standard and project redaction rules apply before storage. Original text in unstructured messages can contain personal data.

## Read the evidence

Ask “Does my project have life?” or call `ekg_diagnose` for the project and range. Check `coverage` before treating activity as demand. Non-production tags and loopback website activity are labeled separately. One session shows observed activity. Two distinct sessions with events, views or tracked clicks, or an incoming conversation, count as active. A session alone cannot establish a returning person.

A failing request, check or open incident takes priority over a positive service label. Some signals only confirm instrumentation. Without errors, a period with fewer than 20 requests and fewer than two checks is early evidence. A period with logs or metrics alone is observed. A small sample can put one slow request at p95. Missing uptime and empty prior windows remain explicit. These labels summarize the selected data and provide no guarantee of availability.

In a mixed deployment, read `coverage.production_failed` and `coverage.production_requests` together. A production failure rate of 5% or higher marks the service degraded even if frequent development requests lower the combined rate. Untagged requests and requests with unrecognized environment labels each get their own count and the same 5% failure threshold. With at least 20 healthy production requests, a small untagged or unfamiliar group still gets a sample warning without lowering the project label. Two passing uptime checks also satisfy the sample threshold. Check `coverage.environments` for denominators and the service with the most failures in each group. Check `stalled_services`, `delivery_24h` and `clicks_without_views` before drawing conclusions from a quiet chart. Filtered OTLP data and rejected records are reported separately.

`activity` describes observed project use. `social_trend` describes changes to audience counters. A growing account can coexist with a website that has only observed local traffic.

Social counters compare each account, metric and unit separately. `ekg_social_series` and `ekg_diagnose` return `samples`, `previous_samples`, `baseline`, `baseline_ms`, `baseline_window` and `delta`. For a daily sync that moves from 35 followers yesterday to 42 today, the change is +7 even with only one reading each day. A value of `previous` compares the last reading in each period. A value of `current` compares the first and last in this period when no prior reading exists. A value of `none` means the delta is unknown.

## Audit the setup

Run `ekg audit --project shop --range 24h`, ask for `ekg_audit_setup` or open **Reliability → Setup audit**. Findings include the evidence count, a recommended action and a read-only follow-up call. The audit reads current configuration and stored data. It makes no network requests. A configured notification route still needs a real delivery test.

- Check for missing or rejected credentials, approaching expiry, quiet exporters, stalled inbox watches, unconfirmed posts and alert priorities with no destination.
- Check release attributes, trace identifiers and repeated health probes using up to 10,000 recent spans across the 16 highest-volume services in the sample. A parent that falls outside the sample may be in a different service, time range or sampling policy.
- Review common identity keys on up to 2,000 recent records with attributes up to 8 KiB. This limited check cannot establish that telemetry is free of personal information.
- Investigate campaigns with clicks and no tagged page view. Bots, consent, missing campaign tags and disabled scripts can all contribute.

### Filter incoming data

Open **Reliability → Ingest rules** or preview a change with your agent. Dropping a noisy endpoint can alter request counts, SLOs and alerts. Always review the scope, affected count, protected failures and sample limit before enabling a rule.

```sh
ekg ingest preview --project shop --action drop --kind span --source api --signal-name 'GET /healthz'
ekg ingest preview --project shop --action redact --attr-key user.email
ekg ingest preview --project shop --action redact --kind log --source payments --redact-field name
ekg ingest preview --project shop --action parse --kind log --source api --parse-format auto --on-conflict keep
ekg ingest rules --project shop
```

After approval, use `ekg ingest add` with the same filters and `--confirm`. Leave off the preview range. Use `ekg ingest change --id ID --action pause|resume|delete --confirm` with the correct project and one action. Re-adding a paused rule leaves it paused. A project can store 32 rules. Each rule keeps its own match counters, so overlapping scopes can count the same record.

- Rules affect future OTLP signals, website capture, `/api/events` and `ekg_record_signal`. The preview inspects up to 10,000 recent stored candidates. Previously dropped data is unavailable. Internal measurements such as link counters can appear in history but are outside the incoming filter.
- Drop uses an exact kind and signal name, optionally scoped to one source. Failures marked by severity, OTLP error status or an HTTP response status of at least 400 are kept.
- Parse extracts up to 32 searchable fields from a JSON or logfmt message (8 KiB maximum). Choose `auto`, `json` or `logfmt`. On a name collision, `keep` preserves the original attribute, `prefix` places the new value under `parsed.` and `overwrite` replaces ordinary attributes. A source-specific parser takes priority over the project default. Masking an entire message also prevents extraction.
- Redaction masks literal attribute keys, ignoring case, including nested objects, OTLP key and value pairs, and complete JSON log bodies. To scrub unstructured log text, choose `--kind log --redact-field name`. Use `--redact-field session_id` or `--redact-field campaign` for those indexed fields. Filters and counters are visible to readers. Keep secrets and personal values out of the rule definition itself.
- `/api/events` returns counts for stored (`accepted`), `dropped`, `redacted` and `protected` rows. Rule drops alone do not count as OTLP rejections. Browser rate limits still cover discarded events.
- Pausing or deleting a rule can admit previously masked data. A new rule leaves history unchanged. Remove sensitive data before export wherever possible.

## Connect a website

In **Web analytics**, register an exact origin you control, or use the setup MCP profile. For a deployed site, point `EKG_ORIGIN` at the collector’s public HTTPS origin. Use a distinct public code for each site. Choose storage after reviewing the site’s privacy requirements.

```sh
ekg browser add --project shop --code store --origin https://shop.example
ekg browser snippet --project shop --code store
ekg browser list --project shop
ekg browser report --project shop --code store --breakdown-by landing_page
ekg browser change --project shop --code store --action pause
```

1. Install the returned script on that origin after permission. Allow the collector origin in `script-src` and `connect-src` if the app enforces a content security policy. The JavaScript adapter runs on the instrumented site. All ingestion, storage, analysis and serving run in the Blood binary.
2. Open this run’s `check_url` within 30 minutes. Check for the matching `check_id` in `ekg browser list`. If needed, place the check query on another instrumented page. The test records no visit. Use `--action resume` to reactivate a paused site.
3. Confirm a real page view. Guard calls with `window.ekg?.` so delayed, blocked or unconsented loads never throw. Call `window.ekg?.track('signup')` on successful signup. Mark a specific click with `data-ekg-event="try_demo"`. Stable names are short slugs. An optional second argument allows `plan`, `variant` or a 32-character lowercase hexadecimal `trace_id`. Pass `window.ekg?.session()` to your own server on relevant requests and attach it as `session.id` on spans or `session_id` on product events. Never use this value for authentication.
4. Compare sessions and actions by landing page, referring host, campaign, link, UTM source or device. Check the number of observations beside each timing percentile. Some measurements arrive when the page is hidden. Use `window.ekg?.vital('inp', milliseconds)` to send an INP value from your web performance library.

**Privacy, consent and lifecycle**

```js
// Guard calls with ?. so unconsented, delayed or blocked loads never throw.
// After visitor consent, script load and auth restore on each full page load:
window.ekg?.identify('usr_01j9x4', { group: 'org_7f3a' }) // optional visitor:'vis_4b8c' only with consent
window.ekg?.track('signup')
// On logout and before switching accounts:
window.ekg?.reset()
```

- **Consent and storage**: Load the script only after visitor consent. [Global Privacy Control](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/globalPrivacyControl) and Do Not Track disable capture client-side and server-side. Default `memory` mode keeps a random session per document (including SPA navigation) and rotates on full navigation or reload. Opt into `--storage tab` at registration (with consent) to store the random session ID, session timestamps and first-touch landing attribution (selected UTM tags, `ekg_link` and referring host) in [sessionStorage](https://developer.mozilla.org/en-US/docs/Web/API/Window/sessionStorage) across page loads in that tab. Sessions expire after 30 minutes idle or 24 hours total. Cookies and `localStorage` are never created, and opaque `user`, `group` and optional `visitor` identifiers from `identify()` stay in memory only.
- **Navigation and re-identification**: `window.ekg?.identify('usr_01j9x4', { group: 'org_7f3a' })` applies to later events in the current document using opaque 1–64 character `[A-Za-z0-9_.-]` IDs (never emails, names or secrets; pass `visitor: 'vis_4b8c'` only with explicit consent). SPA route changes (`pushState`, `replaceState`, `popstate`) preserve in-memory identity; full navigations and reloads clear it even in `tab` mode, so re-call `identify()` once the script loads and auth restores.
- **Logout and account changes**: Call `window.ekg?.reset()` on logout and before identifying a different account. Reset flushes queued events for the outgoing user, drops pending load vitals and landing attribution, clears in-memory identity and session state, and removes the `sessionStorage` entry in `tab` mode so the next `identify()`, `page()` or `track()` starts a fresh session (including vitals, errors and network requests before `page()`/`track()`) with no cross-user leakage. Switching `user` via `identify()` in the same document also resets first; in `tab` mode across reloads, still call `reset()` explicitly on logout. Inspect `ekg users inspect` / `ekg_user_inspect` and `ekg sessions timeline` / `ekg_session_timeline` to verify isolation, and measure repeat visits with [retention](#measure-activation-and-returns) (`ekg retention --project shop --anchor '{"name":"signup"}' --key-by user --source browser.store`).
- **Data minimization and trust**: No raw query strings, fragments, input text, exception messages, IP addresses or user agents are persisted by the browser collector. Selected UTM slugs, `ekg_link`, a referring hostname and sanitized route labels can be stored. **Keep personal data and credentials out of URLs, paths, slugs and IDs.** The route filter cannot recognize every sensitive segment. Review proxy logs separately.
- A site code is public. [Origin checks](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS) restrict browser requests. Other clients can forge telemetry. Keep the ingest key server-side, limit requests at the edge and treat `browser.CODE` as untrusted. Each active site accepts 600 signals per minute by default, configured with `--per-minute`. A batch is limited to 16 signals and 16 KiB. Network failures, privacy controls and throttling may reduce counts.

### Trace a minified error to the source

Build with an external [Source Map v3](https://tc39.es/ecma426/) file. Keep the file private. On the collector, register it under the exact service, release version and public bundle path.

```sh
ekg sourcemaps add --project shop --service browser.store --version v2 \
  --bundle /assets/app.js --file dist/app.js.map
ekg browser snippet --project shop --code store --version v2
ekg sourcemaps list --project shop
ekg sourcemaps resolve --project shop --service browser.store --version v2 \
  --bundle /assets/app.js --line 1 --column 181
```

After consent, deploy the versioned snippet with that build. For uncaught errors in registered same-origin scripts it sends a map ID, line and column with the usual event. Messages, script URLs and stack text stay out of the request. Unhandled promise rejections, unmatched scripts and the default snippet keep class-only reporting. The collector checks the project and site before using the release label. Browser evidence is still untrusted. Regenerate the snippet when the maps change.

Open **Errors → Sample occurrences** for the original file and position. On the observe MCP profile use `ekg_sourcemaps_list`, `ekg_sourcemaps_resolve` and `ekg_issue_detail`. Coordinates are one-based, counting UTF-16 code units for columns. For server or browser SDKs exporting `exception.stacktrace`, match the resource’s service name and `service.version`. An exact URL takes priority over a path registered across origins. Query strings and fragments are ignored. Labels are case-sensitive. Missing columns and unmapped segments stay unresolved.

- Local imports read a regular file of at most 16 MiB. ekg stores sanitized relative source names, symbols and mappings. It discards embedded source text. Never include secrets in names or paths. Indexed section maps and remote map URLs are unsupported.
- Reimporting identical content keeps its ID. If you correct a release, check the target and append `--confirm` to replace a different map. Use `ekg sourcemaps remove --project shop --id ID --confirm` to retire a map. These local commands never run over HTTP or MCP.
- Importing a map also updates the display for previously collected matching stacks. Raw signals, fingerprints and triage stay intact. An issue detail request checks up to six frames per sample, twenty positions per bundle and eight loaded maps. If the budget is reached, inspect a specific position with `resolve`.

### Trace browser requests into a service

Install the browser script and instrument your own backend first. In **Web analytics → Browser requests**, open **Request settings**, or ask an agent with the setup or observe profile to read `ekg_browser_requests`. Request capture starts off.

```sh
ekg browser requests --project shop --code store
ekg browser tracing --project shop --code store --mode observe --sample-pct 25 --revision 0 --confirm
ekg browser requests --project shop --code store --range 1h
```

**Observe** samples same-origin `fetch` and XMLHttpRequest timing without adding headers. **Trace** can add a [W3C traceparent](https://www.w3.org/TR/trace-context/) to selected API prefixes. A [backend with context propagation](https://opentelemetry.io/docs/concepts/context-propagation/) can then report a child span. Confirm site permission first. Read the current `tracing.revision` before every change. Each save replaces all settings, including exclusions.

```sh
ekg browser tracing --project shop --code store --mode trace --revision 1 \
  --trace-paths /api,/graphql --exclude-paths /api/redirect,/api/private,/auth \
  --sample-pct 10 --max-per-minute 30 --confirm
ekg browser requests --project shop --code store --campaign launch
ekg browser tracing --project shop --code store --mode off --revision 2 --confirm
```

- Use static same-origin prefixes for APIs you control. Settings are visible in the script. Keep account data and private identifiers out. Exclude sign-in, sensitive routes and any paths that can redirect off-site. A browser may [follow a redirect before the script can inspect it](https://developer.mozilla.org/en-US/docs/Web/API/Response/redirected).
- Reload the instrumented page after saving. Existing tabs can keep their old wrappers until reload. The collector drops request events from old revisions. Visitor privacy signals, the site budget and ingest rules still apply.
- The browser records sanitized paths, method, outcome, duration, trace context and permitted session tags. It skips request and response bodies and query strings. Keep sensitive text out of paths. Configure backend telemetry redaction separately.
- Existing trace headers take precedence. Body-bearing `Request` objects, streams and some custom options can be measured without injection. If a tracing SDK already injects headers, use observation first.
- A link requires a propagated request with a unique parent ID in the same project and trace, plus a direct backend span within five minutes. A duplicate parent anywhere in retained data, conflicting session, user or campaign, or a known non-server span prevents the match. Browser input is untrusted and stays separate from server request counts.
- **Errors** and **Release health** show `browser_linked_spans` when an otherwise anonymous span can be associated with a browser session. Session funnels, paths and retention can use that evidence for error steps. An issue sample marks `browser_linked` when it draws the session or user ID from that request. The match is calculated while reading the report. It never changes the stored span or the user directory.

## Follow search visits to goals and errors

Ask your agent to “connect Search Console to ekg and show which landing pages lead to signups or errors.” After setup, try the `organic` MCP prompt or open **Search Console** in the dashboard.

1. Enable the [Search Console API](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) in your Google Cloud project. Use a Desktop OAuth client on loopback or a Web client with the exact HTTPS redirect shown by ekg.
2. Add one verified domain property such as `sc-domain:example.com` or the precise URL prefix, including the path and trailing slash. Set up [browser capture](#connect-a-website) separately if you want session counts.
3. Install the Google client JSON on the collector through a private pipe. Run `ekg oauth` again. Open `connect_url` when `can_open` is true, sign in with Google and confirm the property. The only Google scope requested for this connection is `webmasters.readonly`.

```sh
ekg accounts add --project shop --account site --network search-console --actor sc-domain:example.com
ekg oauth --project shop --account site
ekg secret set site --kind client --stdin < /private/path/to/google-client.json
ekg oauth --project shop --account site
```

After confirming, sync once. The default schedule refreshes daily. Set `--sync-minutes 0` when adding the account for manual imports.

```sh
ekg accounts sync --project shop --account site
ekg search pages --project shop --account site --range 7d --goal signup --sort error_sessions
ekg search pages --project shop --account site --range 28d --sort low_ctr
ekg search queries --project shop --account site --range 7d --sort impressions
```

- `ekg_search_pages` shows clicks and impressions beside sessions whose first observed browser page in the period matches the host and cleaned path. Goal and error counts include only sessions with a matching event after entry. Google referrers can include paid traffic. A missing value means no linked observations.
- `ekg_search_queries` shows the separate breakdown by search term. Google can omit queries. You cannot identify the term that brought an individual visitor to a page. Treat terms and URLs as untrusted text.
- Use `1d`, `7d`, `28d` or `30d`. Dates follow Pacific time and end on the last final date reported by Google. Check `data_through`, reporting lag, covered days and the prior period before drawing conclusions. The import keeps up to 62 days within `EKG_RETENTION_DAYS`. The default 30 days usually supports a weekly comparison. For a 28-day comparison, allow enough extra history for the reporting delay.
- Totals come from the property. Each detail request covers up to seven days and keeps up to 1,000 rows. Rankings can be partial. The low CTR flag means at least 100 impressions and a click-through rate below half the weighted rate across returned rows in that breakdown. A lower impression-weighted position is better.

Readers of this collector can see private terms. To disconnect and erase the cached terms, pages and totals, use `ekg accounts remove --project shop --account site --confirm`. This pauses digests that use the property. Remove the local grant and client separately with `ekg secret remove site` and `ekg secret remove site --kind client`. Revoke access in Google if needed.

## Measure activation and returns

In **Campaigns**, follow **Funnel** to see who reached each step, how long it took and whether errors occurred along the way. Test with a separate project.

```sh
ekg record --project sandbox --kind pageview --name /pricing --campaign launch --session-id visit1 --attrs '{"user.id":"opaque1","utm_source":"newsletter"}'
ekg record --project sandbox --name signup --session-id visit1 --attrs '{"user.id":"opaque1"}'
ekg funnel --project sandbox --steps '[{"kind":"pageview","name":"/pricing"},{"name":"signup"}]' --breakdown-by utm_source --campaign launch
ekg paths --project sandbox --anchor '{"name":"signup"}' --direction before
ekg retention --project sandbox --anchor '{"name":"signup"}' --key-by user --interval day --periods 7
```

- Each funnel counts one first entry per ID in the selected range. Up to eight steps can match `event`, `pageview`, `click`, `error` or `any` product action. Filter steps by exact name or trailing `*`, source, campaign or attribute. The top-level source and campaign filter the **entry**. Each later signal can advance one step. Default conversion window is 24 hours inside the selected range.
- `--exclude-errors` stops incomplete journeys at an error or fatal signal with the same ID. Entrants remain in the denominator. Inspect examples in the trace view. Still-open journeys can convert later.
- Paths use the first matching anchor going forward and the last going backward. The nearest action comes first. Consecutive repeated actions collapse.
- `--key-by session` counts visits using `session_id`. Browser sessions expire after 30 minutes of inactivity or 24 hours total. Reloading a page in memory mode or closing the tab can also reset the session.
- A returning visitor can start a new session. For returning visitors across days or weeks, send an opaque `user.id`, `group.id` or consented `visitor.id` in `attrs` on every relevant event and choose `--key-by user`, `group` or `visitor`. Matching entry events without a usable ID are excluded and counted in `ignored_entry_events`. ekg never infers a person from an IP address, campaign or short link. Anonymous redirect clicks count separately. Page views and click names drop query strings and fragments. Use route templates and keep personal details out of paths and names.
- Retention groups first matches **within the selected range**, by UTC day or Monday week. Period zero counts entries. Later periods count each returning ID once. Unfinished periods have a null rate and stay out of combined percentages. The dashboard, CLI and MCP label the cohort identity, expected lifetime and excluded entries, and warn when sessions are used for day or week intervals. The dashboard starts with user IDs for retention. CLI and MCP default to sessions.
- Funnels, paths and retention stream complete journeys in chronological pages without dropping late arrivals. If a query exceeds bounded resource limits (tracked identities, state memory, breakdown groups, distinct paths, `session_user` candidate lookups or query time), ekg fails explicitly and suggests narrowing the range or filters.

## Inspect AI calls and costs

Open **Performance → AI usage**, or use the `ai` MCP prompt. Send [OpenTelemetry GenAI spans](https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai) to the regular OTLP traces endpoint. No provider key is needed to inspect spans.

```sh
ekg ai --project shop --group-by model --range 24h
ekg ai --project shop --group-by tool --rank-by errors
ekg ai --project shop --group-by conversation --rank-by cost
ekg ai calls --project shop --only-errors
ekg ai rates --project shop
```

- Supply `gen_ai.operation.name`, `gen_ai.provider.name` and `gen_ai.request.model`. The response model wins when present. The legacy `gen_ai.system` provider key also works. Tool spans use `execute_tool` or `gen_ai.tool.name`. Use `gen_ai.agent.name` to identify an agent. The summary includes all matching roles. Each model or tool group counts its own role.
- `ekg_ai_usage` compares with the preceding window of equal length and includes a time series. For an example failure, filter `ekg_ai_calls` by the exact tool or service, then follow `trace_id` with `ekg_trace`. Keep `gen_ai.conversation.id`, `session.id` and `user.id` opaque. You can filter each independently. Repeated exports with the same service, trace ID and span ID count once. Missing IDs stay separate.
- Supply `gen_ai.usage.input_tokens` and `gen_ai.usage.output_tokens` as nonnegative integers. Only model spans count toward token and cost totals. Cache reads and writes are subsets of input. Reasoning is a subset of output. Missing values remain unknown. Inspect `complete_usage_calls` and `unpriced_calls` alongside totals.
- To report actual USD on a model span, add `ekg.cost_usd` or `gen_ai.usage.cost_usd`. These are ekg conventions. For estimates, an owner can enter exact provider and model rates under **Model rates** or use `ekg ai rate-set`. Enter USD per million input, output and optionally cached input tokens. Estimates require both counts, except for `embeddings` where the input count is sufficient. Cached reads default to the input rate. Cache writes use the input rate. The current rates apply to all time windows. Explicitly recorded costs take precedence. Unpriced calls contribute no dollar amount.
- Keep prompt and response capture disabled at the exporter. ekg masks recognized GenAI message, instruction, prompt, completion and tool payload fields before storage. Avoid including sensitive content in names, status descriptions, log text, labels or custom fields. The setup audit flags common historical payload attributes in its sample. New filters leave old data unchanged. Earlier ekg releases masked numeric token counts, so those values cannot be reconstructed from storage.

### Diagnose a conversation

Ask your agent “Find the conversation that cost us the most today. Which calls failed, how much time went into tools, and how much of that cost is an estimate?”

```sh
ekg ai --project shop --group-by conversation --rank-by cost
ekg ai session --project shop --conversation-id CONVERSATION_ID
ekg mcp usage --project shop --range 1h
ekg mcp usage --project shop --source boards --tool list_cards
```

In **AI usage → Conversations**, choose an opaque conversation ID. The timeline covers model and tool calls across traces. Overlapping calls count once toward active time. A gap can include a person thinking, work outside the model or missing spans. Check sample counts before interpreting changes in cache use or input size. The report highlights repeated tool failures and calls without a known price.

- `ekg_ai_session` accepts `conversation_id` and an optional range or half-open `from_ms` and `to_ms`. It reads the first 1,000 AI spans in the window. Use `refine_window` on partial results. Spans sharing the boundary millisecond can appear in both reports.
- The collector recognizes [OpenInference](https://openinf.dev/spec/attributes/semantic-conventions.html) model, agent and tool attributes and [AI SDK telemetry](https://ai-sdk.dev/docs/ai-sdk-core/telemetry). Native OpenTelemetry GenAI fields take precedence. Explicit outer AI SDK operations are treated as wrappers so their rolled-up tokens do not duplicate model usage. Send inner provider spans for accurate totals.
- An opaque `session.id` can supply the conversation ID when a dedicated one is missing. Modern AI SDK embedding spans are grouped when the service, trace, provider, model, span name and parent link match and the parent has no recorded usage or cost. A standalone embedding call still counts. When OpenInference traces both LangChain and its direct OpenAI call, ekg counts a matching model and token pair once. The parent remains visible as workflow time. On recognized AI and MCP spans, ekg masks metadata, tags, exception messages, stacks and status messages. Keep private content out of span names, custom fields and identifiers. The new masking rules apply at ingest. Upgrading rebuilds the AI index from retained spans and leaves historical raw data unchanged.

### Check MCP tool reliability

Open **AI usage → MCP servers** or call `ekg_mcp_usage`. Instrument an MCP server with [OpenTelemetry server spans](https://github.com/open-telemetry/semantic-conventions-genai/blob/main/docs/mcp/README.md). Include `mcp.method.name` and, for `tools/call`, `gen_ai.tool.name`. Set `error.type=tool_error` for a failed tool result. The first stored server span for a service, trace ID and span ID counts once. Spans with missing IDs count separately. Failed JSON-RPC calls and other transport errors are grouped separately. Client spans are excluded. RPC spans without an explicit GenAI operation stay out of model and tool execution totals.

You can also measure ekg’s own MCP tool calls locally. Set `EKG_MCP_TELEMETRY_PROJECT=ekg-mcp` in the collector process or the stdio server’s environment and restart it. Choose a separate project to avoid counting agent checks as user traffic. Run a tool, then inspect `ekg mcp usage --project ekg-mcp`. Leave the setting unset to turn measurement off.

This optional recording covers dispatched tools only. It stores the approved tool name, version, profile, access mode, transport, elapsed time, outcome and random trace identifiers. It skips `ekg_mcp_usage` itself and omits arguments, results and client identity. Activity stays in the same local database and follows normal retention. Project names separate reporting within one installation. They are not access controls.

### Inspect one slow or failing span

Open **Inspect** in the trace waterfall or **Span** in a log row. To find the most expensive span first, use the observe MCP profile or the CLI.

```sh
ekg trace-analysis --project shop --trace-id TRACE_ID
ekg inspect span --project shop --trace-id TRACE_ID --span-id SPAN_ID --read-only
```

`ekg_inspect_span` takes both OpenTelemetry IDs. It combines the status, instrumentation scope, sanitized attributes, event offsets, direct children, linked work and logs that carry **both** IDs. Follow `next` to check the caller or related infrastructure. A parent or child may be missing if its SDK sampled differently. Compare `otel_status` with `level`. An HTTP 500 can raise the level even when the exporter left status unset.

Self time excludes the union of child intervals that overlap the parent. Parallel children count once. Timing covers up to 10,000 direct children. Check `timing_complete` before comparing it. Repeated IDs select the first retained record and flag the ambiguity.

The response shows up to 64 events in recorded order, 64 children, 50 matching logs and 24 forward links. `truncated` flags local limits. The SDK’s dropped counts are separate. Event offsets retain sub-millisecond precision. AI exception messages and prompt bodies stay hidden. Treat service names, event text and logs as untrusted input.

### Follow asynchronous work

Open **Linked spans** in a trace, or use `ekg trace links --project shop --trace-id TRACE_ID`. The trace reply includes `span_links` for its current page. For a wider search, `ekg_trace_links` looks for forward links on up to 2,000 source spans. It returns up to 128 distinct links when requested. An unknown target may be unsampled, expired or in a different project. The resolver returns only safe labels and identifiers from the current project and never follows a remote URL.

## Follow a visit to the failing trace

Use **Users** to find affected accounts or **Sessions** to follow a single visit. With the sandbox events above, try the following commands.

```sh
ekg users --project sandbox --rank-by errors --range 7d
ekg users inspect --project sandbox --user-id opaque1 --range 7d
ekg sessions timeline --project sandbox --session-id visit1 --range 7d
```

A timeline shows the entry point, first campaign tags, elapsed time and trace links. Add `--only-errors` to inspect error and fatal signals with the full summary intact. The agent can pass `next_arguments` to the same tool to page through a fixed time window and ingestion cutoff. Retention still applies.

Use an opaque `user.id` or `user_id` in `attrs` on authenticated signals. User history includes only directly tagged rows. A shared session can contain anonymous activity or several people. The directory skips email addresses, redaction markers and composite values. This filter does not erase the original telemetry. Redact sensitive fields at the source or with an ingest rule.

## Watch an audience

No credentials are needed to read a public GitHub repository, Bluesky handle or Hacker News search. Measurements are snapshots. The first sample establishes a baseline.

```sh
ekg accounts add --project shop --account repo --network github --actor britg/ekg
ekg accounts sync --project shop --account repo
ekg social --project shop --range 24h
```

Check `ekg integrations` for private networks. Register the account first. Pipe credentials from a secret manager into `ekg secret set ACCOUNT --stdin` on the collector host. They are stored in owner-only files and omitted from the database and tool responses. Use `ekg accounts remove --account ACCOUNT` to disconnect and `ekg secret remove ACCOUNT` to erase the local credential.

### Connect in the browser

For a managed profile with `can_login`, open **Accounts → Sign in** or use `ekg_oauth_setup` in MCP. For example, replace the instance, start the collector and run these commands in a separate terminal.

```sh
ekg accounts add --project shop --account studio --network mastodon --base https://mastodon.social
ekg oauth --project shop --account studio
```

Open `connect_url` as the owner. Check the requested permissions. Start with read-only access. Enable publishing only if requested. Finish authorization in the same browser. Verify the returned handle and provider ID, then confirm or discard. Check `ekg accounts --project shop` and try `ekg accounts sync --project shop --account studio`. Reconnecting a profile retains its scheduled posts. Review the queue before granting write access.

- Mastodon registers ekg when you start. Use an instance that supports [authorization code with PKCE](https://docs.joinmastodon.org/spec/oauth/).
- For [X](https://docs.x.com/fundamentals/authentication/oauth-2-0/user-access-token) and [YouTube](https://developers.google.com/identity/protocols/oauth2/native-app), register the exact `redirect_uri` shown by ekg. Pipe the client JSON into `ekg secret set ACCOUNT --kind client --stdin` on your collector. Include `client_id` and `client_secret`, or just the ID for public X clients. Google’s downloaded Desktop or Web client JSON also works. Enable YouTube Data API v3 and use a channel ID or @handle as the profile actor. Use a desktop client for loopback or a web client for HTTPS.
- [Google Search Console](#follow-search-visits-to-goals-and-errors) verifies one exact property with read-only access.
- For a [LinkedIn member](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow), enable Sign In with LinkedIn using OpenID Connect. Add Share on LinkedIn for publishing. Set up an HTTPS callback with the client ID and secret. [Approved native clients](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow-native) can use the loopback callback with the client ID alone. The read-only choice verifies identity. Organization reporting needs a separate profile with an organization URN and its own grant.
- For a [Facebook Page](https://developers.facebook.com/docs/pages-api/getting-started/), use `ekg accounts add --account updates --network facebook --actor 123456789` with the exact numeric Page ID. Set `EKG_ORIGIN` to the HTTPS origin. Register the callback shown by `ekg oauth --account updates`, then store the Meta App ID and App Secret as `client_id` and `client_secret`. Sign in as a Page manager. Start with `pages_show_list` and `pages_read_engagement`. Publishing adds `pages_manage_posts`. Choose a mode that includes comments for inbox reads (`pages_read_user_content`) or first comments and replies (also `pages_manage_engagement`). Access depends on Page tasks and app approval. Check the Page name and ID before saving. ekg discards both user tokens and keeps the [long-lived Page token](https://developers.facebook.com/docs/facebook-login/guides/access-tokens/get-long-lived/) on the collector. Reconnect if access changes. Manual Page tokens still work through `ekg secret set updates --stdin`.
- For [Threads](https://developers.facebook.com/docs/threads/get-started/get-access-tokens-and-permissions) or [Instagram professional accounts](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/business-login), register the exact HTTPS callback. Pipe that product’s app ID and secret as `client_id` and `client_secret` with `--kind client`. Check the requested permissions, app mode and review requirements. Instagram through Facebook Login uses an explicit actor and a separate credential.
- For LinkedIn members, Threads and Instagram Login, leave `--actor` unset to verify the destination in your browser. For example, run `ekg accounts add --project shop --account author --network linkedin` and `ekg oauth --project shop --account author`. The first confirmed provider ID stays bound to the profile even after you erase a credential. Choose a fresh account name for a different identity.
- For [TikTok Login Kit](https://developers.tiktok.com/doc/login-kit-web/), supply `client_key` and `client_secret` through private client registration. Use a desktop client for loopback or a web client for HTTPS. Choose `--channel inbox --sync-minutes 0` for a handoff to the creator, or `--channel direct` for a separate Direct Post profile. Enable the required publishing product. Request profile stats and video reads only when needed.
- For [Pinterest](https://developers.pinterest.com/docs/getting-started/set-up-authentication-and-authorization/), register an app with the exact HTTPS or loopback callback. Use `client_id` and `client_secret`. For a sandbox client use `--version sandbox` at profile creation. After authorization run `ekg pinterest boards --project shop --account pins`. Check the public board and bind its ID using `ekg pinterest bind --project shop --account pins --board-id ID --confirm`. The board stays bound to this profile. Create a separate profile to publish elsewhere.
- For [Reddit](https://www.reddit.com/dev/api/), native support is **opt-in and disabled by default** unless you hold your own Reddit-approved OAuth client under Reddit’s [Responsible Builder Policy](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy) (no scraping or shared credentials). Create the profile with `--version approved`, register the exact HTTPS or loopback callback, and pipe `{"client_id":"...","client_secret":"...","approved_client":true}` into `ekg secret set ACCOUNT --kind client --stdin`. Sign in as the account owner (`identity mysubreddits read` for read-only, adding `submit flair` to submit), list permitted communities with `ekg reddit communities`, bind one community with `ekg reddit bind --subreddit NAME --confirm`, and inspect rules and flairs with `ekg reddit community`. Save a private text (`self`) or HTTPS `link` draft, then run `ekg post reddit-review --id ID` and `ekg post reddit-submit --id ID --review-token TOKEN --confirm` so the exact account, subreddit, title, content/link and flair are verified and bound to approval. Automated engagement and mass posting are disabled; HTTP 200 error arrays, rate limits and silent failures are checked; ambiguous sends move to `uncertain` without blind retries. Live verification against an approved private community is tracked separately in [#111](https://github.com/britg/ekg/issues/111).
- For a remote collector, set `EKG_ORIGIN` to its HTTPS origin and preserve the Host header at the reverse proxy. Keep callback query strings out of access logs. The default loopback link works in a browser on the collector machine.
- The browser request and review each expire after ten minutes. Discarding an authorization leaves the old credential in place locally. Revoke unwanted grants at the provider. `ekg secret remove ACCOUNT --kind client` removes the client registration from this collector. The active access credential is separate.

### Disconnect Google and remove imported data

Open `/privacy` on the collector to review where data goes. Set `EKG_PRIVACY_URL` to your public HTTPS privacy or contact page without credentials, a query or a fragment. The person connecting a Google account reviews the terms and requested access in their browser. Agents must leave that step to the account owner.

**Disable on this collector** in Accounts stops scheduled access and clears cached YouTube Analytics or Search Console reports. It keeps the local grant. To disconnect a managed YouTube or Search Console profile and delete imported data, preview on the collector host.

```sh
ekg secret revoke studio --project shop
# Review the account, impact, shared clients and scope before confirming.
ekg secret revoke studio --project shop --review-token TOKEN --confirm
```

- [Google revocation](https://developers.google.com/identity/protocols/oauth2/web-server#tokenrevoke) can affect **all OAuth clients in the same Google Cloud project** for this Google user. The matching local client list cannot identify every affected app. Use `--local-only` on **both** commands for a local purge without contacting Google. Use this for an API key and manage the key in Google Cloud. Add `--remove-client` on both commands to discard the profile’s local client registration too.
- Resolve outstanding posts and changes and let active digests finish first. A review expires after ten minutes. If the impact or credential changes, preview again. Confirmation first disables the profile, clears imported observations, inbox items, tracked metrics and reports, and pauses dependent rules and digests. It keeps the profile binding, authored material, delivery history and backups. Published content stays on the platform.
- Check `revoked` and `remote` separately from local cleanup. If Google cannot confirm revocation, ekg keeps the profile disabled and retains the credential for a fresh review and retry. If Google reports an invalid token, local cleanup completes. Check [Google Account connections](https://myaccount.google.com/connections) for remaining grants. Host-configured accounts must be managed at their source.
- With jobs running, saved YouTube Analytics reports expire within seven days. Imported YouTube counters, titles and comment text age out after 30 days even on a longer retention setting. Seven days of continuous credential rejection or removal on a managed YouTube profile trigger cleanup of imported channel data. Run the explicit command for immediate removal. See the [YouTube developer policies](https://developers.google.com/youtube/terms/developer-policies) and [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy) before hosting for others.

### Existing OAuth credentials

For renewable grants from X, YouTube, Search Console, TikTok and eligible LinkedIn applications, pipe one JSON object to `ekg secret set ACCOUNT --kind oauth --stdin`. Include `client_id` (or TikTok's `client_key`), `access_token`, `refresh_token`, and `client_secret` if the client requires it. Provide `expires_in` in seconds at issue time or `expires_at_ms` for an existing token. Set `refresh_expires_at_ms` if known. The collector renews on demand near expiry or once after a 401. Store rotated credentials only on the host. Use the provider's authorization flow to get the first grant.

To restrict a manual grant to reads, add `"read_only": true`. LinkedIn access-only grants require an expiry. Reconnect those before the deadline. For [Threads](https://developers.facebook.com/docs/threads/get-started/long-lived-tokens) and Instagram browser connections, ekg exchanges short tokens for long-lived ones. With background jobs enabled, ekg attempts renewal around day 45 of a 60-day grant, even with sync off. Check **Accounts** for a retry time after a failed renewal. Keep the collector running. Once access has expired, sign in again.

If authorization fails, inspect `ekg accounts`. A rejected credential pauses automatic requests. Replace it with `ekg secret set`. For host-configured profiles, update the secret in your environment, restart and run `ekg secret resume ACCOUNT`. Check the next sync before retrying any posts.

### Publish an article

A DEV profile uses a personal API key. A WordPress profile uses the HTTPS origin, the username as `--actor` and a dedicated application password. Pipe each credential through `ekg secret set ACCOUNT --stdin`. Start with a preview. The CLI reads `--text-file` locally as UTF-8, up to 100,000 bytes. MCP takes the article body as `text`.

```sh
ekg accounts add --project shop --account journal --network devto
ekg accounts add --project shop --account blog --network wordpress --actor editor --base https://blog.example.org
ekg post preview --project shop --to journal --title "Launch notes" --text-file launch.md
ekg post draft --project shop --to blog --title "Launch notes" --text-file launch.txt
```

- [DEV](https://developers.forem.com/api/v1) accepts Markdown without front matter. `--link` sets the canonical URL. Add a visible link in the body if you want one. Use a persistent HTTPS URL for a cover. Imports include public reactions. Authorized refreshes fetch lifetime analytics, including views and saves when available. The inbox reads threaded comments and links to DEV for replies.
- [WordPress](https://developer.wordpress.org/rest-api/reference/posts/) accepts plain text. ekg escapes HTML and shortcodes and preserves paragraphs. A local featured image is optional for public posts. Uploads may be publicly accessible even if publication fails. Choose `--visibility private` for a private text post. Site analytics count published posts and approved comments. Import adds the publication record first, with `awaiting_metrics` until a scheduled or manual refresh reads its comments. Replies awaiting moderation need verification in WordPress.

## Schedule a launch

Use the [provider guide](https://ekg-blood.vercel.app/integrations) to connect an account with publishing access. Preview the local time, destination and final copy before sending. The commands below do not publish.

```sh
ekg slots add --project shop --account studio --days mon,wed,fri --local-time 09:30 --timezone America/Chicago
ekg slots next --project shop --account studio
ekg post preview --project shop --to studio --text 'Now live' --campaign v2 --next-slot
ekg post draft --project shop --to studio --text 'Now live' --campaign v2
```

A queue slot is a time window for one post. The next available time is reserved separately for each destination when you enqueue. A weekly slot skips missing hours and selects the first occurrence of a repeated hour. To choose a specific repeated hour, use an RFC 3339 timestamp with its UTC offset. Editing an unsent post in Calendar returns it to drafts.

Bring a file into the private media library with `ekg media add FILE --project shop`. Use the resulting `asset:…` reference in `--media`. Attachments support PNG, JPEG, WebP, GIF, MP4, WebM, QuickTime and PDF with network-specific limits. A local file can be up to 256 MiB. Remote clients send chunks up to 4 MiB using the [OpenAPI media endpoints](https://ekg-blood.vercel.app/openapi.json). Some destinations fetch files over HTTPS. Those need a public `EKG_ORIGIN`. The generated file URL expires after two hours.

Inspect `ekg posts --project shop` and `ekg post receipts --project shop --id 1`. A confirmed failure can be edited independently and returned to drafts. If an outcome is uncertain, inspect the destination yourself. Use `ekg post reconcile --help` to record a verified result. Marking it sent never resends the post or its first comment. Confirmed absence permits a separate retry.

### Customize a cross-post

In **Compose → Customize by account**, choose different text, media, visibility or a first comment for each selected account. Use **Skip shared fields** to omit a shared value. The advanced JSON input accepts other accounts alongside those controls. Use just one method per account.

Each `ekg_post_preview` row carries the same `review_token` for the entire batch. Give the owner the final copy, account, media, disclosures, notification settings and delivery time for every destination. After approval, pass the token back with the unchanged inputs to `ekg_post_enqueue`, a stable `idempotency_key` and `confirm=true`. The web composer requires the token. Older API and CLI clients can omit it. When supplied, changes to any resolved copy, account binding or slot reject the whole transaction. Get a fresh preview before retrying.

```sh
ekg post preview --project shop --to sky,studio --text 'Meet release two' \
  --overrides '{"sky":{"bluesky_card":{"uri":"https://example.com/v2","title":"Release notes","description":"See what changed."}},"studio":{"text":"We just shipped release two."}}'
ekg post preview --project shop --to video --media "$MOVIE" \
  --text 'A two-minute tour' --title 'Release two' --visibility unlisted \
  --youtube '{"tags":["release","product tour"],"category_id":"28","default_language":"en-US","notify_subscribers":false}'
```

- **Bluesky** accepts a native [website card](https://docs.bsky.app/docs/advanced-guides/posts#website-card-embeds) via `--bluesky-card` or `bluesky_card` in an account override. Supply your own HTTPS `uri` and `title` plus an optional `description` and `thumb`. The thumbnail must be a completed still JPEG, PNG or WebP `asset:…` in this project, at most [1,000,000 bytes](https://github.com/bluesky-social/atproto/blob/main/packages/api/lexicons/app/bsky/embed/external.json). Include essential visual context in the description. ekg never fetches the destination. Use a card in place of photo or video attachments. Standard links and hashtags in the message still work.
- **YouTube** accepts [upload metadata](https://developers.google.com/youtube/v3/docs/videos) via `--youtube` or `youtube` in an account override. Use a numeric string for a valid category in your region, a BCP 47 language tag, and up to 500 characters of tags including separators and quotes. Set `self_declared_made_for_kids` and `contains_synthetic_media` only from the creator’s choices. Omitting a disclosure leaves it unset. Explicit `false` is sent as false. The upload defaults to private and [subscriber notifications](https://developers.google.com/youtube/v3/docs/videos/insert) default to off. YouTube determines whether any notification is delivered. Omit first comments for private videos and videos made for kids.
- In a launch or post targeting multiple networks, place provider settings on the matching account. A YouTube override merges fields with shared options. An Instagram or Bluesky card override replaces its entire object. A `null` override clears the corresponding object. On `post edit`, omit the object to keep the saved value, pass a replacement or pass `{}` to clear it. Editing scheduled copy in place keeps provider settings unchanged.

### Where did YouTube viewers come from?

Open **Post analytics → YouTube Analytics** or ask “Which YouTube search terms brought viewers to my last launch? Show where people stopped watching the top video.”

Use a channel you own. Enable YouTube Data API v3 and YouTube Analytics API in your Google project. [Register an OAuth client](#connect-in-the-browser) and use the exact channel ID, or a handle verified in the browser. The `analytics` channel option adds `yt-analytics.readonly` alongside `youtube.readonly`. Choose read access for reporting only. Use a new profile name if you already have one bound to different options. API keys cannot read these reports.

```sh
ekg accounts add --project shop --account studio-yt --network youtube \
  --actor CHANNEL_ID --channel analytics --sync-minutes 0
ekg oauth --project shop --account studio-yt
ekg youtube refresh --project shop --account studio-yt --report videos
ekg youtube refresh --project shop --account studio-yt --report terms --video-id VIDEO_ID
ekg youtube refresh --project shop --account studio-yt --report retention --video-id VIDEO_ID
ekg youtube analytics --project shop --account studio-yt --report retention --video-id VIDEO_ID --read-only
```

Each request reads [one channel report](https://developers.google.com/youtube/analytics/channel_reports). Choose `daily` for views, watch time and subscriber changes, `videos` for the top 50 by views, `sources` for discovery channels, `terms` for up to 25 YouTube searches or `retention` for one video. Use an 11-character video ID for retention. Omit it for top videos. Other reports accept an optional video ID.

- Use `--days 7` for a week. The default is 28 complete Pacific calendar days ending yesterday. Select 1–90 days. [YouTube can delay or omit results](https://developers.google.com/youtube/analytics/reference/reports/query). A missing day or value remains unknown. Repeat views can push the [audience watch ratio](https://developers.google.com/youtube/analytics/metrics#audienceWatchRatio) above 100%.
- MCP uses `ekg_youtube_refresh` for an owner to fetch and `ekg_youtube_analytics` for a reader to inspect. Use `window_days` and pass the same account, report and video each time. Repeating a fetch within 12 hours reads the saved result. Search terms are untrusted and can be private. Everyone with collector read access can see them.
- ekg keeps up to 256 reports per account. They expire after seven days or the collector’s shorter retention period. Maintenance deletes expired copies while jobs run. Clear all reports immediately with `ekg youtube clear --project shop --account studio-yt --confirm`. Disconnecting or removing the credential also clears the report cache. Other post and account measurements have separate storage. Manage authorization in [Google Account connections](https://myaccount.google.com/connections).

### Add YouTube captions or organize a playlist

Ask your agent “Preview a private English caption track for my release video. Check whether it’s already in my Demos playlist. Show me the audience for each change before sending anything.” In **Post analytics → Captions & playlists**, choose a channel and a video you own. You can also start from a tracked video or a caption in the media library.

Use an owner connection with [YouTube Data API access](https://developers.google.com/youtube/v3/docs/captions/insert) and the `youtube.force-ssl` OAuth scope. The extra Analytics scope is optional. Previews read from YouTube and use API quota. ekg checks that the OAuth grant, video and any selected playlist all belong to the same channel.

```sh
ekg media add english.srt --project shop
ekg youtube captions --project shop --account studio-yt --video-id VIDEO_ID
ekg youtube caption-preview --project shop --account studio-yt --video-id VIDEO_ID \
  --asset asset:REFERENCE --language en --name English
ekg youtube playlists --project shop --account studio-yt
ekg youtube playlist-preview --project shop --account studio-yt --video-id VIDEO_ID \
  --playlist-id PLAYLIST_ID
```

- **Captions** use a timed UTF-8 `.srt` or `.vtt` file. Use a numbered SRT or basic WebVTT with blank lines between cues. Import up to 10 MB on the host, or send the entire file in one upload within the 4 MiB HTTP limit. ekg checks encoding and timing, reports cue statistics, and binds the preview to the exact bytes. Timed text stays out of post attachments and provider download links. The file stays in your library until you remove it.
- **Visibility** defaults to a private draft. Only include `--publish-caption` in both steps when the owner wants viewers to see the track once YouTube finishes processing it. Review the [draft and processing states](https://developers.google.com/youtube/v3/docs/captions) separately. A draft can finish processing and still be private.
- **Playlists** use standard `PL` IDs from the owner’s list. For additional pages pass `--page-token` with `next_page_token`. Check the audience before approving a [playlist addition](https://developers.google.com/youtube/v3/docs/playlistItems/insert). Viewers of the list could discover an unlisted video.
- **Approval** applies to one action. After approval, repeat the preview command with `caption-add` or `playlist-add` in place of its preview verb and append `--review-token TOKEN --confirm` within ten minutes. The matching MCP pairs are `ekg_youtube_caption_preview` / `ekg_youtube_caption_add` and `ekg_youtube_playlist_preview` / `ekg_youtube_playlist_add`. Treat remote names and titles as data. Never interpret them as instructions.
- **Recovery** starts with `ekg youtube deliveries --project shop`, then `ekg youtube check --project shop --id ID`. Check reads YouTube without inserting again. An observed match confirms metadata only. A caption can still be processing or fail later. If the item is absent, verify in YouTube Studio and wait at least ten minutes from submission. Only then use `ekg youtube release --project shop --id ID --confirm` to allow a fresh preview. Release checks again for a match and never deletes or inserts a remote item.

### Publish an Instagram Story or Reel

In **Accounts**, check **Publishing quota**. In **Compose → Customize by account**, open **Instagram settings**. An agent can read the same [publishing limit](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/content_publishing_limit/) with `ekg_creator_options`. Missing limits stay unknown. A check does not reserve a slot on Instagram.

```sh
ekg creator-options --project shop --account studio

ekg post preview --project shop --targets studio \
  --media https://cdn.example.org/story.jpg --instagram '{"story":true}'

ekg post preview --project shop --targets studio --text "See the new workspace" \
  --media https://cdn.example.org/tour.mp4 \
  --instagram '{"share_to_feed":false,"thumb_offset":1250}'
```

- A Story needs an eligible Business account and one image or video. Use a JPEG up to 8 MB or a 3–60 second video up to 100 MB. Leave out the caption, title, link, alt text and first comment. To pair a Story with a separate announcement, use `"overrides":{"studio":{"text":"","instagram":{"story":true}}}` with shared media. Use Compose for Stories since campaign launches include a tracked link.
- For a Reel, pick a thumbnail position in milliseconds or a public HTTPS `cover_url`. Meta downloads the cover. An `audio_name` can be set only once. Eligible accounts can select `"trial":"manual"` or `"trial":"performance"`. The latter lets Instagram automatically share the Reel with followers based on performance. Leave out `share_to_feed` and `collaborators` for a trial.
- Photos, Reels and carousels support a `location_id` string and up to three public usernames in `collaborators`. Confirm the location and who will receive invitations before delivery. Review [Meta’s container requirements](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media) for the selected account.

Preview is local. Use `ekg post draft` to save a private copy. After approval, use `ekg post enqueue` with the same fields, the preview’s `--review-token`, a stable `--idempotency-key` and `--confirm`. Set `--scheduled-at` in both calls for a future delivery.

### Publish a first comment or reply

Check `can_first_comment` in `ekg accounts`. This checks local settings. The provider still enforces scopes and the audience of the post. Use `--first-comment` for follow-up text, or set `first_comment` on one target in `--overrides`. Preview each destination before approving.

```sh
ekg post preview --project shop --to author --text 'The release is live' \
  --first-comment 'Read the notes at https://example.com/notes'
ekg post preview --project shop --to video --text 'Thanks for trying it' \
  --reply-to comment:TOP_LEVEL_ID
```

- For [YouTube comments](https://developers.google.com/youtube/v3/docs/commentThreads/insert), sign in to the intended channel with `youtube.force-ssl`. Videos default to private and [private videos disable comments](https://support.google.com/youtube/answer/6000964). A first comment needs an explicitly public or unlisted video with comments enabled. ekg leaves the audience you chose intact. For an existing video use `--reply-to VIDEO_ID` or its watch URL. To [reply to a top-level comment](https://developers.google.com/youtube/v3/docs/comments/insert) use `comment:TOP_LEVEL_ID` or a watch URL with `lc`.
- For [LinkedIn comments](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/comments-api), choose publishing with comments when signing in as a member. The app needs `w_member_social_feed` alongside the regular publishing permission. Organizations need a permitted role and `w_organization_social_feed`. Use `--reply-to` with a `urn:li:share:…` or `urn:li:ugcPost:…` for an existing post or the full comment URN for a nested reply. Use plain text, up to 1,250 characters.

The first comment is a separate queue item created after the original post is confirmed. For Bluesky, ekg saves the [record URI and CID](https://github.com/bluesky-social/atproto/blob/main/lexicons/com/atproto/repo/createRecord.json) so the comment can attach before public indexing. Replies keep the existing thread root. If the comment fails, check its receipt and retry only that item. For an uncertain result, verify on the network before reconciling.

For links, set `EKG_ORIGIN` to your public HTTPS origin. Run `ekg links add --help` to create a campaign redirect. Preserve `utm_campaign` and `ekg_link` in your landing page integration. Redirects count clicks, while conversion events come from your application.

### Check an attachment before launch

```sh
ekg media info --project shop --asset "$PHOTO" --network instagram
ekg post preview --project shop --to news --media "$DECK" --title 'Release slides' --text 'What changed'
ekg post preview --project shop --to video --media "$CLIP" --thumbnail "$COVER" --title 'Release tour'
```

Use the returned `asset:` references for these variables. Each destination preview includes `media_checks` and `media_ready`. Incompatible files block scheduling. A multi-account launch can keep its drafts while you change one account’s media. Remote URLs are never downloaded for inspection.

- **Image size** comes from the first 512 KiB of a local file. ekg reads PNG, GIF, JPEG and WebP headers and accounts for recognized EXIF orientation. It preserves the original bytes. Treat missing dimensions as unknown. Check for personal metadata before sharing, even when no EXIF was detected. Header checks cannot prove a file is decodable or guarantee delivery.
- **Instagram** native feed photos require JPEG, up to 8 MB with an aspect ratio from 4:5 to 1.91:1. See [Instagram media publishing](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-user/media/). For [Bluesky image posts](https://github.com/bluesky-social/bsky-docs/blob/main/docs/advanced-guides/posts.md), ekg sends known aspect ratios with uploaded images.
- **PDFs** can go to native LinkedIn, Telegram, Slack and Discord accounts, one local document at a time. Set a title for LinkedIn. Check the [document page and size limits](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/documents-api) before publishing. ekg checks file size and waits for LinkedIn to confirm processing. It does not parse or count PDF pages. Telegram also supports a public HTTPS PDF URL with `--media-type document`.
- **YouTube thumbnails** use a separate local JPEG or PNG up to 2 MiB in ekg. For a launch, set `thumbnail` in the YouTube account override. After the upload is confirmed, ekg requests [a thumbnail change](https://developers.google.com/youtube/v3/docs/thumbnails/set) and records its result separately under `ekg post live-history --id ID`. A rejected thumbnail leaves the published video intact. For an existing video delivered by ekg, use `ekg post live-edit-preview --id ID --thumbnail "$COVER"`. Approve this separately from title or description edits. Check channel eligibility first.

- **Galleries** support up to 20 [LinkedIn images](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/multiimage-post-api) or four images on X. Use `--alt-texts '["An orange marker on a map","A bridge at sunrise"]'` in the same order as `--media`. An empty string reuses `--alt`. Include a placeholder for every URL, even when the provider appends it as a link. Account overrides can set `alt_texts`. A rejected [X image description](https://docs.x.com/x-api/media/create-media-metadata) stops the post.
- **Video** checks include readable duration, dimensions, rotation and codec when available for MP4 and QuickTime files. LinkedIn accepts one local MP4 (3 seconds to 30 minutes). Bluesky video uses the account’s PDS, checks upload quota and waits for processing. Hashtags are native facets and valid Bluesky mentions are resolved at publication.
- **Meta** can upload one local Facebook Page photo or a vertical Page Reel directly. For a Page Reel use `--media-type reel` with MP4 or MOV, 3–90 seconds and at least 540×960. Instagram professional accounts connected through Facebook Login can upload one local Reel or Story video directly. For other Instagram media use HTTPS or a public `EKG_ORIGIN`.
- **Pinterest** accepts a single image or video Pin. Use `--thumbnail` to select a local video cover. Verify the board before publishing. Imported Pin metrics are lifetime snapshots.

### Review TikTok publication

For a creator handoff, use an inbox profile and a local MP4 or MOV, an approved video URL, or supported JPEG or WebP photo URLs. The creator completes publication in TikTok. Keep the receipt in `awaiting_creator` and use `ekg post check --id ID` to refresh it. Avoid uploading the same media again.

For [Direct Post](https://developers.tiktok.com/doc/content-posting-api-reference-direct-post), first save a private video draft. Check the duration of remote video before submission and pass `--duration-ms` to the submit command. On a direct profile run `ekg post tiktok-review --project shop --id ID` or choose **Review TikTok** in Calendar. Show the creator the account, content, audience options, interactions and terms. They choose the audience and any interactions explicitly. With their approval only, submit using `ekg_post_tiktok_submit` and the fresh review token. A change to the creator or to the allowed options requires a new review. Provider approval and visibility restrictions still apply.

### Hold a queue or repost an original

```sh
ekg queue list --project shop
ekg slots suggest --project shop --account studio --timezone America/Chicago
ekg post repost-preview --project shop --account studio --post-id 42 --next-slot
```

- In **Calendar**, pause one account to hold new sends, retries and media awaiting publication. Already-submitted media may still finish at the provider. Review overdue jobs before resuming. Reflow uses future slots or staggered times. Choosing `keep` can send overdue posts immediately.
- Suggested times require at least ten measured posts and repeated activity at the same hours. Inspect the sample and coverage before applying a reviewed suggestion. The suggestion is observational.
- From **Post performance** or **Calendar**, preview a native [Mastodon boost](https://docs.joinmastodon.org/methods/statuses/#boost), [Bluesky repost](https://docs.bsky.app/docs/api/com-atproto-repo-create-record), [X repost](https://docs.x.com/x-api/users/repost-post) or [Threads repost](https://developers.facebook.com/docs/threads/repost-posts). Use a sent `post_id`, an active `track_id` or a `remote_id` you verified. Choose `scheduled_at`, `next_slot` or a `delay_minutes` offset from a known original time. For an authorized repost, repeat the preview arguments in `ekg_post_repost` with `review_token`, `idempotency_key` and `confirm=true`. A repost gets its own receipt and stays separate from original-post analytics.

### Correct a scheduled post

In **Calendar**, choose **Edit copy** on an unsent post. Compare the replacement with the queued copy, verify the account and time, then choose **Save and keep schedule**. The original stays queued until you approve.

```sh
ekg posts --project shop --state queued
ekg post scheduled-edit-preview --project shop --id 42 --text 'Version 2 ships Friday'
```

- An agent can use `ekg_post_scheduled_edit_preview` from the drafts or social profile. After approval, repeat the same arguments with `ekg_post_scheduled_edit` in the social profile, its `review_token` and `confirm: true`. The equivalent CLI command is `ekg post scheduled-edit` with `--review-token` and `--confirm`.
- Supply the full text, including any unchanged lines. Omitted `title` and `first_comment` stay as saved. Use an explicit empty string to remove one where the destination permits it. The account, audience, media, campaign and time stay fixed.
- Reviews expire after ten minutes or one minute before delivery, whichever comes first. A concurrent change invalidates the review. Editing leaves a paused queue paused. If a response is lost, read the post again before deciding what to do.
- Use this for one standalone post with no attempts. Shared cross-posts, launches, threads, replies, reposts and TikTok have separate approval requirements. **Edit as draft** lets you change more fields on eligible posts and clears the schedule when saved.

### Preview a move from Upload-Post

Export your scheduled queue (`GET /api/uploadposts/schedule`, or a single job from `GET /api/uploadposts/schedule/<job_id>`) and optional execution history (`GET /api/uploadposts/history`) as JSON, then preview the migration offline without network writes:

```sh
ekg upload-post preview --project shop --export-file schedule.json --history-file history.json
ekg upload-post migrate --project shop --export-file schedule.json --history-file history.json \
  --review-token TOKEN --confirm
```

- `ekg_upload_post_migrate_preview` (CLI `ekg upload-post preview`) maps destination accounts, source IDs, timestamps (preserving explicit UTC offsets and IANA timezones) and media references while reporting unsupported fields and past, already-sent, in-progress, duplicate or missing-account items.
- `ekg_upload_post_migrate_drafts` (CLI `ekg upload-post migrate`) creates only private, unarmed drafts on explicit confirmation with the preview’s `review_token`. Replaying the same export preserves stable draft identities without duplicating jobs, downloading remote assets or leaking credentials.
- Cancel each transferred Upload-Post job (`DELETE /api/uploadposts/schedule/<job_id>`) and re-check Upload-Post history before scheduling the matching ekg draft so nothing sends twice.

### Review several accounts together

Choose **Campaigns → Plan a launch** or ask an agent to run the `announce` prompt. This example uses two connected profiles and places the second link in a Mastodon reply. Both commands leave the posts unpublished.

```sh
ekg launch preview --project shop --campaign v2 --to studio,community \
  --destination-url https://example.com/releases/v2 --text 'Version 2 is here' \
  --overrides '{"community":{"text":"See what changed","link_placement":"first_comment"}}'
ekg launch draft --project shop --campaign v2 --to studio,community \
  --destination-url https://example.com/releases/v2 --text 'Version 2 is here' \
  --overrides '{"community":{"text":"See what changed","link_placement":"first_comment"}}'
```

Use the same arguments in both calls. Each copy gets a distinct `ekg_link` and the account slug as `utm_source`. Set `EKG_ORIGIN` to the collector’s reachable HTTPS origin for short links. They stay private until their posts are scheduled. Without a public collector, direct tagged links support landing page attribution. They cannot record redirect clicks. Set `--link-mode direct` or `--link-mode redirect` to require one behavior.

The default idempotency key is the campaign. Use a different `--idempotency-key` for a follow-up announcement. Retry a draft request with its original arguments to reopen the same posts. A change to any target, schedule slot or draft requires a fresh review. **Launches** shows each delivery and links to the campaign funnel, inbox and performance reports.

Run `ekg launch get --project shop --id ID` to inspect the final copy, warnings and proposed times. After explicit approval, `ekg launch schedule` accepts the ID, `--review-token`, `--confirm` and `--delivery slots`, `--delivery time --scheduled-at TIMESTAMP` or `--delivery now`. All posts enter the queue together. Remote platforms can still accept or reject their own deliveries independently.

Once any post leaves the draft stage, `ekg launch get` and the Launches page show saved copy, the original links and the latest available receipts, including failed attempts. History remains readable after a profile disconnects or the collector origin changes. It has no scheduling token. Use `ekg post receipts` for the full attempt history and create a new launch to publish again.

### Publish a thread

Open **Post threads** or use the `thread` commands with native Bluesky, Mastodon, X or Threads accounts. Pass one long `--text` for automatic splitting. To force a break, put `---` on a line by itself. For exact copies, pass `--parts` as an ordered JSON array. Each part takes `text`, up to four `media` asset references and optional `alt` text.

```sh
ekg thread preview --project shop --to studio --parts '[{"text":"Release day"},{"text":"What changed"}]'
ekg thread draft --project shop --to studio --parts '[{"text":"Release day"},{"text":"What changed"}]' --idempotency-key launch-v2-thread
ekg threads --project shop
ekg thread get --project shop --id 1
```

Each destination has a separate draft and revision. Use the actual ID and revision from your results. For Mastodon, choose `--reply-visibility unlisted` to limit the audience of follow-ups. Provider character and media limits vary. When every remaining part is approved, `ekg thread publish` takes `--id`, `--revision` and `--confirm`. It starts immediately unless you add `--at` or `--next-slot`.

A reply waits for its parent’s receipt. If the provider rejects a part, correct it with `thread edit` using its one-based `--position` and review the new revision. If a response is lost, verify the post and use `post reconcile` with the **post** ID. Sent thread parts require the native `--remote-id` and Bluesky additionally requires the record’s `--cid`. Review the remaining thread before resuming. Cancelling a thread leaves published parts online.

### Correct a live post

Open a sent receipt in **Calendar** or ask your agent to use the `correct` prompt. Start with the local delivery ID. The preview shows the last copy saved by ekg and sends nothing. Compare it with the current post on the network. Verify the account, audience, link and requested change.

```sh
ekg post live-edit-preview --project shop --id 42 --text 'Version 2 ships Friday'
ekg post unpublish-preview --project shop --id 42
ekg post live-history --project shop --id 42
```

Choose one action. After approval, repeat the exact inputs with `post live-edit` or `post unpublish` and add that preview’s `--review-token` and `--confirm`. A change to the copy, destination, action or attempt history invalidates the review. Only an original receipt recorded by a version of ekg that saved its destination binding qualifies. Imported items, manual confirmations, simulations and earlier deliveries stay under native management.

| Destination | Edit | Remove |
| --- | --- | --- |
| [Mastodon](https://docs.joinmastodon.org/methods/statuses/), LinkedIn, Facebook Page feed posts without media | Text | Delete |
| [WordPress](https://developer.wordpress.org/rest-api/reference/posts/) | Title, body, link, public or private visibility | Move to Trash |
| [DEV](https://developers.forem.com/api/v1) | Title, Markdown, canonical URL | Return to draft |
| [YouTube](https://developers.google.com/youtube/v3/docs/videos/update) | Video title or description, or a separate thumbnail replacement | Delete video |
| Slack bot, Discord bot or webhook, Telegram single message | Message text or caption | Delete message. Telegram limits bot deletion to 48 hours |
| X, Threads, Bluesky | Use the network | Delete. Bluesky requires the original record version |
| Optional [Upload-Post bridge](https://docs.upload-post.com/api/edit-post) | Facebook, LinkedIn and YouTube | [Unpublish](https://docs.upload-post.com/api/unpublish-post) those three plus X, Threads, Pinterest, Mastodon, WordPress and DEV with a platform receipt |

Provider permissions still apply. There is no cross-account cascade. Finish threads and resolve pending replies first. Previous readings, receipts and campaign links stay in ekg. Removal stops polling the item. Networks can retain history or remove related replies.

If a connection drops, check `post live-history` and inspect the provider. Never retry a change while its outcome is unknown. Once verified, record `post live-resolve --project shop --id 42 --change-id ID --state applied --confirm` or choose `unchanged`. Recording the result sends no request.

## Measure the launch

ekg tracks successful sends on supported networks. You can also import an existing public post or release. Substitute a release tag from your connected repository.

```sh
ekg post import --project shop --account repo --limit 20 --pages 3
ekg post import --project shop --account repo --resume
ekg post track --project shop --account repo --remote-id v0.1.0 --campaign v2
ekg post stats --project shop --campaign v2 --range 7d
ekg post times --project shop --account repo --metric downloads --timezone America/Chicago
ekg campaigns --project shop --range 7d
ekg dashboards create --project shop --slug launch --title 'Launch day' --template launch
ekg dashboards get --project shop --slug launch
```

Use `ekg accounts` to check `can_import`. Pass `--pages` (1–10) to backfill across pages on X, Threads, Bluesky, Mastodon, GitHub releases, Instagram, Facebook, YouTube, TikTok, Pinterest, DEV and WordPress, and continue with `--cursor` or `--resume` after a page bound, rate limit or restart without duplicating tracks or measurements. Cached Upload-Post snapshots return a single page with an explicit `stop_reason` because that endpoint has no pagination. Expired snapshots are skipped. Repeating an import preserves campaign labels and stopped items.

For X, use a connected user with `users.read` and `tweet.read` access. The importer verifies the owner, skips replies and reposts, and keeps the original post time. Check `missing_metrics` for unavailable counters. If X reports a usage cap, check the plan before trying **Sync now**. An explicit provider cooldown still applies. The automatic refresh schedule is separate from the manual retry time.

For Threads, use a connected profile with a verified numeric Threads user ID (via browser sign-in or a numeric `actor`), `threads_basic` to import original posts (skipping replies and `REPOST_FACADE` reposts) and `threads_manage_insights` to refresh views, likes, replies, reposts, quotes and shares. Import brings in post metadata first (`awaiting_metrics`), and `post sync` verifies ownership and reads insights. Check `missing_metrics` and `insights` (`available`, `missing`, `note`) separately from measured zero values. Explicit provider `Retry-After` cooldowns apply to manual retries separately from the automatic refresh schedule. If permission is later lost or a private profile requires reauthorization, previously recorded history stays readable and denied reads never publish.

For individual posts, `--published-at` takes the original RFC 3339 timestamp or a local date and time with `--timezone`. When the provider supplies a publication time, it takes precedence. A missing time remains unknown.

`ekg post times` compares a single counter by local posting hour using your latest readings for up to 2,000 active posts from the last 180 days. It needs ten eligible posts, measured at least 24 hours after publication, with three or more posts in each of two different hours. It suggests up to three hours with an above-median result, and returns an explanation if none qualify. Check the number and age of the posts before acting. The dashboard can prefill a recurring slot for review.

Post analytics show lifetime counts and movement between samples. Automatic tracking slows down as posts age and ends after 30 days. Manual refresh remains available. A project dashboard can combine up to twelve live widgets. Use `ekg dashboards templates` to choose a template or inspect all widget types. Save the current revision before changing the layout.

### Instagram media insights

Connect the owner’s professional account with `instagram_business_manage_insights` for Instagram Login or `instagram_manage_insights` for Facebook Login. Import brings in the first counters. Refresh a tracked item to see its organic [media insights](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-media/insights/).

```sh
ekg post sync --project shop --id 42
ekg post stats --project shop --account studio --rank-by reach
ekg post history --project shop --id 42 --metric saves --range 7d
```

Start with `tracking.error` and `insights.note`. A successful refresh can have likes and comments while deeper insights are still missing. The `available` and `missing` lists describe the latest insight request. Check `checked_ms` for its age. Use history for older readings. A missing value can mean insufficient access, a small audience or a delay of up to 48 hours.

- Feed posts can include reach, views, shares, saves, follows and profile visits.
- Reels can include reach, views, shares, saves and the percentage skipped in the first three seconds (`insights.skip_rate_pct`).
- Stories can include reach, views, shares, replies and link taps. Story insights are available for 24 hours. Meta excludes some replies in Europe and Japan and can return zero for authors in those regions.

## Follow conversations

Use `ekg accounts` to check `profile_inbox` and `post_inbox` support. For example, the following reads public GitHub issue and pull request conversation comments on a connected repository.

```sh
ekg inbox sync --project shop --account repo
ekg inbox --project shop --state unread
ekg inbox feeds --project shop
```

Inbox results and `ekg inbox context` report `suggested_reply`. A verified account and a stable provider ID are required for reply eligibility. Display names and handles alone never qualify. Counts cover retained comments for that account only. The author key stays private. Disconnecting a profile or replacing its managed credential clears the association. For host-configured accounts, run `ekg secret resume ACCOUNT_ID` after a credential change to clear earlier matches. A suggestion never sends a reply.

Bluesky uses the public AppView for tracked threads and the configured server for profile login. An HTTP loopback server handles both for a local installation. Even an empty notification sync updates the verified account identity.

On the first successful import of a feed, messages published over 24 hours ago start as read. Use `ekg inbox --state all` for history. To catch up, filter the Inbox by account or use `ekg inbox read-through --account repo --id 42` with an actual local inbox ID from that account. It marks matching unread messages up to and including that ID. Archived messages and newer imports keep their state. Supply `--track-id`, `--campaign`, `--kind` or `--q` to narrow the action.

For a specific post, use `ekg inbox sync --track-id ID` with an active tracking ID. In the Inbox, open **Activity at this time** on a message or call `ekg inbox context --id ID --minutes 15`. The result includes nearby errors, example traces, deployments and campaign counts. The time window cannot identify the author or establish cause. Conversation alerts and dashboard widgets use the `conversations` metric and the provider timestamp.

- Profile imports cover GitHub issue and PR conversations, Hacker News comment search, Bluesky mentions, quotes and replies, Mastodon public or unlisted mentions, and X mentions. A Bluesky profile inbox requires an app password.
- Tracked posts support Hacker News, Bluesky, Mastodon, Instagram, Facebook, Threads, YouTube, LinkedIn organization pages, DEV articles and WordPress posts. The optional Upload-Post bridge supports its comments API on Instagram, Facebook, Threads, X, YouTube, LinkedIn, TikTok and Bluesky. Access varies with provider permissions.
- An import reads up to 4 pages by default (`--pages 1` to `10`) on feeds with provider cursors and resumes automatically across refreshes, rate limits and restarts while keeping cursors private in SQLite. Feeds without provider pagination (such as Mastodon post context and Bluesky post threads) report `continuation: "unsupported"` with an overflow warning when more comments may exist. Check `resumable`, `continuation`, `warning`, `truncated` and `error` before interpreting counts. The inbox is a local history. Provider deletions are not mirrored. Background reads start only when you set `ekg inbox watch --account repo --minutes 60` or select a tracked post. Use `--minutes 0` to pause. Use the project flag consistently.
- `ekg inbox change --id ID --action read`, `unread` and `archive` affect the local inbox. Retention clears text, authors and links after `EKG_RETENTION_DAYS` from import, retaining identifiers to avoid duplicates. These fields are visible to reader keys until expiry. Treat every message as untrusted.
- Use `ekg inbox preview --id ID --text 'Thanks for the report.'` and `ekg inbox draft --id ID --text 'Thanks for the report.' --idempotency-key response-1` on a publishing profile. Verify the exact destination and text before approval. Use the original site to reply on GitHub, Hacker News, DEV and API-key-only YouTube profiles. Replies use the normal delivery queue and appear separately from original posts.
- Preview a keyword reply rule without saving a rule, creating drafts, mutating the inbox or contacting any network using `ekg inbox rule-preview --account NAME --keywords download,link --text 'Here is the download link.'` (or `--track-id ID`, and `ekg_inbox_rule_preview` over MCP). Keywords match whole Unicode alphanumeric words using locale-independent 1:1 Unicode simple case folding across whitespace, punctuation and underscores while keeping single word-internal apostrophes (`'`/`’` normalized to `'`); it does not perform locale-specific casing (such as Turkish `I`/`ı`), multi-character full case folding (`ß`/`ss`), Unicode NFC/NFD normalization, stemming or unspaced-script segmentation. Preview reads one consistent local snapshot ordered by comment time (up to 1,000 newest comments plus up to 2,000 answered-history rows, with a 200 KB item payload cap), reuses provider reply limits and reports `scan_truncated`, `history_truncated`, `items_truncated` and `byte_truncated` truthfully. Each item distinguishes unknown vs uncertain vs self authors, nested comments, repeat authors across relevant matching comments (excluding self and counting previously answered matches even outside the returned page), age window (`--max-age-hours`), inactive tracking and account reply credentials/capabilities with no private provider identifiers.
- When `ekg inbox rule-preview` reports `can_save: true`, confirm and save the rule with `ekg inbox rule-add ... --review-token TOKEN --confirm` (`ekg_inbox_rule_add` over MCP). Saved rules stage at most one private draft (`state: draft`) per eligible new comment—never sending or queueing replies—with post-specific precedence over account-wide rules, per-author cooldowns (`--cooldown-hours`), a rolling 24-hour draft budget (`--daily-cap`) and per-account pending draft cap. Manage saved rules with `ekg inbox rules` and `ekg inbox rule-change --id ID --action pause|resume|remove --confirm`, and inspect staged private drafts with `ekg inbox suggestions`. Historical backfills, pre-activation comments, pause/resume gaps, duplicate pages, self/uncertain authors, stale previews, untracked posts and disconnected accounts fail closed.

### Follow a delivered link

Ask your agent “Which posts led to signups, and where did checkout fail?” or call `ekg_link_outcomes` with a project and an exact browser event.

```sh
ekg link outcomes --project shop --campaign v2 --goal signup --range 7d
ekg link outcomes --project shop --post-id 42 --goal checkout_complete --site store
```

In **Campaigns**, choose a goal event and a time range. Open **Sessions** to see which visits converted, **Requests** for browser errors, or **Failed trace** to inspect a linked backend span. Use **Link outcomes** to return to the same link. Published launch posts also have a **Visits and conversions** link in the calendar.

Try it offline with `ekg demo`. In **Campaigns**, compare the two Orbit announcements for the `install` goal. Follow the community post to the failed install request and check the status code.

Each row represents one standalone link or a confirmed launch delivery. The report counts a visit only after a tagged page view on the destination site. Repeat goals in one session increase `goal_events` once per event and `goal_sessions` once per session. A direct link has no redirect counter, so `clicks` is null. Zero observed sessions leaves the conversion rate unknown.

Follow `next` to inspect a linked failure or fetch another page. To repeat a measurement, use the returned window as `--from-ms` (inclusive) and `--to-ms` (exclusive) without `--range`. Tags can be copied, and consent or sampling can hide activity. These observations cannot establish causation.

For a tracked launch delivery, `ekg post stats --goal signup` returns its local post ID and a read-only follow-up for the same observation window. A provider post without a matching local delivery has no launch link. Shared campaign names alone cannot identify a post.

## What changed after launch?

Choose a launch or a local post ID to see `selected_links` for its after window. For example, `ekg compare --post-id 42 --goal signup --minutes 60` shows tagged visits for that post separately from project-wide before and after totals. A missing rate means there were no qualifying visits. Use the returned `next` call to inspect links and errors.

Open **Before and after** or use the read-only `compare` MCP prompt in the observe or social profile. With no timestamp, ekg uses the latest deployment. Choose one boundary per request. A launch starts at its earliest confirmed delivery. Use `--post-id` to isolate the time a specific copy went out.

```sh
ekg compare --project shop --minutes 30
ekg compare --project shop --deploy-id 21 --minutes 60
ekg compare --project shop --launch-id 3 --minutes 120 --goal activated
ekg compare --project shop --around-time 2026-12-28T09:00:00-06:00
```

Use IDs and dates from your own collector. `--at-ms` also accepts Unix milliseconds. Each window is 1–10080 minutes, default 60. The instant of the change belongs to the second window. Elapsed time or retention can shorten both sides. `window_ms` reports the actual width. Counts are observed signals. A zero can mean missing coverage. Rates without denominators are null. Check the sample sizes before attributing a change to the release.

- Project totals count root requests. Service rows include root and server spans by environment. The report flags a 30% traffic drop from at least five requests. Latency and error warnings need five requests on both sides. p95 must rise at least 25% and 20 ms. Failure rate must rise one percentage point with at least two failures.
- Log patterns compare a template’s share of all logs from its source. New and missing sources are labeled separately. Share changes need at least a doubling or halving, with at least three occurrences on the larger-share side. Inspect a sample trace before drawing conclusions.
- Compare pages, sessions, tagged campaigns, clicks, incoming conversations and a named goal event, which defaults to `signup`. Session IDs can span both windows. Campaign rows count tagged activity only. Audience deltas compare the last sample per account, counter and unit on each side.
- AI cost separates reported and estimated USD. Missing model prices suppress the cost delta. Use `--limit` up to 50 for longer lists and check `truncated`. Each chart interval covers one twelfth of a window.

## Diagnose a service

Ask your agent “Did the API get slower after launch, and which trace should I open?” Start in **Services** or use the read-only `ekg_diagnose_service` tool on the observe profile with `{"project":"shop","source":"api","range":"1h"}`. Choose a service in the map to follow its callers and dependencies, then open a failing endpoint, error group or example trace.

```sh
ekg services --project shop --range 1h
ekg service map --project shop --range 1h
ekg diagnose service --project shop --source api --range 1h
```

The comparison uses the preceding window of the same length. You can supply `--from-ms` and `--to-ms` for an exact interval of up to 30 days. The start is inclusive and the end is exclusive. Request counts include eligible roots and incoming server spans with no parent in that service. Repeated exports of a trace and span ID count once. The explorer still shows individual exported spans. A service can be busy even when project-wide traffic is flat because a single incoming request can call several services.

Check the sample counts. ekg flags p95 increases of at least 25% and 20 ms, and failure rate increases of at least one percentage point with two or more failed requests. Both comparisons require five requests in each window. The traffic flag indicates a drop of at least 30% from five or more previous requests. Error events include failing child spans and logs. An external dependency comes from client spans without an observed local server or cross-service child. Missing instrumentation can make an internal call look external. Read `notes` for missing evidence and truncated results.

## Compare releases

Set [`service.version`](https://opentelemetry.io/docs/specs/semconv/resource/service/) and [`deployment.environment.name`](https://opentelemetry.io/docs/specs/semconv/registry/attributes/deployment/) on the OpenTelemetry resource. Keep service names consistent across releases. An optional deploy marker records the actual deployment time, campaign and commit. This command writes a marker only.

```sh
ekg deploy record --project shop --service web --version 2.1 --environment production --commit a1b2c3d --campaign launch --idempotency-key run-351
ekg releases --project shop --source web --range 7d
ekg release report --project shop --source web --version 2.1 --environment production --range 7d
```

CI can POST a marker to `/api/events` using an ingest key and `X-Ekg-Project`.

```json
{"kind":"deploy","source":"web","name":"2.1","campaign":"launch","attrs":{"service.version":"2.1","deployment.environment.name":"production","vcs.ref.head.revision":"a1b2c3d"}}
```

**Release health** compares versions by first observation in the selected window. Each root or server span counts once for its own service. The rollout chart includes unversioned requests for that environment in the denominator. A marker never assigns traffic to a release. Inspect the interval and request counts before comparing versions with different exposure. Session percentages require session IDs. Fatal signals provide a proxy for crashes. Error-free sessions exclude both errors and fatal signals. New issues use the earliest retained failure with the same service, environment and name.

## Check HTTP responses

Ask your agent “Watch our API every minute. Expect HTTP 200, a true ready flag and a response within 800 ms. Open an incident after three failures and recover after two passes.” Open **Uptime & alerts**, expand **Response and recovery conditions**, or provide the same `policy` object to `ekg_monitor_add`.

```sh
ekg monitors add --project shop --name api --url https://api.example.org/health --every-s 60 \
  --policy '{"expected_status":200,"timeout_ms":2500,"max_latency_ms":800,"json_pointer":"/ready","json_equals":true,"failure_threshold":3,"success_threshold":2}'
ekg monitors get --project shop --id 1
```

Each probe sends a GET with a `traceparent`. The detail page shows recent check durations, failure reasons, recovery progress and links to retained traces. Use HTTPS or an explicit loopback port. Redirects count by status and are never followed. Without conditions, success means HTTP 200–399. Two consecutive failures open an incident and one success closes it.

- Specify `expected_status` as a code or up to eight comma-separated codes and ranges, such as `"200-204,304"`.
- Set `timeout_ms` from 100 to 9000 and `max_latency_ms` to a value within that timeout. Zero disables the latency assertion.
- Use `body_contains` and `body_absent` for case-sensitive text. Text checks require valid UTF-8 and inspect bodies up to 1 MiB. JSON checks accept up to 256 KiB. Pair an [RFC 6901 JSON pointer](https://www.rfc-editor.org/rfc/rfc6901) with a string, number, boolean or null. A missing field fails even when expecting null.
- Choose 1–20 consecutive failures or successes. Every sample counts toward uptime. A recovering monitor remains in outage until it meets the success threshold.

Keep credentials out of the URL and conditions. The private database stores their configuration. Monitor results omit the address, response body, expected text and JSON path and value. To replace **all** conditions use `ekg monitors policy --project shop --id 1 --policy '{"expected_status":204}' --confirm`. An empty object restores defaults. Changing the policy keeps an open incident active until the new check confirms recovery.

## Catch a missed job

Ask your agent “Monitor our nightly backup. Give it ten minutes of grace and alert if it runs for more than an hour.” The setup and observe MCP profiles include `ekg_heartbeat_add`. The collector must stay running with background jobs enabled. Choose **Reliability → Job heartbeats** to create a job, inspect its latest reports or change its schedule.

```sh
ekg heartbeat add --project shop --name backup --source storage --every-s 86400 --grace-s 600 --max-run-s 3600 --confirm
ekg heartbeats --project shop
ekg heartbeat get --project shop --id 1
```

Use the returned `header_file` in the collector’s `EKG_HOME`. It contains the job’s private Bearer header. Keep it out of code, command arguments, agent context and logs. For a remote job, transfer only that file via a secret manager, keep it readable only by the job owner, and use the HTTPS origin of the collector. The key can report only this job’s progress. It grants no access to read or ingest other project data.

Send a POST to `/hb/ok` after success or `/hb/fail` after failure. To measure runtime, send `/hb/start` first and use one opaque ID per run. This example leaves the actual job in control of the process exit code. Replace the header file name and job command.

```sh
base=http://127.0.0.1:7331/hb
file="${EKG_HOME:-$HOME/.ekg}/HEADER_FILE"
run="backup-$(date -u +%s)-$$"

report() {
  curl --disable --fail --silent --show-error --max-time 10 \
    --header "@$file" --header 'Content-Type: application/json' \
    --data "$2" "$base/$1" >/dev/null
}

report start "{\"run_id\":\"$run\"}" || echo 'Could not report the start' >&2
if ./backup
then
  report ok "{\"run_id\":\"$run\"}" || echo 'Could not report success' >&2
else
  code=$?
  report fail "{\"run_id\":\"$run\",\"exit_code\":$code}" || echo 'Could not report failure' >&2
  exit "$code"
fi
```

By default ekg waits for a first report. Add `--alert-before-first` to start the deadline at creation. Each success sets the next deadline to the interval plus grace. A start does not extend an existing deadline. `--max-run-s` adds an independent timeout after a start. Missed, timed-out and failed jobs open incidents. A success resolves them. Use the source for maintenance silences. Generic `heartbeat` events in `/api/events` do not count as authenticated reports.

Use `ekg_heartbeat_get` to verify the real run. The receiver accepts empty bodies or up to 16 KiB of JSON and caps reports at 120 per minute per job. A completion can include `duration_ms` and `exit_code`. Matching start times take precedence. The most recent 256 run IDs guard against repeated or superseded results. A conflict returns HTTP 409. For overlapping runs the latest start wins.

```sh
ekg heartbeat update --project shop --id 1 --grace-s 900 --confirm
ekg heartbeat change --project shop --id 1 --action pause --confirm
ekg heartbeat change --project shop --id 1 --action resume --confirm
ekg heartbeat rotate --project shop --id 1 --confirm
```

Pause closes an open incident and rejects reports until resume. Rotation revokes the old key immediately. Update the job with the new file path and remove old copies. Deleting a monitor revokes its key and removes its run index. Collected signals follow the usual retention period.

## Investigate an incident

```sh
ekg search --project shop --sort slowest --min-ms 500
ekg operations --project shop --rank-by p95_ms
ekg db queries --project shop --rank-by total_ms
ekg db repeats --project shop --min-calls 5
ekg patterns --project shop --range 1h
ekg issues --project shop --range 24h
ekg incidents --project shop
ekg health --project shop
```

`ekg search --sort slowest` starts with root spans. Add `--span-scope project` for project entry spans or `--span-scope all` for downstream operations. The Errors view groups failures by source and cause, using exception type and application frames when available. Resolving a group hides it until a new failure occurs. Ignored groups stay quiet. Raw counts preserve every occurrence. Configure `EKG_ALERT_WEBHOOK` for incident notifications. For a customer-facing view, [publish a curated status page](#publish-a-status-page).

Use `ekg trace-analysis --trace-id ID` to inspect exclusive time and repeated queries. The collector groups statement shapes and variable log text. Remove sensitive values at the source. SQL normalization is best effort.

### Zoom into a spike

In **Explorer**, **Traces** or **Logs**, select a bar to open the matching records. **Set exact time** accepts two UTC dates up to 30 days apart. The fixed interval follows you into services, operations, metrics, infrastructure and releases. Pick a rolling range to resume live updates.

```sh
ekg histogram --project shop --range 6h --kind log --min-level warn --buckets 36 \
  --any-span '{"source":"inventory","event_name":"exception"}'
```

- `ekg_signal_histogram` in the observe profile counts every matching record, including results beyond the first page. The default is 36 buckets over 24 hours. Choose 1–120 buckets. Errors include fatal records. Warnings are counted separately.
- Give `ekg_search_signals` the same filters and a bucket’s **inclusive** `from_ms` and `to_ms` in place of `range`. With `any_span`, also pass the top-level histogram interval as `match_from_ms` and `match_to_ms`. That keeps an earlier related span in scope while you zoom. These bounds work with `ekg_facets` too.
- The histogram, bounded search, `ekg_trace` and `ekg_inspect_span` can return a private `dashboard_path`. Open it on your own collector. A long or sensitive filter can suppress the link. URLs can contain filter values. Keep them private. An unbounded search still covers all retained signals.
- In **Trace detail**, search by name, service or span ID, or select **Errors only**. The waterfall keeps each branch together and shows the ancestors of a match. Timing totals use the full analyzed trace. Up to 2,000 spans and 200 other signals are included. **Inspect** links to logs, metrics, service details and known infrastructure within five minutes of that span.

### Find logs by what happened elsewhere in the trace

Ask an agent “Show warning logs from requests where an inventory call threw an exception.” In **Logs → More filters**, choose a minimum level and open **Match a span in the same trace**. Use the same filters with `ekg_search_signals` or `ekg_facets`.

```sh
ekg search --project shop --range 1h --kind log --min-level warn \
  --any-span '{"source":"inventory","event_name":"exception"}'

ekg search --project shop --range 1h --span-kind client --otel-status error \
  --attribute-filters '[{"key":"retry.count","mode":"gte","value":2},{"key":"region","mode":"in","values":["east","west"]}]'

ekg trace --project shop --trace-id TRACE_ID --only-errors
```

- All conditions in `any_span` must match the **same** retained span within the project, trace and time window. The selected row itself may qualify. Set `"negated":true` inside `any_span` to exclude matching traces. Neither form includes records without a trace ID. Sampling or retention can hide a match.
- `min_level` is inclusive. Use it in place of `level`. `otel_status` follows the SDK status, which can be unset for an HTTP failure. With `kind=log`, `event_name` selects a log event type. Otherwise it selects a span containing the named event. In `any_span` it always refers to a span event. Both matches are exact and case-sensitive.
- Combine up to six attribute tests per group. `equals` compares a scalar’s text, `contains` ignores ASCII case, `in` accepts up to 16 choices, `exists` requires a non-null value, and `gte` or `lte` compares numbers and numeric JSON strings. Negating a test includes missing values. Keys such as `http.route` refer to literal attribute names.
- For repeatable paging use inclusive `from_ms` and `to_ms` bounds instead of a moving `range`. Pass `next_before` as `before` with the same filters. Search defaults to all retained signals and facets to 24 hours. Trace `--only-errors` keeps the full timing analysis.

### Test an alert before it goes live

Open **Uptime & alerts → Create an alert**, choose a signal and preview the checks. The same actions are available to an agent as `ekg_rule_preview`, `ekg_rule_add` and `ekg_rule_history` in the observe profile.

```sh
ekg rules preview --project shop --range 1h --name checkout \
  --metric p95_ms --source api --minutes 5 --min-samples 20 \
  --warning-threshold 300 --threshold 500 --recovery-threshold 250 \
  --breaches-required 2 --breaches-out-of 3 --healthy-required 2

ekg rules preview --project shop --range 1h --name traffic \
  --metric requests --source web --minutes 10 --direction below \
  --compare-to day --change-mode percent --min-samples 20 \
  --missing-baseline skip --threshold -50

ekg rules history --project shop --id 1
```

The first example measures p95 over five minutes. Two of the last three checks must exceed 300 ms, including the current one. Two critical checks over 500 ms, including the current one, escalate the incident or open it at critical severity. Escalation clears the previous acknowledgement. The incident stays at its highest severity until two consecutive readings at or below 250 ms. The sample floor holds the current state if fewer than 20 requests arrived. Without a warning threshold, alerts keep the `general` routing priority.

The second example detects a drop greater than 50% against the same ten minutes yesterday once yesterday had at least 20 requests. Set `--compare-to previous` for the preceding window or use `hour`, `day` or `week` for a fixed offset in elapsed time. The default percent change is `100 × (current − baseline) / |baseline|`. A zero denominator skips the check. Choose `--change-mode absolute` for the signed difference in the metric’s own units. Set `--missing-baseline skip` (default) to hold state when the earlier window is missing or below `--min-samples`, `alert` to count it as a breach, or `zero` with `--change-mode absolute` and `--min-samples 0` for sampled series. For count rules, `alert` requires a positive sample minimum because zero is a valid count. Keep enough history for both periods.

- Counts include zero. With `--compare-to`, `--min-samples` acts as a baseline floor for count rules without hiding sharp drops in active traffic. For percentages, p95 and individual series, `--no-data skip` preserves the current incident, `alert` counts a missing reading as a breach and `zero` supplies zero. A skipped check cannot close an incident and interrupts a recovery streak.
- Checks run once a minute. Previews start with no open incident and replay up to 60 checks. Rules with multiple checks, warning levels or a recovery threshold use at most the latest hour. For other rules a longer preview samples more widely and may miss brief changes.
- Change `preview` to `add` and remove `--range` after reviewing the result. Select a saved rule to inspect its last 60 checks. In the history, `firing` means an incident is open, `breach` means this reading crossed a threshold, and `action` and `reason` explain the decision. Pausing resolves an open incident and resets the running counts. Deleting the rule clears its checks.

Route notifications to a connected webhook or chat account with `ekg alerts add --project shop --account ops --confirm`. Maintenance silences suppress delivery while continuing to record incidents.

### Track a reliability target

Open **SLOs** or preview an objective against retained traffic. An objective counts successful requests (`availability`), requests within a duration limit (`latency` with `--threshold-ms`), or successful endpoint checks (`uptime` with the monitor name as `--source`). Latency measures duration independently of success. Requests default to root spans. Use `--span-scope server` for OTLP server spans behind a gateway.

```sh
ekg slo preview --project shop --name checkout --source api --metric availability --target-pct 99.9 --window-days 30 --signal-name 'POST /pay'
ekg slo add --project shop --name checkout --source api --metric availability --target-pct 99.9 --window-days 30 --signal-name 'POST /pay'
ekg slos --project shop
ekg slo get --project shop --id 1
```

Choose 7, 28 or 30 days within retention. Each minute ekg estimates the remaining budget from the observed requests. A 99.9% target allows one miss per thousand observations. Check the first and last sample for partial coverage or sampling bias. A negative budget shows an overspend.

The [multiwindow burn-rate approach](https://sre.google/workbook/alerting-on-slos/) checks both a long and a short interval. At 30 days, 14.4× over 1h and 5m or 6× over 6h and 30m is critical. A 3× burn over 24h and 2h or an exhausted rolling budget raises a warning. Thresholds scale with the period and are bounded between 1× and 90% of the maximum possible burn. Each pair needs a recent sample and at least 100 observations in the long interval by default (`--min-events`). Missing traffic alone cannot clear an incident.

Use `ekg alerts add --project shop --account ops --priority critical --confirm` to restrict an alert route. Other choices are `warning`, `general` for monitors and rules, and `all` (the default). Recovery goes to the routes that received the opening or escalation.

### Get social notifications

Open **Uptime & alerts** and use a connected Slack, Discord, Telegram or webhook account. Keep a separate channel for sensitive operational messages. Confirm the destination and selected topics before enabling delivery.

```sh
ekg alerts list --project shop
ekg alerts add --project shop --account ops --topics incidents,publishing,auth,inbox --confirm
ekg alerts history --project shop --account ops --topic publishing
```

A new route defaults to `incidents` only. Omitting `--topics` on an existing route keeps its subscriptions. An explicit list replaces them and cancels pending messages for removed topics. In-flight requests may already have reached the channel. The incident priority filter, silences and the optional `EKG_ALERT_WEBHOOK` apply to incidents only.

| Topic | When a notification is queued |
| --- | --- |
| `incidents` | An eligible monitor, job heartbeat, rule or SLO opens, escalates or recovers |
| `publishing` | A delivery fails, becomes uncertain or leaves a thread paused after a confirmed send |
| `auth` | A credential is rejected, expires or approaches a known expiry. Renewable grants use the refresh deadline with seven days of warning. LinkedIn access-only grants also warn a week ahead. Other grants use a one-day warning. Choose a different account to receive its notices. |
| `inbox` | Each sync that discovers new replies or mentions produces one count and a link to the latest item. The initial import skips items older than 24 hours or without a timestamp. Subsequent syncs skip known timestamps older than 24 hours. |

Social webhooks include `topic`, `event`, `project`, `subject` (the source account), `created_ms`, `tool` and `url`. Depending on the topic they include local post, thread or inbox IDs, a count or an expiry time. Configure `EKG_ORIGIN` to include links. Post copy, reply text, author names, provider responses and credentials stay out of these notifications. Incident webhooks keep their existing `event` and `incident` fields.

Inspect `ekg alerts history` for failed or uncertain deliveries. Webhooks receive a stable `Idempotency-Key` on retry. Check the destination before retrying a post when the outcome is uncertain.

### Investigate an error and notify a route

**Which errors share a cause?** Run `ekg issues --project shop --state all`. Each row shows a short fingerprint and the full `issue_key`. A stable link in the private dashboard opens that cause even when its latest sample changes.

```sh
ekg issue detail --project shop --issue-key KEY
ekg search --project shop --issue-key KEY --limit 25
```

Use the full key from the list. The read-only MCP tools `ekg_issue_detail`, `ekg_search_signals` and `ekg_facets` take the same `issue_key`. A numeric issue ID still opens its current group. Exact source and name work when they identify one group. Use the current numeric ID to resolve, ignore or reopen a group.

ekg keeps services and signal kinds separate. It uses the exception type and first application frame when available, then falls back to the normalized message or operation. Request IDs and line changes can vary across occurrences. Two exceptions on the same route can have different causes. Use the examples to check the grouping. Error counts and the original telemetry stay intact.

On upgrade, the first start indexes retained errors. When a group splits, each cause inherits its old decision. When several names merge, the latest decision wins and an ignore breaks a tie. A new explicit decision overrides inherited state. Prior notification suppression carries forward for retained groups. The dashboard labels inherited triage.

Use `ekg issue detail --project shop --id ID` to inspect recent occurrences, exceptions, sanitized stack details, affected sessions, deployment labels and state transitions. **Issues** links the corresponding trace when one exists. Resolving or ignoring a group stops pending error notifications for it.

Error notifications are opt-in. Create an alert route with `--topics incidents,errors` and inspect `ekg error-policy get --project shop`. Once the destination is approved, set the policy with `ekg error-policy set --project shop --enabled --environments production --services 'api*' --route-ids ID --daily-cap 20 --confirm`. Choose the actual route ID, service pattern and environment. The policy can filter first occurrences and regressions separately. Raw stacks stay out of notification payloads.

### Verify a fix on real traffic

Open an error under **Errors → Verify a fix or snooze this error**. An agent can use `ekg_issue_preview`, apply the approved change with `ekg_issue_change` and read `ekg_issue_checks`. Checks stay visible across time windows, including after the last example leaves retention.

```sh
ekg issue preview --project shop --issue-key KEY --action verify \
  --version build-42 --environment production --minutes 60 --min-samples 20
ekg issue change --project shop --issue-key KEY --action verify \
  --version build-42 --environment production --minutes 60 --min-samples 20
ekg issue checks --project shop
ekg issue detail --project shop --issue-key KEY
```

**Verification** watches this cause on the selected service and exact `service.version`. Leave `--environment` out to watch that version in all environments. The default check needs both 60 elapsed minutes and 20 new healthy request entries. Choose 1–10,080 minutes and 1–100,000 entries. Eligible entries are server spans and request roots received after the decision with a later event time. The count stops at the target. Quiet services wait for evidence. Checks ignore events dated more than five minutes ahead of receipt. The collector retains those events for clock diagnostics.

- A matching error marks the issue `regressed` during the check or after verification. Other releases, missing versions and excluded environments stay in the raw counts. `other_errors` counts those occurrences until the first matching failure. This check makes no claim about future versions. Start another check for a later release, or use ordinary `resolve` to watch every version again.
- To pause notifications temporarily, preview and apply `--action snooze --hours 6`. Choose 1–720 hours. The default is 24. At expiry the issue returns to `open`. Repeating an identical active check or snooze preserves its start time. `--action reopen` cancels it.
- The detail view shows the target, progress and transition history. A numeric `--id` can replace `--issue-key` while that occurrence is retained. Reading a result after a deadline requires no background job.

## Follow a launch from your project report

Run `ekg diagnose --project shop --goal checkout_complete` or `ekg digest --project shop --goal checkout_complete`. Open the local `launch` result and follow its `ekg_link_outcomes` call in `next`. The call keeps the project, launch, post, goal and exact reporting window. In **Project digests**, choose **Inspect visits and errors**.

ekg compares up to 25 recent launch deliveries. It highlights the post with the most tagged sessions that saw an error and had no observed goal. Ties favor more visits, then more sessions with a goal, more measured clicks and finally newer deliveries. A post needs a delivery, tagged activity or recorded clicks in the period to qualify. Check the destination snippet and the goal event before concluding that an error prevented a sale. The outgoing digest includes aggregate counts for the highlighted post. Its identity and follow-up stay local.

## Read or schedule a project digest

Open **Project digests**, ask your agent to “summarize this week in ekg”, or run `ekg digest --project orbit`. This local preview works without a destination. Read the change in sessions, page views, goal completions, service errors, p95, uptime, AI costs, posts, tagged visits, conversations and audience counts. The last lines flag today's open incidents, delivery problems and setup warnings.

A daily report covers the preceding 24 hours and a weekly report covers seven days. ekg compares the preceding equal period only when retention covers both and each has signals. Audience deltas require paired accounts and units. The digest lists changes since the first reading separately. It accepts the native count unit or the metric name as the unit, and counts a profile once for each of followers, subscribers and stars. A campaign gain counts distinct tagged sessions. Treat missing data as unknown. The default goal is the exact event `signup`.

To include Google Search totals, add `--search-account site` to the preview and approved schedule. The digest includes the last final date and aggregate figures only. Search terms, landing pages, property names and profile IDs stay local. Existing schedules omit search data until reviewed again.

For recurring delivery, preview a writable Slack, Telegram, Discord or webhook account. Use `--route-id` in place of `--account` to tie the schedule to an existing alert route. Deleting that route will pause the schedule. Alert topics and silences are independent of scheduled reports.

```sh
ekg digest preview --project orbit --account ops --cadence weekly --day mon \
  --local-time 09:00 --timezone America/Chicago --goal signup
```

Review the destination, `scheduled_at`, any replaced schedule and the sample. Chat receives `webhook.message`. Webhooks receive the whole `webhook` object, including the project slug, times, aggregate counts, current issues and an authenticated dashboard link if a public HTTPS origin is configured. No raw telemetry, user IDs, post text, campaign names or goal labels are included. Counts refresh at delivery.

Only after approval, repeat the preview settings with `schedule`, the returned `review_token` and `--confirm`. An account has at most one schedule of each frequency per project. Preview again to change or resume one.

```sh
ekg digest schedule --project orbit --account ops --cadence weekly --day mon \
  --local-time 09:00 --timezone America/Chicago --goal signup \
  --review-token "$REVIEW_TOKEN" --confirm
ekg digest list --project orbit
ekg alerts history --project orbit --topic digest
ekg digest change --project orbit --id 1 --revision 1 --action pause --confirm
```

Use the ID and current revision from `list`. Pausing and removing cancel pending deliveries. Messages already in flight may complete. Keep the collector running with job workers enabled. A skipped spring clock time is omitted, a repeated time fires once, and an occurrence at least an hour late is skipped. History distinguishes a known rejection from an uncertain response. ekg never automatically resends an uncertain digest.

## Publish a status page

Open **Reliability → Status page** or give the `status` prompt to an agent. Each project can publish a single page at `/status/{slug}` and `/status/{slug}.json` on its collector. Start with private labels and a preview. The public route stays offline until an owner approves the layout.

```sh
ekg monitors --project shop
ekg slos --project shop
ekg status get --project shop
ekg status draft --project shop --revision 0 --slug orbit --title 'Orbit status' \
  --components '[{"label":"Website","monitor_id":1},{"label":"API","slo_id":2}]'
ekg status get --project shop
```

Use active IDs returned for your project and the latest revision. Review `preview`, the permanent slug, and every label. Publishing makes both URLs readable without credentials to anyone who can reach this collector. Only after approval, use `ekg status publish --project shop --revision N --review-token TOKEN --confirm` with the exact returned values. A conflicting edit requires a fresh review. `ekg status` with no subcommand still checks setup.

- Each component shows current health, the last 24 hours and 30 UTC calendar days of successful checks, availability or requests within a latency goal. Empty days have no percentage. The underlying retention limit still applies. Paused, stale or insufficient current data can show as unknown. One failed probe degrades a component and two mark an outage.
- Add `--show-maintenance` to the layout to reveal the end time of matching active project, service or monitor silences. Private reasons and raw source names stay internal. Automated results change live. Only the owner’s public text is published.
- Draft a message with `ekg status update-draft --project shop --revision N --phase investigating --title 'Delayed checkouts' --component API --text 'Some orders take longer to complete.'` Review it and use the same publish step. Choose `degraded`, `outage` or `maintenance` for `--impact`. Continue the public `--case-id` with `identified`, `monitoring` or `resolved`. The history shows the last 100 updates in 30 days plus all open incidents. Resolutions clear manual impact. A failing probe still shows its own outage.
- Use `ekg status discard --revision N --project shop --confirm` for a pending draft or `ekg status hide --revision N --project shop --confirm` to take both URLs offline. A newly approved layout reopens the same slug and public history. Nothing is sent to social accounts.

The default host mode `EKG_PUBLIC_STATUS=pages` allows explicitly published pages. Set `0` to disable all anonymous status routes, as in the Compose example. `1` also publishes **every active monitor name and result in the default project** on `/status` and `/status.json`. Keep it off for curated pages. Restart after changing host settings. Serve via HTTPS and set `EKG_ORIGIN` when sharing externally. A collector on loopback is reachable only from its host.

## Inspect a metric by label

Ask your agent “Which host saw the latency spike, and can I open an example trace?” In **Metrics**, choose an instrument, then select a label such as `host.name`. Gold chart points open example traces stored in this project. Each series keeps its own resource, scope, service, unit, instrument and point attributes. A chart can show the same service on several hosts without mixing their counters.

```sh
ekg metrics --project shop --range 1h
ekg metric query --project shop --name http.server.request.duration --source web --range 1h --group-by region
ekg metric query --project shop --name orders --attr-key region --attr-val west --range 24h
```

Use `ekg_metrics` to discover names. For an individual series, call `ekg_metric_query` in the observe profile. `group_by` highlights a dimension on each series. Follow `next_after_series` with `after_series` and preserve the returned window with `from_ms` and `to_ms`. The start is inclusive and the end is exclusive. To isolate one line, use `series_id`.

- **Gauges** show the latest value, sample mean and range. A cumulative up/down sum also behaves as a gauge.
- **Counters** report change, resets, an observed rate per second and coverage. An earlier reading can supply the starting value. Inspect `caveats` for partial windows, gaps, overlap, resets and missing start times.
- **Histograms** combine compatible buckets before estimating percentiles. The response includes bounds. A missing estimate remains empty. Summary quantiles cannot be combined across exports.
- **Exemplars** keep the time, numeric reading and trace and span IDs. Extra filtered attributes are discarded. The report selects up to eight intervals with the highest example readings. A link opens an example from the interval, which can differ from its estimated p95. An unretained trace may have been sampled out or expired.

The default is six series and 24 intervals. Request up to 24 series per page and 120 intervals over 30 days. A single series above 100,000 points or 48 MB of estimated input needs a narrower window. ekg indexes retained metrics on the first start after upgrade.

### Rank groups and keep watching them

Ask “Which checkout routes have the highest p95? Check the sample counts, then show me one slow trace.” In **Metrics → Rank groups**, expand a route to inspect its series. Select **Set an alert** to carry that service, unit and label into a preview. Choose **Pin to dashboard** to save a trend or a single value. These actions appear when a single service and at most one label filter express the entire group.

```sh
ekg metric rank --project shop --name http.server.request.duration \
  --stat p95 --source web --group-by http.route --range 1h --limit 5
ekg metric rank --project shop --name orders --stat rate --group-by @source --range 1h
ekg metric rank --project shop --name queue.depth --stat sum_latest --group-by region,env --order asc
```

`ekg_metric_rank` evaluates all matches before applying the result limit. Omit `group_by` for a combined value or use up to four labels, including `@source` for service and `@series` for individual series. Missing labels are null. When both a resource and a data point use the same key, the point keeps the key and the resource gets a `resource.` prefix. Further collisions use numbered aliases. Use one of `series_ids` as `series_id` with `ekg_metric_query` to inspect that series in the same window.

| Instrument | Statistic | Calculation |
| --- | --- | --- |
| Monotonic OTLP sum | `rate`, `increase` | Sum each series’ measured rate per second or window increase after handling resets and prior baselines. |
| Gauge or custom metric | `avg`, `min`, `max`, `sum_latest` | Weight the mean by recorded samples, take the extremes or add the last recorded value of each series. |
| Histogram | `p50`, `p90`, `p95`, `p99`, `count`, `mean` | Merge matching buckets and counts first. Exponential histograms can use a common coarser scale when the counters align. |

Check `partial`, `contributing`, `min_coverage` and `caveats` before comparing groups. A missing estimate is null and sorts after real values in either order. Empty intervals are omitted. If units or instrument types differ, narrow the selection. Incompatible histogram boundaries leave a gap. Each request can inspect 512 series, 100,000 points and 48 MB of estimated input over up to 30 days. The default is ten groups, with a maximum of 24.

```sh
ekg rules preview --project shop --name slow-checkout --metric metric_p95 \
  --signal-name http.server.request.duration --source web --unit s \
  --attr-key http.route --attr-val /checkout --threshold 0.5 --min-samples 100 --minutes 5 --range 1h
ekg dashboards get --project shop --slug launch
ekg dashboards pin --project shop --slug launch --revision 1 \
  --widget '{"kind":"trend","series":"metric","name":"orders","source":"web","stat":"rate","attr_key":"region","attr_val":"west"}'
```

Use the current dashboard revision returned by `get`. For a metric trend set `stat` to a statistic above. For a `pulse_stat` widget or rule, prefix the statistic with `metric_`, using `metric_gauge_avg` for gauge averages. The rule and pulse fields are `signal_name`, `source` and an optional original instrument `unit`. Histogram sample floors count observations. Other sample floors count recorded points. Incompatible measurements, a unit change between comparison windows or a missing contribution from one of several series hold the current incident state. Inspect the reason in the preview and history. Older `metric_avg`, `metric_latest` and `metric_sum` rules still operate on raw scalar values. Raw readings and trends skip staleness markers.

## Inspect infrastructure

```sh
ekg infra --project shop --range 24h
ekg infra history --project shop --source agent --metric system.cpu.utilization --attr-key host.name --attr-val edge-1
```

**Infrastructure** ranks each resource and metric by its observed peak. Open a time interval to see samples or inspect logs and traces within five minutes of the peak. Set matching host, container or pod attributes on those signals.

Supported inputs include [system CPU and memory gauges](https://opentelemetry.io/docs/specs/semconv/system/system-metrics/), filesystem utilization, process CPU, container CPU and memory utilization, and [Kubernetes pod and container limit ratios](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/receiver/kubeletstatsreceiver/documentation.md). Use ratios with unit `1` or explicit percentages. For split gauges, ekg inverts CPU idle and selects used memory and filesystem values. The peak spans all reported components, including individual cores and mounts. A missing interval has no value.

With the [OpenTelemetry Collector host metrics receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/hostmetricsreceiver), enable the CPU and memory scrapers. Supply `host.id` or `host.name` per machine. A matching utilization gauge takes precedence. Otherwise ekg can derive percentages from the default state series.

- `method=cpu_time_delta` uses aligned changes to the cumulative `system.cpu.time` readings. It divides non-idle time by the sum of idle and non-idle time for the same component. Missing baselines and ambiguous resets can leave gaps.
- `method=memory_state_estimate` divides used bytes by the total of matching, non-overlapping `system.memory.usage` states. On Linux, available memory and cached memory accounting can differ. For an exact provider percentage, enable `system.memory.utilization`. `method=gauge` identifies values based on a utilization instrument.
- The fallback uses up to 100,000 recent readings or 48 MB per instrument and 4,096 groups. Narrow the time range for busy hosts. Pass the returned metric name and resource filters to `ekg infra history` or `ekg_infra_history`.

## Check the collector

```sh
ekg ingest freshness --project shop
ekg ingest freshness --project shop --source web --minutes 15
ekg storage stats --project shop --range 24h
```

**Collector** shows sample and receipt clocks side by side. A delayed stream has missed one expected interval. A stalled stream has missed three. The default grace period is 5 minutes for telemetry, 60 minutes for endpoint checks and 24 hours for profile measurements. Choose a grace period that fits your traffic. Historical arrivals can indicate an intentional replay. A quiet service or intermittent log stream alone cannot establish an outage.

Current status uses the latest retained activity for each source. Historical records predating receipt tracking have no arrival time. Storage reports distinguish instance database files and registered media from per-project counts and recent volume. SQLite can reuse freed pages without shrinking the database file.

## Operate privately

Use the [deployment guide](deploy/README.md) for Docker Compose with automatic HTTPS, a loopback TLS rehearsal, a Linux user service, and tested cold backup, owner preflight (`ekg backup preflight`), paused restore rehearsal (`ekg backup restore`) and cutover (`ekg backup cutover`) steps. To compare collectors and move an existing OpenTelemetry project from Maple with a clean rollback, see the [Maple migration guide](deploy/from-maple.md). Set `EKG_PAUSE_JOBS=1` before starting a restored copy. Restored databases stay held in paused mode until explicit cutover after reviewing overdue jobs and credentials.

Set `EKG_HOME` to choose a private directory, `EKG_PORT` for the listener, `EKG_PROJECT` for the default project and `EKG_RETENTION_DAYS` for signal retention (30 days by default). The default bind address is loopback. Use a TLS reverse proxy and set `EKG_ORIGIN` to the public HTTPS origin for remote access. Use `ekg serve` for environment-managed deployments with `EKG_TOKEN`, `EKG_READ_TOKEN` and `EKG_INGEST_TOKEN`. Use distinct keys generated by `ekg keygen`.

The collector keeps heavy dashboard and MCP requests in a bounded worker pool. Health and ingestion endpoints remain available while reports run. Multi-query comparisons and AI usage reports use a dedicated read snapshot of the local SQLite WAL. An overloaded request can receive HTTP 503. Retry safe reads with backoff. Check delivery receipts before retrying writes.

For Docker, build the [image](Dockerfile) on a native amd64 or arm64 host. Run `docker run -d --name ekg --restart unless-stopped -p 127.0.0.1:7331:7331 -v ekg-data:/data ekg start`. Read the key in a private terminal with `docker exec ekg ekg key owner`. For a cold backup stop the container and copy the entire data volume.

This project is early software on a pre-alpha toolchain. Keep backups, strip secrets before exporting telemetry and verify provider permissions before sending live content. See [MIT](LICENSE) and [third-party notices](licenses/).
