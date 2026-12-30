[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Read metrics and infrastructure

Compare hosts, break down a metric by label and follow exemplars to traces.

- [Inspect a metric by label](#inspect-a-metric-by-label)
- [Rank groups and keep watching them](#rank-groups-and-keep-watching-them)
- [Inspect infrastructure](#inspect-infrastructure)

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

## Rank groups and keep watching them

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

### Follow one Kubernetes workload

ekg uses the [OpenTelemetry Kubernetes attributes](https://opentelemetry.io/docs/specs/semconv/resource/k8s/) supplied with each reading. It keeps `k8s.namespace.name`. For the cluster, node and pod, it prefers `k8s.cluster.uid`, `k8s.node.uid` and `k8s.pod.uid`. When a UID is missing, it uses the corresponding `k8s.cluster.name`, `k8s.node.name` or `k8s.pod.name` if present. Within a pod, `container.id` takes precedence over `k8s.container.name` and `container.name`. A new pod UID starts a separate history even when the name stays the same.

Run `ekg infra --project shop --range 1h` or call `ekg_infra`. Each row includes its cluster, namespace, latest resource label, source, environment and exact `attribute_filters`. A `blank` condition matches a missing or blank identifier. Keep it when copying the filters so a named resource without a UID stays separate from one with a UID. The environment comes from `deployment.environment.name`, then `deployment.environment`, then `(unspecified)`.

History accepts a label seen during the selected interval. If a UID gains a name, both labels lead to the same samples. Supply the full filters to distinguish resources that shared a label.

For example, use `jq` to inspect the `checkout-0` pods returned for the `east` and `west` clusters.

```sh
ekg infra --project shop --source orders --metric k8s.pod.cpu_limit_utilization --range 1h |
  jq -c '.items[] | select((.cluster == "east" or .cluster == "west") and (.entity | endswith(" / checkout-0")))' |
  while IFS= read -r row; do
    ekg infra history --project shop --source orders --metric k8s.pod.cpu_limit_utilization --range 1h \
      --environment "$(printf '%s' "$row" | jq -r .environment)" \
      --attribute-filters "$(printf '%s' "$row" | jq -c .attribute_filters)"
  done
```

For MCP, pass the row’s `source`, `name` as `metric`, `environment` and `attribute_filters` to `ekg_infra_history`. The command rejects ambiguous selections. Use `from_ms` (inclusive) and `to_ms` (exclusive) on both calls to inspect the same fixed interval. For logs or spans, pass the environment and attribute filters to `ekg_search_signals`. Include `source` for service-only and `service.instance.id` selections.

Open a row’s `dashboard_path` on the same collector to see the history, raw samples and nearby logs and traces. Full 64-digit hexadecimal container IDs stay out of URLs. The signed-in dashboard resolves a reference against a retained sample. If the selection changes or the sample expires, choose the resource again.

### Utilization and estimates

Supported inputs include [system CPU and memory gauges](https://opentelemetry.io/docs/specs/semconv/system/system-metrics/), filesystem utilization, process CPU, container CPU and memory utilization, and [Kubernetes pod and container limit ratios](https://github.com/open-telemetry/opentelemetry-collector-contrib/blob/main/receiver/kubeletstatsreceiver/documentation.md). Use ratios with unit `1` or explicit percentages. For split gauges, ekg inverts CPU idle and selects used memory and filesystem values. The peak spans all reported components, including individual cores and mounts. A missing interval has no value.

With the [OpenTelemetry Collector host metrics receiver](https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/receiver/hostmetricsreceiver), enable the CPU and memory scrapers. Supply `host.id` or `host.name` per machine. A matching utilization gauge takes precedence. Otherwise ekg can derive percentages from the default state series.

- `method=cpu_time_delta` uses aligned changes to the cumulative `system.cpu.time` readings. It divides non-idle time by the sum of idle and non-idle time for the same component. Missing baselines and ambiguous resets can leave gaps.
- `method=memory_state_estimate` divides used bytes by the total of matching, non-overlapping `system.memory.usage` states. On Linux, available memory and cached memory accounting can differ. For an exact provider percentage, enable `system.memory.utilization`. `method=gauge` identifies values based on a utilization instrument.
- The fallback uses up to 100,000 recent readings or 48 MB per instrument and 4,096 groups. Narrow the time range for busy hosts. Pass the returned metric name and resource filters to `ekg infra history` or `ekg_infra_history`.

## Related guides

- [Monitor endpoints and jobs](monitoring.md)
- [Investigate a service](traces.md)
