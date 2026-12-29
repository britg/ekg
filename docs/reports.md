[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Read the project’s pulse

Separate setup traffic from audience activity, compare launches and schedule a digest.

- [Read the evidence](#read-the-evidence)
- [Follow a launch from your project report](#follow-a-launch-from-your-project-report)
- [Read or schedule a project digest](#read-or-schedule-a-project-digest)

## Read the evidence

Ask “Does my project have a pulse?” or call `ekg_diagnose` for the project and range. Check `coverage` before treating activity as demand. Non-production tags and loopback website activity are labeled separately. One session shows observed activity. Two distinct sessions with events, views or tracked clicks, or an incoming conversation, count as active. A session alone cannot establish a returning person.

A failing request, check or open incident takes priority over a positive service label. Some signals only confirm instrumentation. Without errors, a period with fewer than 20 requests and fewer than two checks is early evidence. A period with logs or metrics alone is observed. A small sample can put one slow request at p95. Missing uptime and empty prior windows remain explicit. These labels summarize the selected data and provide no guarantee of availability.

In a mixed deployment, read `coverage.production_failed` and `coverage.production_requests` together. A production failure rate of 5% or higher marks the service degraded even if frequent development requests lower the combined rate. Untagged requests and requests with unrecognized environment labels each get their own count and the same 5% failure threshold. With at least 20 healthy production requests, a small untagged or unfamiliar group still gets a sample warning without lowering the project label. Two passing uptime checks also satisfy the sample threshold. Check `coverage.environments` for denominators and the service with the most failures in each group. Check `stalled_services`, `delivery_24h` and `clicks_without_views` before drawing conclusions from a quiet chart. Filtered OTLP data and rejected records are reported separately.

`activity` describes observed project use. `social_trend` describes changes to audience counters. A growing account can coexist with a website that has only observed local traffic.

Social counters compare each account, metric and unit separately. `ekg_social_series` and `ekg_diagnose` return `samples`, `previous_samples`, `baseline`, `baseline_ms`, `baseline_window` and `delta`. For a daily sync that moves from 35 followers yesterday to 42 today, the change is +7 even with only one reading each day. A value of `previous` compares the last reading in each period. A value of `current` compares the first and last in this period when no prior reading exists. A value of `none` means the delta is unknown.

## Follow a launch from your project report

Run `ekg diagnose --project shop --goal checkout_complete` or `ekg digest --project shop --goal checkout_complete`. Open the local `launch` result and follow its `ekg_link_outcomes` call in `next`. The call keeps the project, launch, post, goal and exact reporting window. In **Project digests**, choose **Inspect visits and errors**.

ekg compares up to 25 recent launch deliveries. It highlights the post with the most tagged sessions that saw an error and had no observed goal. Ties favor more visits, then more sessions with a goal, more measured clicks and finally newer deliveries. A post needs a delivery, tagged activity or recorded clicks in the period to qualify. Check the destination snippet and the goal event before concluding that an error prevented a sale. The outgoing digest includes aggregate counts for the highlighted post. Its identity and follow-up stay local.

## Read or schedule a project digest

Open **Project digests** (requires owner access in the dashboard), ask your agent to “summarize this week in ekg”, or run `ekg digest --project orbit` (or with `--read-only`). This local preview works without a destination for both reader and owner credentials. Read the change in sessions, page views, goal completions, service errors, p95, uptime, AI costs, posts, tagged visits, conversations and audience counts. The last lines flag today's open incidents, delivery problems and setup warnings.

A daily report covers the preceding 24 hours and a weekly report covers seven days. ekg compares the preceding equal period only when retention covers both and each has signals. Audience deltas require paired accounts and units. The digest lists changes since the first reading separately. It accepts the native count unit or the metric name as the unit, and counts a profile once for each of followers, subscribers and stars. A campaign gain counts distinct tagged sessions. Treat missing data as unknown. The default goal is the exact event `signup`.

To check a slowdown, open the digest’s service comparison. Follow a regression to its entry traces and check the environment, sample size and deployment verdict. ekg keeps staging separate. A missing baseline or a small sample can leave a comparison undecided.

- With at least five requests in each period, ekg flags a p95 increase of at least 25% and 20 ms, or a failure rate increase of at least one percentage point with at least two failures.
- A drop in requests of 30% or more needs at least five earlier requests. Check whether instrumentation changed before inferring lost traffic.
- The preview highlights up to five regressions and checks up to six deployment candidates. It shows one verdict and counts omitted candidates. Webhooks carry aggregate results. Service names, versions and trace details stay in the local report.

To include Google Search totals, add `--search-account site` to the preview and approved schedule. The digest includes the last final date and aggregate figures only. Search terms, landing pages, property names and profile IDs stay local. Existing schedules omit search data until reviewed again.

Destination previews, approval tokens, private routing (`ekg alerts list`), schedule management (`ekg digest list`, `schedule` and `change`) and digest delivery history (`ekg alerts history --topic digest`) require owner access. For recurring delivery as an owner, preview a writable Slack, Telegram, Discord or webhook account. Use `--route-id` in place of `--account` to tie the schedule to an existing alert route. Deleting that route will pause the schedule. Alert topics and silences are independent of scheduled reports.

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

## Related guides

- [Send your first trace](telemetry.md)
- [Measure a launch](outcomes.md)
- [Monitor endpoints and jobs](monitoring.md)
