# Move an OpenTelemetry project from Maple to ekg

Keep Maple receiving traffic until you can find the same trace, log and metric in both systems. Start with one service and one safe read. Save your current Collector configuration and SDK settings so you can restore them.

## Choose endpoints and keys

| Setting | Maple | ekg |
| --- | --- | --- |
| OTLP/HTTP base | US `https://ingest.maple.dev`, EU `https://ingest.eu.maple.dev` or your current host | `https://ekg.example.org` or `http://127.0.0.1:7331` on the collector host |
| HTTP paths | `/v1/traces`, `/v1/logs`, `/v1/metrics` | The same three paths |
| OTLP/gRPC | Cloud regional host on 443 with TLS | Optional `EKG_GRPC_PORT` on a trusted network or [gRPC over TLS](compose.grpc.yaml) |
| Authorization | Regional ingest key in `Authorization: Bearer …` or `x-maple-ingest-key` | Separate ingest key in `Authorization: Bearer …` |
| Destination | Organization selected by the key | `X-Ekg-Project` or the default `EKG_PROJECT` |
| HTTP size | 20 MiB compressed, 160 MiB decoded | 4 MiB decoded and up to 4,096 records per batch |

Check [Maple’s ingest reference](https://maple.dev/docs/reference/ingest/) for your deployment. An ekg ingest key can write across projects on its instance. The project header selects a destination and provides no access control. Keep ingest keys in the Collector’s secret store. Give the investigating agent reader access to both systems. An ekg reader key covers the instance, so use a separate instance if projects require isolation.

## Forward one stream to both destinations

If you already have a Collector, add the `otlp_http/ekg` exporter to the existing traces, logs and metrics pipelines. Preserve filters, redaction, sampling and existing receivers. Otherwise use this local Collector configuration, tested with `otelcol` 0.167.0. Replace the hosts and inject `MAPLE_INGEST_KEY`, `EKG_INGEST_KEY` and `EKG_PROJECT` into its environment. Use `orbit` for the project in the examples.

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

Validate with `otelcol validate --config otel-dual-export.yaml` and start or reload the Collector. Keep its unauthenticated receivers on loopback. In a container, loopback refers to the container’s network namespace.

- For a direct SDK, set `OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4318` and `OTEL_EXPORTER_OTLP_PROTOCOL=http/protobuf` on the same host. Clear old endpoint and header overrides for each signal and remove backend keys from the SDK. Check explicit exporter options too.
- The [exporter queue](https://opentelemetry.io/blog/2026/collector-batching-migration/) splits ordinary batches below ekg’s record limit. Large records can still exceed the decoded byte limit. Watch exporter failures and partial rejections. Reduce batch sizes or remove oversized fields at the source.
- A fresh candidate can run with `EKG_PAUSE_JOBS=1` during comparison. This also pauses monitoring, delivery, account sync and retention cleanup. Avoid changing an active instance this way.

## Verify one safe request

Use an existing read-only route that emits a server span, a correlated log and a metric. For a local rehearsal, use two disposable ekg instances with separate keys and point one exporter at each. Give both exporters the same project header.

1. Generate a fresh sampled `traceparent` with `ekg otel --project orbit --source checkout --stack node`. Use it on one safe request. Add an opaque `cutover.probe` attribute to the span, log and metric point in the test instrumentation. Attach the trace exemplar when supported. A trace header alone cannot add metric labels. Remove the unique label after the rehearsal.
2. In [Maple](https://maple.dev/docs/reference/mcp/), look up that trace, the tagged log and the tagged metric using read-only access. Record the trace and span IDs, service, status, duration, severity, metric name, unit, value and timestamp. Keep keys and customer data out of the probe and the agent conversation.
3. On `/mcp/observe` call the four ekg tools below. Replace the angle-bracket values. The same JSON works with `POST /api/tools/` followed by the tool name without `ekg_`, using a reader credential supplied by your HTTP client.

| Tool | Arguments |
| --- | --- |
| `ekg_trace` | `{"project":"orbit","trace_id":"<trace_id>"}` |
| `ekg_search_signals` | `{"project":"orbit","kind":"log","attr_key":"cutover.probe","attr_val":"<probe-id>","range":"1h"}` |
| `ekg_metric_query` | `{"project":"orbit","name":"<metric-name>","attr_key":"cutover.probe","attr_val":"<probe-id>","range":"1h"}` |
| `ekg_ingest_freshness` | `{"project":"orbit"}` |

Check that the trace and log agree on trace and span IDs, and the metric agrees on its labels, unit and value. Check the exemplar link when supplied. Inspect `otlp_24h` for new partial batches and rejected records, and check the Collector’s export errors. Allow the queues to flush. Resolve missing records, unexpected duplicates or redaction differences before moving another service.

## Roll back or finish

**To roll back**, remove `otlp_http/ekg` from all three exporter lists and delete its exporter block. Validate and reload the configuration. Send a fresh probe with a different trace ID and tag. Only Maple should receive this probe. Check that earlier trial data is still readable in ekg. Other sources can continue to increase aggregate counters. If you introduced a Collector only for the trial, restore the original SDK settings before retiring it.

**To finish**, run both destinations long enough to cover the comparison window you need. Review pending jobs before enabling them on the candidate. Remove `otlp_http/maple` from the lists and configuration, validate, reload and repeat the fresh probe in reverse. Once every producer has moved, retire unused ingest credentials and retain read access to the old history as needed.

## What stays in Maple

- ekg accepts new OTLP traces, logs and metrics. It has no importer for Maple’s historical telemetry or Parquet archives. Profiles, Prometheus remote write, product events and session replays need a separate migration plan.
- Recreate dashboards, alerts, error triage, source maps and saved queries. Check each alert on real data before retiring its original.
- Compare the project’s [Maple retention settings](https://maple.dev/docs/reference/retention/) with `EKG_RETENTION_DAYS`. Maple Cloud defaults to 30 days for traces and logs and 90 days for metrics. ekg uses a shared window for raw signals, 30 days by default. Keep the old history available for longer reporting windows.
