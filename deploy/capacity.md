# Size a collector for launch day

A dashboard can slow down while ingestion is still succeeding. Measure both on the machine and disk you intend to use. In the larger rehearsal below, ekg accepted 98,304 spans while a reader investigated the launch. In a separate check, the writer that sent the highest numbered batch read its last trace in 20 ms and got a diagnosis in 910 ms. A burst of 32 simultaneous diagnoses produced eight HTTP 503 responses.

## What to measure on your host

1. Use a disposable home with no production accounts or keys. Start with the example below. Confirm an accepted record and a rejected record appear separately in `ekg ingest freshness`. Retrying a partially successful batch can duplicate data.
2. Replay representative batches while requesting `ekg_pulse` and `ekg_diagnose`. Measure the p95 of both ingest and reads. Monitor resident memory of the collector process and space used by `ekg.sqlite`, its write-ahead log and shared memory together. Also budget for private media and backups.
3. Increase load until the response time stops meeting your needs. A 429 from a metered site calls for checking the site's event budget. Back off with jitter on 503s, limit concurrent reports and try a shorter window. Verify recovery with a known trace and the expected stored count.
4. Repeat on a populated store with your normal retention period and payload sizes. Check `ekg storage stats` before changing retention. More tags, high-cardinality metrics, long traces, media and larger windows can all change the result.

## Two reference runs

