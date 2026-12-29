[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Understand visitors

Follow search traffic into conversions, compare returning visitors and investigate an individual session.

- [Follow search visits to goals and errors](#follow-search-visits-to-goals-and-errors)
- [Measure activation and returns](#measure-activation-and-returns)
- [Follow a visit to the failing trace](#follow-a-visit-to-the-failing-trace)

## Follow search visits to goals and errors

Ask your agent to “connect Search Console to ekg and show which landing pages lead to signups or errors.” After setup, try the `organic` MCP prompt or open **Search Console** in the dashboard.

1. Enable the [Search Console API](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) in your Google Cloud project. Use a Desktop OAuth client on loopback or a Web client with the exact HTTPS redirect shown by ekg.
2. Add one verified domain property such as `sc-domain:example.com` or the precise URL prefix, including the path and trailing slash. Set up [browser capture](web.md#connect-a-website) separately if you want session counts.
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
- For a signup that starts anonymously, use `--key-by user --identity-mode session_user` on a funnel. ekg can attribute eligible earlier entries when a session identifies one user. Attribution runs during the query and leaves the stored events unchanged. Sessions with conflicting users stay separate. Unresolved anonymous entries do not enter the user denominator. Compare with `--key-by session` for the visit conversion rate.
- A returning visitor can start a new session. For returning visitors across days or weeks, send an opaque `user.id`, `group.id` or consented `visitor.id` in `attrs` on every relevant event and choose `--key-by user`, `group` or `visitor`. Matching entry events without a usable ID are excluded and counted in `ignored_entry_events`. ekg never infers a person from an IP address, campaign or short link. Anonymous redirect clicks count separately. Page views and click names drop query strings and fragments. Use route templates and keep personal details out of paths and names.
- Retention groups first matches **within the selected range**, by UTC day or Monday week. Period zero counts entries. Later periods count each returning ID once. Unfinished periods have a null rate and stay out of combined percentages. The dashboard, CLI and MCP label the cohort identity, expected lifetime and excluded entries, and warn when sessions are used for day or week intervals. The dashboard starts with user IDs for retention. CLI and MCP default to sessions.
- Funnels, paths and retention stream complete journeys in chronological pages without dropping late arrivals. If a query exceeds bounded resource limits (tracked identities, state memory, breakdown groups, distinct paths, `session_user` candidate lookups or query time), ekg fails explicitly and suggests narrowing the range or filters.

## Follow a visit to the failing trace

Use **Users** to find affected accounts or **Sessions** to follow a single visit. After [recording the sandbox events](#measure-activation-and-returns), try these commands.

```sh
ekg users --project sandbox --rank-by errors --range 7d
ekg users inspect --project sandbox --user-id opaque1 --range 7d
ekg sessions timeline --project sandbox --session-id visit1 --range 7d
```

A timeline shows the entry point, first campaign tags, elapsed time and trace links. Add `--only-errors` to inspect error and fatal signals with the full summary intact. The agent can pass `next_arguments` to the same tool to page through a fixed time window and ingestion cutoff. Retention still applies.

Use an opaque `user.id` or `user_id` in `attrs` on authenticated signals. User history includes only directly tagged rows. A shared session can contain anonymous activity or several people. The directory skips email addresses, redaction markers and composite values. This filter does not erase the original telemetry. Redact sensitive fields at the source or with an ingest rule.

## Related guides

- [Connect a website](web.md)
- [Measure a launch](outcomes.md)
- [Read the project’s pulse](reports.md)
