# Migrate an OpenTelemetry project from Maple to ekg

Run an OpenTelemetry Collector in front of your instrumented services to forward traces, logs and metrics to Maple and ekg in parallel. Verify parity on one tagged request before deciding whether to cut over or roll back.

Keep your existing Maple organization active during evaluation. Do not replay live writes or export secrets into test signals.

## Endpoint, protocol and authentication differences

| Setting | Maple (Cloud / Self-hosted) | ekg |
| --- | --- | --- |
| OTLP/HTTP base URL | US: `https://ingest.maple.dev`<br>EU: `https://ingest.eu.maple.dev`<br>Local: `http://127.0.0.1:4318` | `https://<your-ekg-host>`<br>Local: `http://127.0.0.1:7331` |
| OTLP/HTTP paths | `/v1/traces`, `/v1/logs`, `/v1/metrics` | `/v1/traces`, `/v1/logs`, `/v1/metrics` |
| OTLP/gRPC | Cloud: same host on port `443` (TLS).<br>Self-hosted/Local: HTTP only (no gRPC). | Optional. Local cleartext `EKG_GRPC_PORT=4317`, or port `443` behind TLS via [`compose.grpc.yaml`](compose.grpc.yaml). |
| Wire encoding & compression | Protobuf (recommended) or JSON; `gzip` only (`deflate`, `zstd`, `br` return `415`). | Protobuf or JSON; `identity`, `gzip` or `deflate` (`zstd`, `br` return `415`). |
| Batch limits | Cloud: 20 MiB compressed / 160 MiB decompressed per request. | 4 MiB decoded body and at most 4,096 records per batch. |
| Ingest auth | Write-only ingest key (`maple_sk_…`, `maple_pk_…`, `maple_src_…` or `MAPLE_LOCAL_INGEST_KEY`) via `Authorization: Bearer <key>` or `x-maple-ingest-key: <key>`. | Instance-wide write-only ingest key (`ekg key ingest` or `EKG_INGEST_TOKEN`) via `Authorization: Bearer <key>`. `x-maple-ingest-key` is not accepted. |
| Project / tenant routing | Bound to the ingest key and regional host. | `X-Ekg-Project: <slug>` (HTTP) or lowercase `x-ekg-project: <slug>` (gRPC metadata). Defaults to `EKG_PROJECT`. |
| Read-only query / MCP auth | Scoped API/MCP key (`maple_ak_…`), OAuth or `MAPLE_LOCAL_ACCESS_TOKEN`. | Separate reader key (`ekg key reader` or `EKG_READ_TOKEN`) for `/mcp`, `/mcp/{profile}` and `/api/tools/{name}`. Reserve the owner key (`ekg key owner` / `EKG_TOKEN`) for administrative changes. |

Two operational details to account for before parallel forwarding:

- **Use `gzip` compression** on both exporters so payloads satisfy both Maple and ekg.
- **Cap exporter batch sizes** for ekg. OpenTelemetry Collector's `sending_queue.batch.min_size` defaults to `8192`, which exceeds ekg's 4,096-record batch limit and will fail validation if you set `max_size` lower than `min_size`. Set both `min_size` and `max_size` (for example `min_size: 1024`, `max_size: 2048`).
- **Keep ekg passive during initial comparison** if needed by setting `EKG_PAUSE_JOBS=1` on the candidate ekg deployment. OTLP intake and read-only queries still run while alerts, monitoring, sync and retention cleanup stay paused.

## 1. Forward to Maple and ekg in parallel

Route application exporters to a local OpenTelemetry Collector (`OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4318`), then let the Collector fan out to both destinations. Adding or removing a backend later requires only a Collector config reload, with no application code changes.

The configuration below uses current OpenTelemetry Collector component names (`otlp_http`, tested on `otelcol` v0.167.0). On older Collectors that do not recognize `otlp_http`, replace `otlp_http/` with `otlphttp/`. Read ingest keys from environment variables so no secret is stored in the config file.

```yaml
# otel-dual-export.yaml
extensions:
  health_check:
    endpoint: 127.0.0.1:13133

receivers:
  otlp:
    protocols:
      http:
        endpoint: 127.0.0.1:4318
      grpc:
        endpoint: 127.0.0.1:4317

processors:
  memory_limiter:
    check_interval: 1s
    limit_mib: 512
    spike_limit_mib: 128

exporters:
  otlp_http/maple:
    # Use https://ingest.eu.maple.dev for EU organizations,
    # or your self-hosted Maple URL.
    endpoint: https://ingest.maple.dev
    compression: gzip
    headers:
      Authorization: "Bearer ${env:MAPLE_INGEST_KEY}"
    sending_queue:
      batch:
        min_size: 1024
        max_size: 2048

  otlp_http/ekg:
    endpoint: https://ekg.example.org
    compression: gzip
    headers:
      Authorization: "Bearer ${env:EKG_INGEST_KEY}"
      X-Ekg-Project: "${env:EKG_PROJECT}"
    sending_queue:
      batch:
        min_size: 1024
        max_size: 2048

service:
  extensions: [health_check]
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter]
      exporters: [otlp_http/maple, otlp_http/ekg]
    logs:
      receivers: [otlp]
      processors: [memory_limiter]
      exporters: [otlp_http/maple, otlp_http/ekg]
    metrics:
      receivers: [otlp]
      processors: [memory_limiter]
      exporters: [otlp_http/maple, otlp_http/ekg]
```

