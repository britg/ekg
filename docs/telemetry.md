[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Send your first trace

Configure OTLP over HTTP or gRPC, confirm what arrived, filter sensitive fields and audit the setup.

Start the [collector](setup.md#install) and use the project from `ekg init`. If you already send OpenTelemetry to Maple, follow the [dual export guide](../deploy/from-maple.md) to compare both destinations.

- [Send the first signals](#send-the-first-signals)
- [Use a gRPC exporter](#use-a-grpc-exporter)
- [Tag CI pipeline and task spans](#tag-ci-pipeline-and-task-spans)
- [Check what the exporter delivered](#check-what-the-exporter-delivered)
- [Audit the setup](#audit-the-setup)
- [Filter incoming data](#filter-incoming-data)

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

## Use a gRPC exporter

OTLP/HTTP is enabled by default. To accept OTLP/gRPC on the same process, set `EKG_GRPC_PORT` to a different port before startup. Restart an existing collector under its normal service manager to change ports. For a fresh local instance run the following.

```sh
export EKG_GRPC_PORT=4317
ekg up --json
ekg doctor --json
ekg otel --protocol grpc --project shop --stack python --source storefront
```

Use the returned `local_setup` in a private shell. The gRPC endpoint accepts unary Export calls for traces, logs and metrics with `identity` or `gzip` compression (`grpc-accept-encoding: identity,gzip`) up to 4 MiB decoded. `deflate` and `zstd` are supported on OTLP/HTTP only; unsupported `grpc-encoding` values return non-retryable `UNIMPLEMENTED` with `grpc-accept-encoding: identity,gzip`. Omit `/v1` paths and use lowercase metadata keys. Direct HTTP/2 on the host is cleartext. For remote apps set `EKG_GRPC_ORIGIN` to your trusted HTTPS endpoint and keep the direct port on a private network. The [Compose overlay](../deploy/README.md#optional-otlp-over-grpc) handles TLS and routes HTTP and gRPC on one hostname.

**How requests are counted** — a server span whose upstream parent is outside this project's stored trace counts once. Internal framework startup, Node DNS or socket client spans, and CI pipeline or task spans stay in the trace explorer without counting toward application request health. In the span explorer, use `span_scope=project` for request entries or `span_scope=all` to inspect every span. The setup probe counts as traffic. It does not create a human session.

## Tag CI pipeline and task spans

OpenTelemetry [CI/CD span semantic conventions](https://opentelemetry.io/docs/specs/semconv/cicd/cicd-spans/) model a pipeline run as a `SERVER` span and each nested job or step as an `INTERNAL` task span. Tag both with their explicit result attributes so ekg separates CI runs from application request health while preserving the full trace, duration, task identity and build outcome for inspection:

- **Pipeline run span (`SERVER`)** — set `cicd.pipeline.result` to a non-empty string such as `success`, `failure`, `error`, `timeout`, `cancellation` or `skip`. Include resource or run metadata such as `cicd.pipeline.name`, `cicd.pipeline.run.id`, `cicd.pipeline.run.url.full` and optional `cicd.pipeline.action.name` (`BUILD`, `RUN`, `SYNC`).
- **Pipeline task span (`INTERNAL`)** — set `cicd.pipeline.task.run.result` to a non-empty outcome string alongside `cicd.pipeline.task.name`, `cicd.pipeline.task.run.id` and `cicd.pipeline.task.run.url.full`.

Spans carrying a non-empty string `cicd.pipeline.result` or `cicd.pipeline.task.run.result` are excluded from pulse, diagnosis, service summaries, error groups and regressions, comparisons, digests, release checks, latency percentiles and request or latency SLOs—both for new OTLP data and retained traces after upgrade. Raw CI spans remain searchable (`ekg search --kind span --attr-key cicd.pipeline.result`) and inspectable in **Trace detail** and `ekg inspect span`.

When a build calls an application, the service diagnosis summarizes the application spans. Open the full trace to see the build and its tasks alongside them. A period containing only builds provides no application baseline for a digest.

An ordinary application request that carries deployment or build provenance (such as `cicd.pipeline.run.id`, `cicd.pipeline.name` or `vcs.ref.head.revision`) without `cicd.pipeline.result` or `cicd.pipeline.task.run.result` continues to count as application traffic.

## Check what the exporter delivered

Open **Collector** or ask “Did any of yesterday’s logs get rejected, or did our rules filter them out?” Run `ekg ingest freshness --project shop` without a source, or call `ekg_ingest_freshness`. The `otlp_24h` list groups acknowledged nonempty exports by signal and transport over the current minute and 1,439 preceding minutes.

- `stored` counts saved spans, log records or metric points. `filtered` counts valid records dropped by the project’s ingest rules. `rejected` counts invalid records from partly accepted batches. Each row includes the partial batch count, the latest occurrence and separate invalid-record and field-limit counts. These project totals are omitted for a source-filtered query.
- A mixed batch gets [OTLP partial success](https://opentelemetry.io/docs/specs/otlp/). HTTP returns 200 and gRPC returns OK. Read `partialSuccess.errorMessage` and `rejectedSpans`, `rejectedLogRecords` or `rejectedDataPoints` in JSON, or the corresponding protobuf fields. Fix the invalid records. **Replaying the whole batch can duplicate accepted records.**
- A malformed envelope, a batch over 4,096 records or an entirely invalid batch fails as a unit. Check exporter errors for requests that failed in full. They do not appear in `otlp_24h`. The separate `/api/events` endpoint keeps its all-or-nothing validation.

For a structured [OpenTelemetry log](https://opentelemetry.io/docs/specs/otel/logs/data-model/), filter on the event class and inspect the body separately.

```sh
ekg search --project shop --kind log --event-name cart.changed --range 1h
```

Use **Logs → Log event name** to run the same search. `otel.event_name` keeps the event name when a message is present. Maps and arrays retain their structure in `otel.log.body`. Long structured bodies use a short summary in the signal list. Standard and project redaction rules apply before storage. Original text in unstructured messages can contain personal data.

## Audit the setup

Run `ekg audit --project shop --range 24h`, ask for `ekg_audit_setup` or open **Reliability → Setup audit**. Findings include the evidence count, a recommended action and a read-only follow-up call. The audit reads current configuration and stored data. It makes no network requests. A configured notification route still needs a real delivery test.

- Check for missing or rejected credentials, approaching expiry, quiet exporters, stalled inbox watches, unconfirmed posts and alert priorities with no destination.
- Check release attributes, trace identifiers and repeated health probes using up to 10,000 recent spans across the 16 highest-volume services in the sample. A parent that falls outside the sample may be in a different service, time range or sampling policy.
- Review common identity keys on up to 2,000 recent records with attributes up to 8 KiB. This limited check cannot establish that telemetry is free of personal information.
- Investigate campaigns with clicks and no tagged page view. Bots, consent, missing campaign tags and disabled scripts can all contribute.

## Filter incoming data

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

## Related guides

- [Read the project’s pulse](reports.md)
- [Investigate a service](traces.md)
- [Connect a website](web.md)