Both runs used one native process built with Blood 0.0.25 at [8a8b5dc](https://github.com/britg/ekg/commit/8a8b5dcccf9c77f912ca81daa6cba0d4fdefcc74) from [PR #99](https://github.com/britg/ekg/pull/99) before the squash merge. The host ran macOS 27.0.1 with an 18-core Apple M5 Max and 128 GiB RAM. This was a shared development machine with local storage. Clients ran on the same host over loopback with a fresh HTTP connection per call. The samples describe these short runs only. They exclude TLS, network latency and live social providers.

| Measure | Smaller run | Larger run |
| --- | ---: | ---: |
| Trace batches × valid spans | 192 × 128 | 384 × 256 |
| Stored spans / rejected spans | 24,576 / 48 | 98,304 / 96 |
| Browser sessions / signals | 320 / 960 | 640 / 1,920 |
| All retained signals including 4 social readings | 25,540 | 100,228 |
| Time to last trace batch acknowledgement | 1.95 s | 12.02 s |
| Stored spans per second to last acknowledgement | 12,622 | 8,178 |
| Mixed phase including final reports | 2.28 s | 13.45 s |
| Peak resident memory during mixed phase | 186 MiB | 403 MiB |
| Peak including overload exercise | 225 MiB | 454 MiB |
| Peak database and sidecars, starting at 1.1 MiB | 21.6 MiB | 76.9 MiB |
| Database after clean shutdown | 16.0 MiB | 66.7 MiB |

The table covers the concurrent client loops. It excludes the writer’s separate trace and diagnosis check. Client latency includes connection setup through the last response byte. It excludes JSON generation, compression and client-side parsing. Each cell gives successful request count followed by median, p95 and p99 in milliseconds using nearest ranks. For fewer than 100 requests p99 is the slowest observation.

| Operation | Smaller run | Larger run |
| --- | ---: | ---: |
| Gzipped OTLP/HTTP JSON | 192 · 25 / 62 / 76 | 384 · 78 / 227 / 410 |
| Browser event batch | 64 · 24 / 60 / 73 | 128 · 79 / 226 / 409 |
| Social readings | 51 · 35 / 82 / 146 | 91 · 129 / 348 / 601 |
| Pulse | 24 · 90 / 162 / 175 | 41 · 324 / 624 / 677 |
| MCP diagnosis | 19 · 112 / 214 / 214 | 34 · 339 / 829 / 832 |

No mixed-phase requests failed. The 48 and 96 intentional invalid spans were reported in `partialSuccess.rejectedSpans`, with no locally filtered records. The larger run reported 4,916 failed requests, matching the supplied error spans. After writes stopped, the median of five additional diagnosis calls was 123 ms and 527 ms respectively.

## Pulse and diagnosis under mixed load

An agent asking for a diagnosis needs the totals and evidence. The full Pulse also returns a chart. Both now compute request counts, environment coverage and latency percentiles from the same request sample. The sort keeps only the projected fields. Each report reads its totals, environment counts and chart from one snapshot. Diagnosis skips the chart. The collector can run two read-only snapshots alongside ingestion.

We repeated the larger workload on the same host with [the earlier build](https://github.com/britg/ekg/commit/71fc22f8b311bca4deceedb32128fd702b00bbf8) and [the updated query](https://github.com/britg/ekg/commit/99814ef31bce595cd7fc64ad9e96eeef25e0d614). To exercise distinct percentile ranks, set duration in nanoseconds to `10000000 + 507 × span_number`. Run each version three times on fresh stores, in order A, B, B, A, A, B. Each cell is the median of the three runs with the observed range in parentheses. Timings include local client overhead. Other work on the shared machine varied during the comparison.

| Measurement | Earlier | Updated |
| --- | ---: | ---: |
| Pulse after ingestion, median of five calls | 544 ms (499–597) | 351 ms (342–363) |
| MCP diagnosis after ingestion, median of five calls | 598 ms (532–727) | 307 ms (295–323) |
| Pulse p95 during ingestion | 744 ms (674–837) | 566 ms (552–609) |
| MCP diagnosis p95 during ingestion | 788 ms (741–976) | 628 ms (605–632) |
| OTLP batch p95 during ingestion | 268 ms (219–282) | 121 ms (118–129) |
| Spans per second through the last acknowledgement | 6,019 (5,996–7,930) | 10,956 (10,445–11,281) |
| Peak resident memory during mixed load | 362 MiB (354–390) | 371 MiB (359–376) |
| Peak resident memory including overload | 407 MiB (385–413) | 409 MiB (406–418) |
| Peak database and sidecars | 89 MiB (83–90) | 85 MiB (69–114) |

All six runs retained 100,228 signals, including 98,304 requests and 4,916 failures. Each run verified 640 sessions and the expected p50, p95 and p99 before and after overload. In the updated build, all 110 concurrent Pulse reads reconciled request and failure counts with their environments and 48 chart buckets. Every span in this workload is a request and every error is a failed request.

All mixed requests succeeded. Eight of 32 simultaneous diagnoses returned HTTP 503 in each overload test. Bound report concurrency and allow room for peak disk usage. The extra read connection can increase memory use, and longer snapshots can delay WAL checkpoints. The change adds no persistent index or rollup.

## When several reports overlap

The collector gives a waiting report the next free read-only connection. If both readers stay busy for five seconds, the waiting report returns a `busy` tool error (HTTP 503 on `/api/tools`). A running report can take longer. This helps when you open a quiet project while two large reports are running. In this test the earlier collector put the third report behind the second even when the first connection became free.

We repeated the 100,228-signal workload below six times per build, alternating [the previous collector](https://github.com/britg/ekg/commit/f38b117dfcb0681ea4881fe517478a64930da0d8) (A) and [the changed collector](https://github.com/britg/ekg/commit/a44d52c095acf058502dc220b94fab2f5fd501f5) (B) in order ABBAAB, then BAABBA. After ingestion and before overload, start two HTTP `ekg_pulse` calls for `honey` 180 ms apart. After another 40 ms, request Pulse for an empty project. Let all three finish. Repeat seven times per store.

| Measurement | Previous | Next free reader |
| --- | ---: | ---: |
| Empty project, median of 42 calls | 295 ms | 111 ms |
| Empty project, p95 | 304 ms | 170 ms |
| Finished at least 10 ms ahead of the second report | 0 of 42 | 42 of 42 |
| Pulse p95 during ingestion | 572 ms | 514 ms |
| MCP diagnosis p95 during ingestion | 570 ms | 592 ms |
| OTLP batch p95 during ingestion | 122 ms | 110 ms |
| Peak resident memory during ingestion | 391 MiB | 378 MiB |
| Peak resident memory including overload | 443 MiB | 470 MiB |

The last five rows show medians across six runs. The shared host varied in load. Both builds retained all requests and failures, rejected eight of 32 simultaneous diagnoses during overload and returned matching totals afterward. Short queries waited less in this scenario. Allow for extra peak memory and variation in long-query latency.

## Reproduce the workload

For each run, use a clean environment with a new temporary `EKG_HOME`, `EKG_PROJECT=honey` and an unused loopback port. Run `ekg init` before configuring the fixture. Start `ekg start` after seeding it. Sample `ps -o rss= -p PID` and the file sizes roughly every 100 ms. Sampling can miss short spikes. Create a tab-scoped browser site `honey-site` for `https://honey.example` with `per_minute=10000`. Seed four `ekg record --kind social --source repo --name stars --value N` readings with N from 1 to 4. Use the reader key for reports and the ingest key only for OTLP.

Start seven clients together, each waiting for its own response before sending again. The reference client used Python 3.15 standard-library HTTP and gzip level 1. Use 64 rounds per writer with 128 valid spans per trace batch for the smaller run, or 128 rounds with 256 spans for the larger run.

- **Three trace writers** each send one `POST /v1/traces` per round. Use the batch shape below with unique hexadecimal IDs, service `shop`, 10 ms root server spans and current timestamps. Interleave batch numbers across the three writers starting at zero. Number spans across the whole run with `batch_number * spans_per_batch + index_in_batch`, starting both indices at zero. Set `status.code=2` when that number is divisible by 20. Append an empty span to every fourth batch starting at zero.
- **One browser writer** sends one `POST /b/honey-site/events` per round with the configured Origin. Put 15 events in `{"events":[…]}`, five new sessions with unique 32-character lowercase hexadecimal IDs with two page views (`/hello`, `/shop`) each followed by one event. Use `signup` for three sessions and `checkout` for two. Use `{"kind":"pageview","session":"0000000000000000000000000000c34f","path":"/hello","campaign":"first"}` as the first page view. Keep the same session and campaign, change the path for the second view, then use `kind: "event"` and add `name` to a copy of the first view.
- **Three readers** request `POST /api/tools/ekg_social_series`, `POST /api/tools/ekg_pulse` and MCP `tools/call` with `ekg_diagnose` on `/mcp/pulse`, one operation per client. Pass `{"project":"honey"}` each time. Stop each reader after the same round count or once all writers finish. The writer of the highest numbered batch also reads its last trace with `ekg_trace` and calls `ekg_diagnose` on `/mcp/pulse` before finishing.

Check the totals and the last trace. Send a 15-event batch to a separate site configured for 10 signals per minute and expect HTTP 429. Then issue 32 concurrent diagnoses from a barrier. In each reference run 24 succeeded, eight returned 503, and the next trace, Pulse and diagnosis reads succeeded with unchanged counts. Actual scheduling will vary. Stop the collector before measuring the final database size.

## Try one batch

Run this from a shell with `ekg`, `curl`, `jq` and `gzip` on the absolute PATH. It uses a temporary home on port 17839 and cleans up its own collector. The simplified batch sends 128 valid spans and one malformed record. Expect one rejection, the receipt and two `true` results.

```sh
env -i PATH="$PATH" sh <<'RUN'
set -eu
umask 077
EKG_HOME=$(mktemp -d)
export EKG_HOME HOME="$EKG_HOME" EKG_PORT=17839 EKG_PROJECT=honey EKG_LISTEN=127.0.0.1
cd "$EKG_HOME"
ekg init --json >/dev/null
ekg up --json >/dev/null
trap 'ekg down --json >/dev/null && cd / && rm -rf "$EKG_HOME"' EXIT
jq -n --argjson t "$(date +%s)" '
  def digits($n): ("0" * $n + tostring)[-$n:];
  {resourceSpans: [{
    resource: {attributes: [{key: "service.name", value: {stringValue: "shop"}}]},
    scopeSpans: [{spans: ([range(1;129) | {
      traceId: digits(32), spanId: digits(16), kind: 2, name: "GET /shop",
      startTimeUnixNano: ((($t-1)|tostring) + "990000000"),
      endTimeUnixNano: (($t|tostring) + "000000000")
    }] + [{}])}]
  }]}' | gzip -1 > "$EKG_HOME/batch.gz"
printf 'Authorization: Bearer %s\n' "$(ekg key ingest)" |
  curl -fsS --noproxy '*' -H @- -H 'X-Ekg-Project: honey' \
    -H 'Content-Type: application/json' -H 'Content-Encoding: gzip' \
    --data-binary @"$EKG_HOME/batch.gz" "http://127.0.0.1:$EKG_PORT/v1/traces"
printf '\n'
ekg ingest freshness --project honey | jq -e '.otlp_24h[] | select(.stored == 128 and .invalid_records == 1)'
ekg call ekg_trace '{"project":"honey","trace_id":"00000000000000000000000000000128"}' | jq -e '.count == 1'
ekg call ekg_pulse '{"project":"honey"}' | jq -e '.current.spans == 128'
RUN
```