Supply `MAPLE_INGEST_KEY`, `EKG_INGEST_KEY` and `EKG_PROJECT` from your secret manager when starting the Collector, and validate the file first:

```sh
otelcol validate --config otel-dual-export.yaml
```

If you use OTLP/gRPC instead of OTLP/HTTP, configure `otlp_grpc/maple` (`endpoint: ingest.maple.dev:443`) and `otlp_grpc/ekg` (`endpoint: ekg.example.org:443` with [`compose.grpc.yaml`](compose.grpc.yaml)) using lowercase metadata keys (`authorization` and `x-ekg-project`).

## 2. Compare one tagged trace, log and metric

An operator or agent can verify parity across both collectors using one safe, read-only request—never replay live customer writes or attach tokens, credentials or personal data to probe attributes.

1. **Send one tagged request** to a safe read-only route (or run a local probe through the Collector) carrying:
   - a known W3C `traceparent` (`00-<trace_id>-<parent_span_id>-01`) so the server span and its correlated logs share one `trace_id`,
   - an opaque correlation attribute (for example `cutover.probe=<probe-id>`) on the span, a correlated log record and a metric data point (with a trace exemplar when your SDK supports exemplars).
   - You can generate a fresh probe trace ID with `ekg otel --project <slug> --source <service> --stack <stack>`.

2. **Query ekg with a read-only key only.** Give an agent only the ekg reader key (`EKG_READ_TOKEN` / `ekg key reader`) or connect it to `/mcp/observe`. Do not expose the owner key or ingest key to a read-only comparison agent.

   Using the public read-only tool HTTP endpoints (`POST /api/tools/{name}` with `Authorization: Bearer $EKG_READ_TOKEN`) or the matching MCP tools (`ekg_trace`, `ekg_search_signals`, `ekg_metric_query`, `ekg_ingest_freshness`):

   ```sh
   # 1. Correlated span + logs for the probe trace
   curl -fsS -X POST "https://ekg.example.org/api/tools/trace" \
     -H "Authorization: Bearer $EKG_READ_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"project":"orbit","trace_id":"<trace_id>"}'

   # 2. Tagged log record (confirm trace_id and span_id match the span)
   curl -fsS -X POST "https://ekg.example.org/api/tools/search_signals" \
     -H "Authorization: Bearer $EKG_READ_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"project":"orbit","kind":"log","attr_key":"cutover.probe","attr_val":"<probe-id>","range":"1h"}'

   # 3. Tagged metric series (confirm value, unit, labels and retained exemplar)
   curl -fsS -X POST "https://ekg.example.org/api/tools/metric_query" \
     -H "Authorization: Bearer $EKG_READ_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"project":"orbit","name":"<metric-name>","attr_key":"cutover.probe","attr_val":"<probe-id>","range":"1h"}'

   # 4. OTLP intake counts and rejections (confirm stored > 0, rejected == 0)
   curl -fsS -X POST "https://ekg.example.org/api/tools/ingest_freshness" \
     -H "Authorization: Bearer $EKG_READ_TOKEN" \
     -H "Content-Type: application/json" \
     -d '{"project":"orbit"}'
   ```

3. **Query Maple with read-only credentials** (a read-scoped `maple_ak_…` key, Maple MCP or `maple` CLI):
   - Trace and correlated logs: `maple trace <trace_id>` or MCP `inspect_trace`
   - Tagged log: `maple logs` filtered by `trace_id` / attribute or MCP `search_logs`
   - Tagged metric and exemplars: `maple metrics` or MCP `list_metrics` / `get_metric_exemplars`

4. **Check parity before deciding:**
   - The trace exists in both backends with matching `trace_id`, root/server span name, status and duration.
   - The log record links to the same `trace_id` and `span_id` and preserves expected severity and attributes.
   - The metric point matches in name, unit, labels and value (and, if sent with an exemplar, `exemplars[].retained` is `true` in `ekg_metric_query`).
   - `ekg_ingest_freshness` reports `otlp_24h` rows for `traces`, `logs` and `metrics` with `rejected: 0` and `partial_batches: 0`.
   - No secret values appear in stored attributes (ekg automatically redacts common secret keys, query strings and SQL parameters before storage).

## 3. Roll back or finish the cutover

