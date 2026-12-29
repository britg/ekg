[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Website instrumentation

Install browser capture, map minified errors back to source and follow a failed request into your service.

- [Connect a website](#connect-a-website)
- [Trace a minified error to the source](#trace-a-minified-error-to-the-source)
- [Trace browser requests into a service](#trace-browser-requests-into-a-service)
- [Accept masked geometry replay frames](#accept-masked-geometry-replay-frames)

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

## Accept masked geometry replay frames

Masked structural geometry replay lets an owner inspect where a consented visitor stalled without storing page HTML, copy, URLs, selectors or form values. Replay recording starts **off** for every site, requires explicit owner confirmation with optimistic `revision` locking, expires automatically after a short lifetime and never modifies analytics signals or totals.

```sh
# 1. Inspect current replay policy, revision, ingest endpoint, usage and limits (owner-only)
ekg browser replay-get --project shop --code store

# 2. Opt in with explicit confirmation, low sampling and short retention
ekg browser replay-policy --project shop --code store \
  --mode masked_geometry --revision 0 \
  --sample-pct 10 --retention-minutes 1440 \
  --max-sessions-per-hour 30 --max-frames-per-session 120 \
  --max-frames-per-minute 120 --max-stored-bytes 8388608 \
  --max-payload-bytes 16384 --max-nodes-per-frame 96 --confirm

# 3. Discover active sessions and read bounded ordered frames with explicit gaps/limits (owner-only)
ekg browser replay-sessions --project shop --code store --range 24h --limit 25
ekg browser replay-frames --project shop --code store --session-id b_0123456789abcdef0123456789abcdef --limit 50

# 4. Remove one session, clear all frames for a site, or disable + clear atomically (owner-only)
ekg browser replay-remove --project shop --code store --session-id b_0123456789abcdef0123456789abcdef --confirm
ekg browser replay-remove --project shop --code store --all --confirm
ekg browser replay-policy --project shop --code store --mode off --revision 1 --clear-frames --confirm
```

### Ingest contract (`POST /b/{code}/replay`)

- **Authorization & privacy gates**: Requires an active registered site, an enabled `masked_geometry` replay policy, an exact `Origin` header match (`403` on mismatch or disabled policy), `Sec-GPC: 1` / `DNT: 1` suppression (`204` without storing), uncompressed `text/plain` or `application/json` body (`415` otherwise), body size within `max_payload_bytes` (`413` otherwise), `consent: true` (`400` otherwise) and exact `policy_revision` (`409` on stale revision).
- **Sampling** uses the first eight hex digits of the random browser session ID. Treat them as an unsigned integer and divide by 4,294,967,296. Include the whole session when that fraction is less than `sample_pct / 100`. The collector returns `204` without storing frames for excluded sessions. Quotas apply independently.
- **Zero arbitrary strings**: Unknown fields at any nesting depth are rejected (`400`). No HTML, DOM text, URLs, paths, CSS selectors, attributes or input values are accepted. Only exact 32-character lowercase hex `session` IDs (stored as `b_<hex>` to align on clock with `signals.session_id`), bounded integers, booleans and closed vocabularies are permitted:
  - `kind`: `snapshot`, `interaction`, `viewport`, `navigation`, `gap`
  - `pointer.state`: `move`, `down`, `up`, `click`, `touch`, `leave`
  - `interaction.kind`: `click`, `tap`, `scroll`, `focus`, `blur`, `submit`, `input_activity`, `resize`, `navigate`, `visibility`, `error_marker`, `stall`
  - `rects[].role` / `interaction.target_role`: `page`, `header`, `nav`, `main`, `section`, `article`, `aside`, `footer`, `heading`, `text_block`, `list`, `card`, `modal`, `banner`, `form`, `input`, `button`, `link`, `media`, `table`, `masked_block` (`input` and `masked_block` require `masked: true`, as does `input_activity`)
  - `gap_reason` (allowed only on `kind: "gap"`): `hidden`, `throttled`, `sampled_out`, `masked_zone`, `consent_paused`, `quota`
- **Ordering, deduplication & quotas**: Frames are scoped to `(project, site_code, session_id)` and stored keyed by `seq` (`0..1000000`). Out-of-order frames are returned in ascending `seq` order. Duplicate `seq` values are ignored idempotently (`duplicates` in the `202` receipt). Exceeding `max_frames_per_minute`, `max_sessions_per_hour`, `max_frames_per_session` or `max_stored_bytes` returns `429`.

Use current Unix millisecond timestamps for both `at_ms` fields when sending this example. Set `policy_revision` to the current revision from `replay-get`.

```json
{
  "version": 1,
  "consent": true,
  "policy_revision": 1,
  "session": "0123456789abcdef0123456789abcdef",
  "frames": [
    {
      "seq": 0,
      "at_ms": 1735430400000,
      "kind": "snapshot",
      "page_seq": 1,
      "viewport": { "w": 1280, "h": 720, "dpr_x10": 20 },
      "scroll": { "x": 0, "y": 120, "max_x": 0, "max_y": 1800 },
      "rects": [
        { "x": 0, "y": 0, "w": 1280, "h": 64, "role": "nav", "masked": false, "depth": 1, "flags": 0 },
        { "x": 360, "y": 200, "w": 560, "h": 44, "role": "input", "masked": true, "depth": 2, "flags": 0 },
        { "x": 360, "y": 280, "w": 200, "h": 48, "role": "button", "masked": false, "depth": 2, "flags": 0 }
      ]
    },
    {
      "seq": 1,
      "at_ms": 1735430401500,
      "kind": "interaction",
      "page_seq": 1,
      "pointer": { "x": 460, "y": 304, "state": "click" },
      "interaction": { "kind": "click", "target_role": "button", "masked": false }
    }
  ]
}
```

### Limits, retention and isolation

| Setting / bound | Default | Valid range / hard ceiling |
| --- | --- | --- |
| `sample_pct` | `10` | `1`–`100` (off = `0`) |
| `retention_minutes` | `1440` (24 h) | `1`–`10080` (7 days, also capped by `EKG_RETENTION_DAYS`) |
| `max_sessions_per_hour` | `30` | `1`–`500` |
| `max_frames_per_session` | `120` | `1`–`600` |
| `max_frames_per_minute` | `120` | `1`–`600` |
| `max_stored_bytes` | `8388608` (8 MiB) | `65536`–`33554432` (64 KiB–32 MiB) |
| `max_payload_bytes` | `16384` (16 KiB) | `1024`–`32768` (1 KiB–32 KiB) |
| `max_nodes_per_frame` | `96` | `1`–`256` |
| Frames per batch / read page | `16` / `50` | `1`–`16` ingest; `1`–`100` and 256 KiB read cap |
| Frame clock window (`at_ms`) | — | Server time − 5 min to + 5 s |

- **Owner-only access**: `ekg_browser_replay_get`, `ekg_browser_replay_policy`, `ekg_browser_replay_sessions`, `ekg_browser_replay_frames` and `ekg_browser_replay_remove` require owner access (`setup`, `observe` or `all` profiles with an owner key, or local collector CLI without `--read-only`). Reader keys, `/mcp/pulse`, demo mode, public status pages, shared dashboards and analytics exports cannot read or discover replay frames.
- **Retention and explicit gaps**: Frame expiry is capped by `min(at_ms, received_ms) + min(retention_minutes * 60000, EKG_RETENTION_DAYS * 86400000)`. Shortening site or global retention immediately applies on reads, tightens expiry on stored frames without resurrection and purges newly expired rows; background maintenance also purges expired frames and empty sessions. `ekg_browser_replay_sessions` and `ekg_browser_replay_frames` report missing leading frames, interior gaps, known leading/trailing expiry and client gap markers explicitly (`gaps`, `limits`, `truncated`, `truncated_by`, `next_after`).

### Install replay after consent

A recording needs three separate permissions. Turn on `masked_geometry` for the site, mark each eligible page with `data-ekg-replay="opt-in"`, then wait for the visitor to grant replay consent on that page. The existing ekg snippet handles recording. Load it only after permission for ordinary analytics.

```html
<script defer crossorigin="anonymous" referrerpolicy="no-referrer"
        data-ekg-replay="opt-in"
        src="https://collector.example/b/store/v1.js"></script>
```

In your consent UI, register these handlers after the deferred script loads. Keep the rest of the page usable if the script is blocked or the visitor declines.

```js
function allowRecording() {
  const replay = window.ekg?.replay
  replay?.optOut(false)
  return replay?.start({ consent: true }) ?? false
}

function withdrawConsent() {
  window.ekg?.replay?.optOut()
}
```

Call `allowRecording()` only on a new affirmative choice. It can still return `false` when the policy is off, the browser signals Global Privacy Control or Do Not Track, or the session falls outside the sample. `window.ekg?.replay?.state()` explains the current state. Sampling uses the same first 32 random bits of the session ID in the browser and collector.

**Protect sensitive areas**

- Leave the opt-in attribute off private pages. Set `data-ekg-replay-opt-out` on `<html>` to exclude a whole page in a shared template.
- Mark account, billing and other private sections with `data-ekg-private`. Put it on the outer host of a component with a closed shadow root, where the browser hides its internal event path. `data-ekg-ignore`, `data-ekg-no-replay`, `data-private` and `data-sensitive` also suppress the subtree.
- Use `data-ekg-mask` or `data-mask` for one opaque rectangle with no children or interactions. Password, hidden, file, payment and credential controls, editable regions and embedded frames are excluded. Ordinary inputs appear as masked boxes.
- Frames contain layout boxes, viewport size, scroll position and interaction markers such as pointer coordinates, clicks, focus and navigation. Markers can reveal how someone used the page. The recorder excludes page text, markup, URLs, selectors, screenshots, form values and keystrokes. It skips interactions with uninspectable or very deep paths.
- Replay uploads use `/b/{code}/replay` without credentials or a referrer. The browser tracing integration excludes these requests. Replay does not create additional page views.

**Pause or end a session**

Returning with Back or Forward requires a fresh `start({ consent: true })` on the restored page, even when the browser kept it in memory. A frozen page that resumes without navigation retains its existing choice.

Use `window.ekg?.replay?.stop()` to pause until fresh consent. Both `stop()` and `optOut()` drop unsent frames and cancel pending uploads. Previously received frames remain until expiry or explicit removal. With `tab` storage, opt-out persists across page loads for the session. With in-memory storage, your consent UI must carry the choice across pages. Call `window.ekg?.reset()` on logout or account switch to clear consent and start a new session.

`seq` orders frames. `page_seq` advances on navigation. Tab storage keeps the cursor in `sessionStorage` across reloads. Hidden tabs and paused capture can leave labeled gaps. A changed policy, a paused site or an exhausted quota can stop uploads. Reload after correcting the policy and obtain permission again.

### Verify the recording with an agent

1. Enable replay on a test or approved site with explicit confirmation (`ekg browser replay-policy --project shop --code store --mode masked_geometry --revision 0 --sample-pct 100 --retention-minutes 60 --confirm`, or via `ekg_browser_replay_policy` in an owner profile).
2. Load a page containing `data-ekg-replay="opt-in"`, marker secrets in text and inputs, a password field, a form, scrollable content and navigation links, **before** calling `window.ekg?.replay?.start({ consent: true })`. Confirm zero `POST /b/store/replay` requests are sent and `ekg browser replay-sessions --project shop --code store --range 1h` shows no session.
3. Grant consent via `window.ekg?.replay?.start({ consent: true })`, interact with non-sensitive controls, type into a password field, scroll and navigate. Inspect `ekg browser replay-sessions` and `ekg browser replay-frames --project shop --code store --session-id SESSION_ID` (or `ekg_browser_replay_sessions` / `ekg_browser_replay_frames`) and verify:
   - Frames contain only numeric geometry rects (`input`/`masked_block` marked `masked: true`) and closed interaction vocabulary.
   - None of the marker secrets, text, URLs, CSS selectors, password interactions or form values appear in any network payload or stored frame.
   - `ekg browser report --project shop --code store --range 1h` shows ordinary page views and events unaffected (no duplicate page views from replay).
4. Trigger `window.ekg?.replay?.optOut()`, `window.ekg?.replay?.stop()`, or `window.ekg?.reset()` (logout), perform more clicks/scrolls, and confirm no further `/b/store/replay` requests are sent.
5. Disable or clear test recordings when finished: `ekg browser replay-policy --project shop --code store --mode off --revision 1 --clear-frames --confirm`.

## Related guides

- [Understand visitors](analytics.md)
- [Measure a launch](outcomes.md)
- [Investigate a service](traces.md)
