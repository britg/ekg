[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Monitor endpoints and jobs

Check an HTTP response, detect a missed job, set a reliability target and publish a status page.

- [Check HTTP responses](#check-http-responses)
- [Catch a missed job](#catch-a-missed-job)
- [Track a reliability target](#track-a-reliability-target)
- [Publish a status page](#publish-a-status-page)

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

## Track a reliability target

Open **SLOs** or preview an objective against retained traffic. An objective counts successful requests (`availability`), requests within a duration limit (`latency` with `--threshold-ms`), or successful endpoint checks (`uptime` with the monitor name as `--source`). Latency measures duration independently of success. Requests default to root spans. Use `--span-scope server` for OTLP server spans behind a gateway.

```sh
ekg slo preview --project shop --name checkout --source api --metric availability --target-pct 99.9 --window-days 30 --signal-name 'POST /pay'
ekg slo add --project shop --name checkout --source api --metric availability --target-pct 99.9 --window-days 30 --signal-name 'POST /pay'
ekg slos --project shop
ekg slo get --project shop --id 1
```

Choose 7, 28 or 30 days within retention. Each minute ekg estimates the remaining budget from the observed requests. A 99.9% target allows one miss per thousand observations. Check the first and last sample for partial coverage or sampling bias. A negative budget shows an overspend.

The [multiwindow burn-rate approach](https://sre.google/workbook/alerting-on-slos/) checks both a long and a short interval. At 30 days, 14.4× over 1h and 5m or 6× over 6h and 30m is critical. A 3× burn over 24h and 2h or an exhausted rolling budget raises a warning. Thresholds scale with the period and are bounded between 1× and 90% of the maximum possible burn. Each pair needs a recent sample and at least 100 observations in the long interval by default (`--min-events`). Missing traffic alone cannot clear an incident.

### Tune a reliability target in place

To adjust a saved objective’s target, scope, latency threshold, rolling window, minimum observations or name without breaking its dashboard URL (`/slos?project=...&id=N`), status-page `slo_id` reference or incident history, run a read-only preview first and then confirm with the returned revision and review token:

```sh
ekg slo edit-preview --project shop --id 1 --target-pct 99.5 --threshold-ms 400 --window-days 28
ekg slo edit --project shop --id 1 --revision 1 --target-pct 99.5 --threshold-ms 400 --window-days 28 \
  --review-token TOKEN --confirm
```

- **Preview an edit** with `ekg slo edit-preview`, `ekg_slo_edit_preview` over MCP, or **Edit objective → Preview edit** on `/slos`. Compare the current and proposed terms, observations, burn windows and future alerts. Only owners see the impact on linked status pages or receive an approval token.
- **Owner-only, revision-checked apply:** `ekg slo edit` (MCP `ekg_slo_edit`) requires owner access, `--confirm`, the current `--revision` and the unexpired `--review-token` (valid for 10 minutes). Outdated revisions, changed arguments or reader keys are rejected.
- **Preserved identity and state:** Editing keeps the numeric objective ID, paused state (`paused` objectives stay paused and do not alert until resumed) and linked status-page components.
- **Upgrading from 0.17 or earlier.** The first start matches legacy incidents to existing objectives by project, name and recorded service. An unmatched incident keeps its original scope. Creating a new objective with the same name later cannot claim it.
- **Interpretable incident history:** Past and open SLO incidents keep a snapshot of the objective revision active when they opened, so `ekg incident report` and `/alerts?id=N` continue to evaluate historical SLI, failing examples and search links under those opening terms while noting any subsequent revision.

Use `ekg alerts add --project shop --account ops --priority critical --confirm` to restrict an alert route. Other choices are `warning`, `general` for monitors and rules, and `all` (the default). Recovery goes to the routes that received the opening or escalation.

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
- **Reader vs. owner access**: Reader requests (`ekg status get --read-only`, a reader key on `POST /api/tools/ekg_status_get` or read-only MCP) return only the currently published public snapshot and live HTML/JSON URLs (`published`, `visible`, `slug`, `html_url`, `json_url`, `published_ms`). Pending layout or incident drafts, previews, component mappings, revisions, approval tokens and draft-specific links stay owner-only, including before first publication and while a page is hidden or disabled. Only an owner can draft, review previews, publish, discard or hide changes.

The default host mode `EKG_PUBLIC_STATUS=pages` allows explicitly published pages. Set `0` to disable all anonymous status routes, as in the Compose example. `1` also publishes **every active monitor name and result in the default project** on `/status` and `/status.json`. Keep it off for curated pages. Restart after changing host settings. Serve via HTTPS and set `EKG_ORIGIN` when sharing externally. A collector on loopback is reachable only from its host.

## Related guides

- [Resolve an incident](incidents.md)
- [Read metrics and infrastructure](metrics.md)
- [Read the project’s pulse](reports.md)