### Clean rollback to Maple

To stop sending to ekg without interrupting Maple:

1. Remove `otlp_http/ekg` from the `exporters` list of `traces`, `logs` and `metrics` in `otel-dual-export.yaml` (leaving only `[otlp_http/maple]`) and delete the `otlp_http/ekg` exporter block.
2. Validate and reload or restart the Collector.
3. Send one new tagged probe (`cutover.probe=<post-rollback-id>`).
4. Confirm:
   - Maple receives the new trace, log and metric.
   - ekg returns `0` items for the post-rollback `trace_id`, log tag and metric tag, and its `ingest_freshness` `otlp_24h` `stored` totals stop incrementing.
   - Earlier data captured in ekg during the trial remains readable until you retire the candidate instance or its retention expires.

### Complete the cutover to ekg

Once parity holds across real traffic and ekg has accumulated the lookback window you need:

1. If `EKG_PAUSE_JOBS=1` was set on ekg, set `EKG_PAUSE_JOBS=0` and recreate/restart ekg so alerts, uptime monitors and retention cleanup become active.
2. Remove `otlp_http/maple` from the Collector pipelines (leaving `[otlp_http/ekg]`), or point application SDKs directly at ekg using `ekg env --otel` and `ekg otel`.
3. Send a verification probe and confirm ekg receives it while Maple stops receiving new signals.
4. Revoke unused Maple ingest keys once traffic to Maple reaches zero. Keep Maple read-only (or archive sealed data with `maple archive` on self-hosted/local setups) until historical lookback is no longer needed.

## Unsupported signals, history and retention differences

| Area | Maple | ekg | Migration impact |
| --- | --- | --- | --- |
| Historical telemetry import | Stored in ClickHouse (Cloud or self-hosted); local `maple archive` exports Parquet. | Local SQLite store; no Maple history or Parquet importer. | No backfill. Run parallel forwarding until ekg holds your required lookback window, and keep Maple read-only for older history. |
| Dashboards, alerts, source maps & error state | Managed in Maple UI / REST API v2. | Private dashboards, alert rules, SLOs, error triage and JS source maps (`ekg sourcemaps add`) are managed separately in ekg. | Recreate needed alerts, dashboards and source map uploads in ekg before retiring Maple. |
| Signals outside standard OTLP traces/logs/metrics | Accepts OTLP profiles (`/v1/profiles`), Prometheus remote write (`/v1/prometheus/write`), Maple product events (`/v1/events`) and browser session replays (`/v1/sessionReplays/*`, `/v1/sessionEvents`). | Accepts OTLP `/v1/traces`, `/v1/logs` and `/v1/metrics`, plus ekg's own `/api/events` and origin-scoped browser script (`/b/CODE/v1.js`). Does **not** accept OTLP profiles, Prometheus remote write or Maple session replays. | Keep Maple or another backend for continuous profiles, Prometheus remote write or session replay recordings, or switch Prometheus scrapes to an OTel Collector `prometheus` receiver exporting OTLP metrics. |
| Retention tiers | Cloud defaults: spans 30d, logs 30d, metrics 90d, profiles 14d, session replays 30d, product events 365d, error occurrences 90d, per-minute rollups 90d, hourly trace/log rollups 365d, audit logs 6 years. Per-signal configurable (3–730d on Cloud). | Single instance-wide `EKG_RETENTION_DAYS` (1–3650d, default `30`) applied uniformly to raw signals, ingest activity, issue history and rule checks. No separate 365-day rollup tier. | Increase `EKG_RETENTION_DAYS` before cutover if you need more than 30 days (for example `90` to match Maple's default metric retention) and size disk accordingly. |
| Query languages | Supports ClickHouse SQL (`run_sql`) and PromQL (`query_promql`). | Structured CLI, HTTP `/api/tools/*` and MCP queries over local SQLite. | Translate any automation that relies on raw ClickHouse SQL or PromQL to ekg's CLI, HTTP tool endpoints or MCP tools. |

## Local rehearsal before touching Maple

Before changing production exporters, you can rehearse the exact Collector dual-export and rollback loop locally using two disposable `ekg serve` instances on loopback ports (both with `EKG_PAUSE_JOBS=1` and distinct keys from `ekg keygen`) plus a temporary `otel/opentelemetry-collector` container:

1. Point `otlp_http/primary` and `otlp_http/candidate` at the two local loopback receivers and send one correlated trace, log and metric through the Collector.
2. Query both receivers with their reader keys via `/api/tools/trace`, `/api/tools/search_signals`, `/api/tools/metric_query` and `/api/tools/ingest_freshness` and verify matching receipts with `rejected: 0`.
3. Remove `otlp_http/candidate`, restart the Collector, send a second probe, and confirm only `primary` receives it while `candidate` keeps the first probe intact and its `otlp_24h` counters stop advancing.
