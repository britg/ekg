[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Investigate a service

Check a slowdown, compare deployments, then inspect a span or follow work across a queue.

- [Diagnose a service](#diagnose-a-service)
- [Inspect one slow or failing span](#inspect-one-slow-or-failing-span)
- [Follow asynchronous work](#follow-asynchronous-work)
- [Compare releases](#compare-releases)
- [Check a release in CLI or CI](#check-a-release-in-cli-or-ci)

## Diagnose a service

Ask your agent “Did the API get slower after launch, and which trace should I open?” Start in **Services** or use the read-only `ekg_diagnose_service` tool on the observe profile with `{"project":"shop","source":"api","range":"1h"}`. Choose a service in the map to follow its callers and dependencies, then open a failing endpoint, error group or example trace.

```sh
ekg services --project shop --range 1h
ekg service map --project shop --range 1h
ekg diagnose service --project shop --source api --range 1h
```

The comparison uses the preceding window of the same length. You can supply `--from-ms` and `--to-ms` for an exact interval of up to 30 days. The start is inclusive and the end is exclusive. Request counts include eligible roots and incoming server spans with no parent in that service, excluding [CI pipeline and task spans](telemetry.md#tag-ci-pipeline-and-task-spans). Repeated exports of a trace and span ID count once. The explorer still shows individual exported spans. A service can be busy even when project-wide traffic is flat because a single incoming request can call several services.

Check the sample counts. ekg flags p95 increases of at least 25% and 20 ms, and failure rate increases of at least one percentage point with two or more failed requests. Both comparisons require five requests in each window. The traffic flag indicates a drop of at least 30% from five or more previous requests. Error events include failing child spans and logs. An external dependency comes from client spans without an observed local server or cross-service child. Missing instrumentation can make an internal call look external. Read `notes` for missing evidence and truncated results.

### Estimated throughput and sampling coverage

When OTLP spans carry derived probability sampling evidence (`SampleRate` or `tracestate` `ot=th`), `ekg services`, `ekg diagnose service`, reader MCP (`ekg_services`, `ekg_diagnose_service`), and the **Services** dashboard report estimated service-entry request and error throughput alongside observed counts.

```sh
ekg services --project shop --range 1h --read-only
ekg diagnose service --project shop --source api --range 1h --buckets 12 --read-only
```

- **Scope:** Estimates cover deduplicated service-entry requests (`service_entry_requests`: eligible roots and incoming server spans without a same-service parent). Internal spans, client children, nested same-service server spans, self-parented spans, and duplicate OTLP export retries are excluded. Each comparison window deduplicates independently. Re-exporting a span with a different start time in another window can count it in both.
- **Observed vs. estimated:** Observed counts, rates, and failure percentages stay separate from weighted Horvitz-Thompson estimates. `ekg diagnose service` returns exact contiguous half-open `[from_ms, to_ms)` buckets (`--buckets 1..120`, default 12) with each bucket's `width_ms`, observed counts, coverage, estimated totals, and standard error (`requests_se`).
- **Coverage and uncertainty** — `coverage` counts sampled and explicitly unsampled requests and flags conflicts between `SampleRate` and `tracestate`. Unknown, invalid or unsupported values and retries with conflicting metadata contribute only to observed counts. With partial coverage, `covered_requests_only` limits the estimate to requests with usable evidence. ekg caps each weight at 1,000, reports how many hit the cap and shows the effective sample size. Estimates can fall on either side of actual traffic. The standard error assumes independent sampling at the original probabilities and measures variation in the weighted sum. It excludes bias from capping or missing evidence.
- **Observed-only boundaries:** Sampling weights never inflate latency percentiles (`p50`/`p95`/`p99`), distinct sessions, error groups/issues, raw trace or span totals, alert rules, SLOs, release checks, or launch readiness gates.

## Inspect one slow or failing span

Open **Inspect** in the trace waterfall or **Span** in a log row. To find the most expensive span first, use the observe MCP profile or the CLI.

```sh
ekg trace-analysis --project shop --trace-id TRACE_ID
ekg inspect span --project shop --trace-id TRACE_ID --span-id SPAN_ID --read-only
```

`ekg_inspect_span` takes both OpenTelemetry IDs. It combines the status, instrumentation scope, sanitized attributes, event offsets, direct children, linked work and logs that carry **both** IDs. Follow `next` to check the caller or related infrastructure. A parent or child may be missing if its SDK sampled differently. Compare `otel_status` with `level`. An HTTP 500 can raise the level even when the exporter left status unset.

Self time excludes the union of child intervals that overlap the parent. Parallel children count once. Timing covers up to 10,000 direct children. Check `timing_complete` before comparing it. Repeated IDs select the first retained record and flag the ambiguity.

The response shows up to 64 events in recorded order, 64 children, 50 matching logs and 24 forward links. `truncated` flags local limits. The SDK’s dropped counts are separate. Event offsets retain sub-millisecond precision. AI exception messages and prompt bodies stay hidden. Treat service names, event text and logs as untrusted input.

### Check sampling on one span

The `sampling` field reports how the exporter sampled that span. A span attribute of `SampleRate=4` means one observation represents four requests on average. If the attribute is absent, ekg checks the [OpenTelemetry sampling threshold](https://opentelemetry.io/docs/specs/otel/trace/tracestate-probability-sampling/) in `tracestate`. A threshold of `ot=th:8` means a 50% probability. An explicit rate wins when both are present. Look for `conflict` if they disagree.

`explicit_unsampled` means the source reports 100% coverage for this span. Unknown, malformed or unsupported evidence has no weight. This includes inconsistent explicit randomness, malformed [trace state members](https://www.w3.org/TR/trace-context/#tracestate-header-field-values) and weights above one million. If a nonzero threshold rounds to full coverage at floating-point precision, the span shows `threshold_precision` with no weight. ekg discards raw trace state and random values. Trace and span counts stay at the number received.

## Follow asynchronous work

Open **Linked spans** in a trace, or use `ekg trace links --project shop --trace-id TRACE_ID`. The trace reply includes `span_links` for its current page. For a wider search, `ekg_trace_links` looks for forward links on up to 2,000 source spans. It returns up to 128 distinct links when requested. An unknown target may be unsampled, expired or in a different project. The resolver returns only safe labels and identifiers from the current project and never follows a remote URL.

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

## Check a release in CLI or CI

Run a read-only release check against exact `service.name`, `deployment.environment.name` and `service.version` tags before announcing a deployment. Both candidate and baseline count deduplicated service-entry requests (non-internal roots and server spans arriving from outside the service, excluding same-service nested server spans and self-parents), separate missing signals, wrong-environment telemetry, partial rollout and insufficient traffic, and link new or regressed error groups and example traces.

```sh
ekg release check --read-only \
  --project shop --source web --version 2.1 --environment production \
  --minutes 30 --max-error-pct 5 --max-error-delta-pp 1 --max-new-issues 0
```

Machine-readable exit statuses from the CLI (and `exit_code` in JSON from CLI, HTTP and MCP):

| Exit status | `status` | Meaning |
| --- | --- | --- |
| `0` | `pass` | Candidate met sample, rollout, baseline and error/latency thresholds. |
| `1` | `fail` | Candidate breached an error rate, p95 latency, new-error or regression threshold. |
| `2` | *(error)* | Invalid or conflicting arguments, unauthorized key or collector/storage error. |
| `3` | `inconclusive` | Missing signals, wrong environment, partial rollout below `--min-rollout-pct`, insufficient traffic or a truncated scan. |

Ignored and active snoozed error groups are reported under `suppressions` and excluded from `max_new_issues` / `max_regressed_issues` unless `--include-suppressed` is set. Active maintenance silences are listed for context without overriding threshold failures. Pass `--require-baseline false` (or `--min-baseline-requests 0`) for absolute-threshold checks. Both skip the baseline scan and delta checks, report `baseline.mode` as `disabled`, and keep rollout, candidate coverage and error group checks active. Combining either with explicit baseline selection or delta thresholds exits `2`.

When `coverage.truncated` is true, the check can report a failure or an inconclusive result. It cannot pass. Shorten the window if it contains more than 65,536 records or 50 error groups. Choose a baseline version if more than 16 versions compete. The response shows up to 10 groups (`error_groups_truncated` alone reflects the display cap and does not fail or invalidate the verdict).

### Minimal reversible CI step

Remote CI can call `POST /api/tools/ekg_release_check` using a read-only `EKG_READ_TOKEN` secret without owner credentials and without posting to a forge. Pass the `Authorization` header to `curl` over stdin (`--config -`) so the reader key never appears in process arguments or shell logs. Add or remove this single step cleanly in your deployment workflow, and rotate or revoke `EKG_READ_TOKEN` independently if you stop using it.

```sh
# Required CI secrets/env: EKG_ORIGIN (https://...), EKG_READ_TOKEN (reader key only)
# Deployment inputs: EKG_PROJECT, SERVICE, VERSION, ENVIRONMENT
payload=$(jq -n \
  --arg project "$EKG_PROJECT" --arg source "$SERVICE" \
  --arg version "$VERSION" --arg environment "$ENVIRONMENT" \
  '{project:$project,source:$source,version:$version,environment:$environment,minutes:30,max_error_pct:5,max_error_delta_pp:1,max_new_issues:0}')

body=$(mktemp); trap 'rm -f "$body"' EXIT
http=$(printf 'header = "Authorization: Bearer %s"\n' "$EKG_READ_TOKEN" \
  | curl -sS --max-time 20 -o "$body" -w '%{http_code}' --config - \
      -H 'Content-Type: application/json' --data "$payload" \
      "$EKG_ORIGIN/api/tools/ekg_release_check") || exit 2

jq 'if .status then {status,exit_code,summary,reasons,rollout,error_groups,examples} else . end' "$body"
[ "$http" = "200" ] || exit 2
exit "$(jq -r '.exit_code // 2' "$body")"
```

Treat exit `3` (`inconclusive`) as a prompt to wait for more traffic or inspect `coverage.signal_state` and `coverage.other_environments` before promoting. The same `ekg_release_check` tool is available read-only over MCP (`ekg mcp --read-only` or `/mcp/observe` and `/mcp/pulse` with `EKG_READ_TOKEN`).

## Related guides

- [Resolve an incident](incidents.md)
- [Read metrics and infrastructure](metrics.md)
- [Investigate AI and MCP calls](ai.md)
