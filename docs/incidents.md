[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Resolve an incident

Explore logs and traces, preview alerts, route an error and verify a fix on real traffic.

- [Investigate an incident](#investigate-an-incident)
- [Zoom into a spike](#zoom-into-a-spike)
- [Find logs by what happened elsewhere in the trace](#find-logs-by-what-happened-elsewhere-in-the-trace)
- [Test an alert before it goes live](#test-an-alert-before-it-goes-live)
- [Get social notifications](#get-social-notifications)
- [Investigate an error and notify a route](#investigate-an-error-and-notify-a-route)
- [Verify a fix on real traffic](#verify-a-fix-on-real-traffic)

## Investigate an incident

```sh
ekg search --project shop --sort slowest --min-ms 500
ekg operations --project shop --rank-by p95_ms
ekg db queries --project shop --rank-by total_ms
ekg db repeats --project shop --min-calls 5
ekg patterns --project shop --range 1h
ekg issues --project shop --range 24h
ekg incidents --project shop
ekg incidents --project shop --id 1
ekg incidents report --project shop --id 1 --minutes 15
ekg health --project shop
```

Use `--id` (or `ekg_incidents_list` with `id` / `/alerts?project=shop&id=1`) to open one incident directly in its project, even when more than 200 newer incidents have been recorded. Without `--id`, the recent list stays bounded.

Use `ekg incidents report --project shop --id 1` (or `GET /api/incidents/1/report?project=shop`, `POST /api/tools/ekg_incident_report`, or MCP `ekg_incident_report` in reader or owner sessions) to inspect a single-snapshot evidence report for one incident. The report uses an explicit bounded period around opening (`--minutes`, 1–1440 on each side, default 15) and an adjacent comparable baseline, reporting missing, partial, active and truncated windows. It shows the originating check and scope, affected services, failed request or trace examples, nearby deploys and overlapping delivered launches as observational timing evidence (never as proven cause), along with private dashboard links and scoped read-only follow-up calls. Ignored and snoozed error groups, private social drafts, message contents, monitor URLs/assertions and credentials stay out of the report.

### From alert to trace to follow-up

1. **Open the incident detail page** from **Uptime & alerts** or a matched SLO incident on **Before and after** (`/alerts?project=shop&id=1`, optional `&minutes=15`..`1440`). The **Evidence snapshot** shows both the exact previous (baseline) interval and the exact incident interval in UTC and Unix milliseconds, explicit window states (`complete`, `active`, `partial`, `truncated`, `missing`), attributed service evidence separated from unscoped project context, and scoped links carrying the exact `from`/`to` bounds and filters into **Explore**, **Services**, **Errors**, **Trace detail** and **Compare**.
2. **Copy the credential-free investigation prompt** from **Investigate with an agent** into a reader MCP session (`/mcp/pulse`, `/mcp/observe`, `/mcp/social`, `/mcp`, or `ekg mcp --profile observe --read-only`), or invoke the MCP `incident` prompt with `project` and optional `id` and `minutes`. The prompt excludes keys, tokens, monitor URLs, drafts and private payloads.
3. **Follow read-only MCP evidence and next steps**: start with `ekg_incident_report` (also suggested in `next` from `ekg_compare`, `ekg_incidents_list`, `ekg_slo_get`, `ekg_diagnose` and `ekg_setup_status` whenever the active profile includes it). Check `window_states` and call `ekg_ingest_freshness` when observations are missing before treating silence as healthy. Follow the scoped calls in `next` to the originating check (`ekg_slo_get`, `ekg_rule_history`, `ekg_monitor_get`, `ekg_heartbeat_get`), representative trace or span (`ekg_trace`, `ekg_inspect_span`), exact-window records (`ekg_search_signals`), attributed service diagnosis (`ekg_diagnose_service`), active error cause (`ekg_issue_detail`) or observational launch/deploy comparison (`ekg_compare`, `ekg_link_outcomes`).
4. **Respect reduced profiles and read-only boundaries**: `pulse` and `social` expose `ekg_incident_report`, `ekg_trace`, `ekg_search_signals`, `ekg_diagnose_service`, `ekg_issue_detail`, `ekg_slo_get`, `ekg_compare` and `ekg_link_outcomes` while omitting write tools and deeper monitor/rule/heartbeat/span tools. When a deeper follow-up is outside the active profile, `next` points to `ekg_find_tool` so the agent can check `ekg://profiles` before requesting a profile change. `setup` and `drafts` omit incident tools and the `incident` prompt altogether.

Check `overview.request_scope` before comparing traffic. Request rules use their configured project-entry, root or all-span scope. A service row counts arrivals into that service, including calls from another service, once per trace and span ID. A call that passes through two services can appear in both rows. Adding those rows would overcount project traffic.

`ekg search --sort slowest` starts with root spans. Add `--span-scope project` for project entry spans or `--span-scope all` for downstream operations. The Errors view groups failures by source and cause, using exception type and application frames when available. Resolving a group hides it until a new failure occurs. Ignored groups stay quiet. Raw counts preserve every occurrence. Configure `EKG_ALERT_WEBHOOK` for incident notifications. For a customer-facing view, [publish a curated status page](monitoring.md#publish-a-status-page).

Use `ekg trace-analysis --trace-id ID` to inspect exclusive time and repeated queries. The collector groups statement shapes and variable log text. Remove sensitive values at the source. SQL normalization is best effort.

## Zoom into a spike

In **Explorer**, **Traces** or **Logs**, select a bar to open the matching records. **Set exact time** accepts two UTC dates up to 30 days apart. The fixed interval follows you into services, operations, metrics, infrastructure and releases. Pick a rolling range to resume live updates.

```sh
ekg histogram --project shop --range 6h --kind log --min-level warn --buckets 36 \
  --any-span '{"source":"inventory","event_name":"exception"}'
```

- `ekg_signal_histogram` in the observe profile counts every matching record, including results beyond the first page. The default is 36 buckets over 24 hours. Choose 1–120 buckets. Errors include fatal records. Warnings are counted separately.
- Give `ekg_search_signals` the same filters and a bucket’s **inclusive** `from_ms` and `to_ms` in place of `range`. With `any_span`, also pass the top-level histogram interval as `match_from_ms` and `match_to_ms`. That keeps an earlier related span in scope while you zoom. These bounds work with `ekg_facets` too.
- The histogram, bounded search, `ekg_trace` and `ekg_inspect_span` can return a private `dashboard_path`. Open it on your own collector. A long or sensitive filter can suppress the link. URLs can contain filter values. Keep them private. An unbounded search still covers all retained signals.
- In **Trace detail**, search by name, service or span ID, or select **Errors only**. The waterfall keeps each branch together and shows the ancestors of a match. Timing totals use the full analyzed trace. Up to 2,000 spans and 200 other signals are included. **Inspect** links to logs, metrics, service details and known infrastructure within five minutes of that span.

## Find logs by what happened elsewhere in the trace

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
- Combine up to 16 attribute tests per group. `equals` compares a scalar’s text, `contains` ignores ASCII case, `in` accepts up to 16 choices, `exists` requires a non-null value, `blank` matches missing, null, non-scalar or whitespace-only values, and `gte` or `lte` compares numbers and numeric JSON strings. Negating a test includes missing values. Keys such as `http.route` refer to literal attribute names.
- For repeatable paging use inclusive `from_ms` and `to_ms` bounds instead of a moving `range`. Pass `next_before` as `before` with the same filters. Search defaults to all retained signals and facets to 24 hours. Trace `--only-errors` keeps the full timing analysis.

## Test an alert before it goes live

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

## Get social notifications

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
| `deliveries` | A post starts processing, is accepted or delivered, or has an uncertain outcome. Acceptance can still require moderation or creator action. |
| `launches` | A launch reaches a final outcome. The summary lists delivered, accepted, failed, uncertain and cancelled counts. Fully cancelled launches stay quiet. |
| `auth` | A credential is rejected, expires or approaches a known expiry. Renewable grants use the refresh deadline with seven days of warning. LinkedIn access-only grants also warn a week ahead. Other grants use a one-day warning. Choose a different account to receive its notices. |
| `inbox` | Each sync that discovers new public replies or mentions produces one count, a reader-safe `ekg_inbox_feeds` follow-up and an owner link to the latest item. Private direct messages do not trigger public inbox notifications. The initial import skips items older than 24 hours or without a timestamp. Subsequent syncs skip known timestamps older than 24 hours. |

To receive individual receipts and one summary per completed launch, add `deliveries,launches` to your route’s topic list. For example, to keep the four topics above and add these two, use

```sh
ekg alerts add --project shop --account ops --topics incidents,publishing,auth,inbox,deliveries,launches --confirm
ekg alerts history --project shop --account ops --topic launches
```

Reopening a launch cancels a pending summary. When the remaining work finishes, ekg queues a fresh summary. Delivery and launch webhooks include local destination names, `outcome` and `receipt_state`. Use `tool` with `arguments` on the read-only MCP connection to inspect a receipt, thread or launch.

A launch webhook points to `ekg_launch_receipt`. Run `ekg launch receipt --project shop --id 12 --read-only` with the launch ID from the message. A receipt reports the current outcome and counts without exposing post copy, destination URLs or approval tokens. If a retry has reopened the launch, wait for the next completion notice. Only an owner can use `ekg_launch_get` to review the copy and schedule.

Social webhooks include `topic`, `event`, `project`, `subject` (the source account or launch campaign), `created_ms`, `tool` and `url`. Inbox webhooks point `tool` and `arguments` to the reader-safe `ekg_inbox_feeds` check for that account and include `owner_tool` (`ekg_inbox_context`) with `owner_arguments` for owner-scoped inspection. Depending on the topic they include local post, thread or inbox IDs, a count or an expiry time. Configure `EKG_ORIGIN` to include links. Post copy, reply text, author names, provider responses and credentials stay out of these notifications. Incident webhooks keep their existing `event` and `incident` fields.

Inspect `ekg alerts history` for failed or uncertain deliveries. Webhooks receive a stable `Idempotency-Key` on retry. Check the destination before retrying a post when the outcome is uncertain. Listing or changing alert routes (`ekg alerts list`, `add`, `remove`), filtering alert history by destination (`--account`) and inspecting `digest` delivery history require owner access. Readers can check incident, authorization, inbox and error alert status, timestamps and related local IDs. Destinations, networks and notes stay private. The `observe` profile keeps owner access to digest receipts and omits publishing, delivery and launch notices. Use an owner connection with the full profile for those notices.

## Investigate an error and notify a route

**Which errors share a cause?** Run `ekg issues --project shop --state all`. Each row shows a short fingerprint and the full `issue_key`. A stable link in the private dashboard opens that cause even when its latest sample changes.

```sh
ekg issue detail --project shop --issue-key KEY
ekg search --project shop --issue-key KEY --limit 25
```

Use the full key from the list. The read-only MCP tools `ekg_issue_detail`, `ekg_search_signals` and `ekg_facets` take the same `issue_key`. A numeric issue ID still opens its current group. Exact source and name work when they identify one group. Use the current numeric ID to resolve, ignore or reopen a group.

ekg keeps services and signal kinds separate. It uses the exception type and first application frame when available, then falls back to the normalized message or operation. Request IDs and line changes can vary across occurrences. Two exceptions on the same route can have different causes. Use the examples to check the grouping. Error counts and the original telemetry stay intact.

On upgrade, the first start indexes retained errors. When a group splits, each cause inherits its old decision. When several names merge, the latest decision wins and an ignore breaks a tie. A new explicit decision overrides inherited state. Prior notification suppression carries forward for retained groups. The dashboard labels inherited triage.

Use `ekg issue detail --project shop --id ID` to inspect recent occurrences, exceptions, sanitized stack details, affected sessions, deployment labels and state transitions. **Issues** links the corresponding trace when one exists. Resolving or ignoring a group stops pending error notifications for it.

Error notifications are opt-in. Create an alert route with `--topics incidents,errors` and inspect `ekg error-policy get --project shop` (reader access returns filters, daily cap usage and aggregate route counts while omitting private `route_ids`, destinations and networks; owner access includes `route_ids` and `active_routes`). Once the destination is approved, set the policy with `ekg error-policy set --project shop --enabled --environments production --services 'api*' --route-ids ID --daily-cap 20 --confirm`. Choose the actual route ID, service pattern and environment. The policy can filter first occurrences and regressions separately. Raw stacks stay out of notification payloads.

A reader can investigate application errors and open their traces. Failed posts and replies appear only in the owner's error reports. If a group includes private delivery failures or a member with no retained evidence, readers see the remaining application errors separately. A snooze or verification for that mixed group stays private. The reader’s incident report and release check still count the visible application errors.

Use an owner connection to preview triage or edit groups. The `observe` profile can edit application groups only. Use `all` to work on a group that includes a delivery failure.

## Combine related errors

Open **Errors → Combine related error groups** and choose fingerprints from the same service and project. Review the primary group, traces, triage state, and duplicate notifications before confirming. Counts are live. New errors follow the combined group while each original fingerprint keeps its own history. A change to the selection, triage, or notification impact needs a fresh review.

Agents can use `ekg_issue_combine_preview` with `issue_keys` and a `primary_issue_key`, then `ekg_issue_combine` with the same arguments, `review_token` and `confirm`. Inspect the audit trail with `ekg_issue_combines`. Use **Preview undo** on one member or **Preview undo all** on the primary to see the states and counts that will return. Changes made to the primary remain there after undo.

## Verify a fix on real traffic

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

## Related guides

- [Investigate a service](traces.md)
- [Monitor endpoints and jobs](monitoring.md)
- [Run a private collector](operations.md)
