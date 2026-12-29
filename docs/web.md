[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Website instrumentation

Install browser capture, map minified errors back to source and follow a failed request into your service.

- [Connect a website](#connect-a-website)
- [Trace a minified error to the source](#trace-a-minified-error-to-the-source)
- [Trace browser requests into a service](#trace-browser-requests-into-a-service)

## Connect a website

In **Web analytics**, register an exact origin you control, or use the setup MCP profile. For a deployed site, point `EKG_ORIGIN` at the collector’s public HTTPS origin. Use a distinct public code for each site. Choose storage after reviewing the site’s privacy requirements.

```sh
ekg browser add --project shop --code store --origin https://shop.example
ekg browser snippet --project shop --code store
ekg browser list --project shop
ekg browser report --project shop --code store --breakdown-by landing_page
ekg browser change --project shop --code store --action pause
```

1. Install the returned script on that origin after permission. Allow the collector origin in `script-src` and `connect-src` if the app enforces a content security policy. The JavaScript adapter runs on the instrumented site. All ingestion, storage, analysis and serving run in the Blood binary.
2. Open this run’s `check_url` within 30 minutes. Check for the matching `check_id` in `ekg browser list`. If needed, place the check query on another instrumented page. The test records no visit. Use `--action resume` to reactivate a paused site.
3. Confirm a real page view. Guard calls with `window.ekg?.` so delayed, blocked or unconsented loads never throw. Call `window.ekg?.track('signup')` on successful signup. Mark a specific click with `data-ekg-event="try_demo"`. Stable names are short slugs. An optional second argument allows `plan`, `variant` or a 32-character lowercase hexadecimal `trace_id`. Pass `window.ekg?.session()` to your own server on relevant requests and attach it as `session.id` on spans or `session_id` on product events. Never use this value for authentication.
4. Compare sessions and actions by landing page, referring host, campaign, link, UTM source or device. Check the number of observations beside each timing percentile. Some measurements arrive when the page is hidden. Use `window.ekg?.vital('inp', milliseconds)` to send an INP value from your web performance library.

**Privacy, consent and lifecycle**

```js
// Guard calls with ?. so unconsented, delayed or blocked loads never throw.
// After visitor consent, script load and auth restore on each full page load:
window.ekg?.identify('usr_01j9x4', { group: 'org_7f3a' }) // optional visitor:'vis_4b8c' only with consent
window.ekg?.track('signup')
// On logout and before switching accounts:
window.ekg?.reset()
```

- **Consent and storage**: Load the script only after visitor consent. [Global Privacy Control](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/globalPrivacyControl) and Do Not Track disable capture client-side and server-side. Default `memory` mode keeps a random session per document (including SPA navigation) and rotates on full navigation or reload. Opt into `--storage tab` at registration (with consent) to store the random session ID, session timestamps and first-touch landing attribution (selected UTM tags, `ekg_link` and referring host) in [sessionStorage](https://developer.mozilla.org/en-US/docs/Web/API/Window/sessionStorage) across page loads in that tab. Sessions expire after 30 minutes idle or 24 hours total. Cookies and `localStorage` are never created, and opaque `user`, `group` and optional `visitor` identifiers from `identify()` stay in memory only.
- **Navigation and re-identification**: `window.ekg?.identify('usr_01j9x4', { group: 'org_7f3a' })` applies to later events in the current document using opaque 1–64 character `[A-Za-z0-9_.-]` IDs (never emails, names or secrets; pass `visitor: 'vis_4b8c'` only with explicit consent). SPA route changes (`pushState`, `replaceState`, `popstate`) preserve in-memory identity; full navigations and reloads clear it even in `tab` mode, so re-call `identify()` once the script loads and auth restores.
- **Logout and account changes**: Call `window.ekg?.reset()` on logout and before identifying a different account. Reset flushes queued events for the outgoing user, drops pending load vitals and landing attribution, clears in-memory identity and session state, and removes the `sessionStorage` entry in `tab` mode so the next `identify()`, `page()` or `track()` starts a fresh session (including vitals, errors and network requests before `page()`/`track()`) with no cross-user leakage. Switching `user` via `identify()` in the same document also resets first; in `tab` mode across reloads, still call `reset()` explicitly on logout. Inspect `ekg users inspect` / `ekg_user_inspect` and `ekg sessions timeline` / `ekg_session_timeline` to verify isolation, and measure repeat visits with [retention](analytics.md#measure-activation-and-returns) (`ekg retention --project shop --anchor '{"name":"signup"}' --key-by user --source browser.store`).
- **Data minimization and trust**: No raw query strings, fragments, input text, exception messages, IP addresses or user agents are persisted by the browser collector. Selected UTM slugs, `ekg_link`, a referring hostname and sanitized route labels can be stored. **Keep personal data and credentials out of URLs, paths, slugs and IDs.** The route filter cannot recognize every sensitive segment. Review proxy logs separately.
- A site code is public. [Origin checks](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS) restrict browser requests. Other clients can forge telemetry. Keep the ingest key server-side, limit requests at the edge and treat `browser.CODE` as untrusted. Each active site accepts 600 signals per minute by default, configured with `--per-minute`. A batch is limited to 16 signals and 16 KiB. Network failures, privacy controls and throttling may reduce counts.

## Trace a minified error to the source

Build with an external [Source Map v3](https://tc39.es/ecma426/) file. Keep the file private. On the collector, register it under the exact service, release version and public bundle path.

```sh
ekg sourcemaps add --project shop --service browser.store --version v2 \
  --bundle /assets/app.js --file dist/app.js.map
ekg browser snippet --project shop --code store --version v2
ekg sourcemaps list --project shop
ekg sourcemaps resolve --project shop --service browser.store --version v2 \
  --bundle /assets/app.js --line 1 --column 181
```

After consent, deploy the versioned snippet with that build. For uncaught errors in registered same-origin scripts it sends a map ID, line and column with the usual event. Messages, script URLs and stack text stay out of the request. Unhandled promise rejections, unmatched scripts and the default snippet keep class-only reporting. The collector checks the project and site before using the release label. Browser evidence is still untrusted. Regenerate the snippet when the maps change.

Open **Errors → Sample occurrences** for the original file and position. On the observe MCP profile use `ekg_sourcemaps_list`, `ekg_sourcemaps_resolve` and `ekg_issue_detail`. Coordinates are one-based, counting UTF-16 code units for columns. For server or browser SDKs exporting `exception.stacktrace`, match the resource’s service name and `service.version`. An exact URL takes priority over a path registered across origins. Query strings and fragments are ignored. Labels are case-sensitive. Missing columns and unmapped segments stay unresolved.

- Local imports read a regular file of at most 16 MiB. ekg stores sanitized relative source names, symbols and mappings. It discards embedded source text. Never include secrets in names or paths. Indexed section maps and remote map URLs are unsupported.
- Reimporting identical content keeps its ID. If you correct a release, check the target and append `--confirm` to replace a different map. Use `ekg sourcemaps remove --project shop --id ID --confirm` to retire a map. These local commands never run over HTTP or MCP.
- Importing a map also updates the display for previously collected matching stacks. Raw signals, fingerprints and triage stay intact. An issue detail request checks up to six frames per sample, twenty positions per bundle and eight loaded maps. If the budget is reached, inspect a specific position with `resolve`.

## Trace browser requests into a service

Install the browser script and instrument your own backend first. In **Web analytics → Browser requests**, open **Request settings**, or ask an agent with the setup or observe profile to read `ekg_browser_requests`. Request capture starts off.

```sh
ekg browser requests --project shop --code store
ekg browser tracing --project shop --code store --mode observe --sample-pct 25 --revision 0 --confirm
ekg browser requests --project shop --code store --range 1h
```

**Observe** samples same-origin `fetch` and XMLHttpRequest timing without adding headers. **Trace** can add a [W3C traceparent](https://www.w3.org/TR/trace-context/) to selected API prefixes. A [backend with context propagation](https://opentelemetry.io/docs/concepts/context-propagation/) can then report a child span. Confirm site permission first. Read the current `tracing.revision` before every change. Each save replaces all settings, including exclusions.

```sh
ekg browser tracing --project shop --code store --mode trace --revision 1 \
  --trace-paths /api,/graphql --exclude-paths /api/redirect,/api/private,/auth \
  --sample-pct 10 --max-per-minute 30 --confirm
ekg browser requests --project shop --code store --campaign launch
ekg browser tracing --project shop --code store --mode off --revision 2 --confirm
```

- Use static same-origin prefixes for APIs you control. Settings are visible in the script. Keep account data and private identifiers out. Exclude sign-in, sensitive routes and any paths that can redirect off-site. A browser may [follow a redirect before the script can inspect it](https://developer.mozilla.org/en-US/docs/Web/API/Response/redirected).
- Reload the instrumented page after saving. Existing tabs can keep their old wrappers until reload. The collector drops request events from old revisions. Visitor privacy signals, the site budget and ingest rules still apply.
- The browser records sanitized paths, method, outcome, duration, trace context and permitted session tags. It skips request and response bodies and query strings. Keep sensitive text out of paths. Configure backend telemetry redaction separately.
- Existing trace headers take precedence. Body-bearing `Request` objects, streams and some custom options can be measured without injection. If a tracing SDK already injects headers, use observation first.
- A link requires a propagated request with a unique parent ID in the same project and trace, plus a direct backend span within five minutes. A duplicate parent anywhere in retained data, conflicting session, user or campaign, or a known non-server span prevents the match. Browser input is untrusted and stays separate from server request counts.
- **Errors** and **Release health** show `browser_linked_spans` when an otherwise anonymous span can be associated with a browser session. Session funnels, paths and retention can use that evidence for error steps. An issue sample marks `browser_linked` when it draws the session or user ID from that request. The match is calculated while reading the report. It never changes the stored span or the user directory.

## Related guides

- [Understand visitors](analytics.md)
- [Measure a launch](outcomes.md)
- [Investigate a service](traces.md)
