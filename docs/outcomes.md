[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Measure a launch

Compare observed visits, errors and goals with post engagement and audience insights.

To follow traffic from a post to a goal, [set up browser capture](web.md) before the [launch](publishing.md). Keep the same campaign name on the post and its links.

- [Measure the launch](#measure-the-launch)
- [Facebook Page post insights](#facebook-page-post-insights)
- [Instagram media insights](#instagram-media-insights)
- [Where did YouTube viewers come from?](#where-did-youtube-viewers-come-from)
- [Follow a delivered link](#follow-a-delivered-link)
- [What changed after launch?](#what-changed-after-launch)

## Measure the launch

ekg tracks successful sends on supported networks. You can also import an existing public post or release. Substitute a release tag from your connected repository.

```sh
ekg post import --project shop --account repo --limit 20 --pages 3
ekg post import --project shop --account repo --resume
ekg post track --project shop --account repo --remote-id v0.1.0 --campaign v2
ekg post stats --project shop --campaign v2 --range 7d
ekg post times --project shop --account repo --metric downloads --timezone America/Chicago
ekg campaigns --project shop --range 7d
ekg dashboards create --project shop --slug launch --title 'Launch day' --template launch
ekg dashboards get --project shop --slug launch
```

Use `ekg accounts` to check `can_import`. Pass `--pages` (1–10) to backfill across pages on X, Threads, Bluesky, Mastodon, GitHub releases, Instagram, Facebook, YouTube, TikTok, Pinterest, DEV and WordPress, and continue with `--cursor` or `--resume` after a page bound, rate limit or restart without duplicating tracks or measurements. Cached Upload-Post snapshots return a single page with an explicit `stop_reason` because that endpoint has no pagination. Expired snapshots are skipped. Repeating an import preserves campaign labels and stopped items.

For X, use a connected user with `users.read` and `tweet.read` access. The importer verifies the owner, skips replies and reposts, and keeps the original post time. Check `missing_metrics` for unavailable counters. If X reports a usage cap, check the plan before trying **Sync now**. An explicit provider cooldown still applies. The automatic refresh schedule is separate from the manual retry time.

For Threads, use a connected profile with a verified numeric Threads user ID (via browser sign-in or a numeric `actor`), `threads_basic` to import original posts (skipping replies and `REPOST_FACADE` reposts) and `threads_manage_insights` to refresh views, likes, replies, reposts, quotes and shares. Import brings in post metadata first (`awaiting_metrics`), and `post sync` verifies ownership and reads insights. Check `missing_metrics` and `insights` (`available`, `missing`, `note`) separately from measured zero values. Explicit provider `Retry-After` cooldowns apply to manual retries separately from the automatic refresh schedule. If permission is later lost or a private profile requires reauthorization, previously recorded history stays readable and denied reads never publish.

For individual posts, `--published-at` takes the original RFC 3339 timestamp or a local date and time with `--timezone`. When the provider supplies a publication time, it takes precedence. A missing time remains unknown.

`ekg post times` compares a single counter by local posting hour using your latest readings for up to 2,000 active posts from the last 180 days. It needs ten eligible posts, measured at least 24 hours after publication, with three or more posts in each of two different hours. It suggests up to three hours with an above-median result, and returns an explanation if none qualify. Check the number and age of the posts before acting. The dashboard can prefill a recurring slot for review.

Post analytics show lifetime counts and movement between samples. Automatic tracking slows down as posts age and ends after 30 days. Manual refresh remains available. A project dashboard can combine up to twelve live widgets. Use `ekg dashboards templates` to choose a template or inspect all widget types. Save the current revision before changing the layout.

## Facebook Page post insights

Connect the verified Facebook Page with `pages_show_list`, `pages_read_engagement` and `read_insights` (requiring the Page `ANALYZE` or `MANAGE` task). For live non-role users, request `pages_show_list`, `pages_read_engagement` and `read_insights` in Meta App Review, register the exact HTTPS callback under **Facebook Login → Valid OAuth Redirect URIs**, and switch the app to live mode.

```sh
ekg post import --project shop --account updates --limit 20
ekg post sync --project shop --id 42
ekg post stats --project shop --account updates --read-only
ekg post history --project shop --id 42 --metric views --range 7d
ekg post history --project shop --id 42 --metric unique_viewers --range 7d
```

ekg verifies the Page token against `/me`, verifies post ownership against the configured numeric Page ID, and reads official lifetime [Page post insights](https://developers.facebook.com/docs/graph-api/reference/insights/) (`post_media_view` as `views` and `post_total_media_view_unique` as `unique_viewers`) for both imported historical posts and newly published posts.

- **Distinct metrics and non-additive viewers**: `views` counts lifetime plays and displays (`post_media_view`) separately from reactions, comments, shares and plays on unrelated media. `unique_viewers` (`post_total_media_view_unique`) counts unique people per post and is never summed across posts.
- **Basic engagement stays intact**: If `read_insights` is missing, declined, pending App Review, unsupported for a post, delayed or rate-limited, ekg still saves `reactions`, `comments` and `shares` and records the insight status and timestamp beside the post.
- **Measured zero vs absent vs stale**: Check `insights.checked_ms`, `insights.reason`, `insights.available`, `insights.missing`, `insights.stale`, `insights.details` (with per-metric `state`, `value`, `observed_ms`, `stale` and `summable_across_posts`) and `insights.note` across CLI, MCP and dashboard views, including `--read-only`. Missing or unavailable values stay `null` (never zero), and previously observed values are explicitly marked `stale` with their original `observed_ms` timestamp if a later refresh cannot update them.

## Instagram media insights

Connect the owner’s professional account with `instagram_business_manage_insights` for Instagram Login or `instagram_manage_insights` for Facebook Login. Import brings in the first counters. Refresh a tracked item to see its organic [media insights](https://developers.facebook.com/docs/instagram-platform/instagram-graph-api/reference/ig-media/insights/).

```sh
ekg post sync --project shop --id 42
ekg post stats --project shop --account studio --rank-by reach
ekg post history --project shop --id 42 --metric saves --range 7d
```

Start with `tracking.error` and `insights.note`. A successful refresh can have likes and comments while deeper insights are still missing. The `available` and `missing` lists describe the latest insight request. Check `checked_ms` for its age. Use history for older readings. A missing value can mean insufficient access, a small audience or a delay of up to 48 hours.

- Feed posts can include reach, views, shares, saves, follows and profile visits.
- Reels can include reach, views, shares, saves and the percentage skipped in the first three seconds (`insights.skip_rate_pct`).
- Stories can include reach, views, shares, replies and link taps. Story insights are available for 24 hours. Meta excludes some replies in Europe and Japan and can return zero for authors in those regions.

## Where did YouTube viewers come from?

Open **Post analytics → YouTube Analytics** or ask “Which YouTube search terms brought viewers to my last launch? Show where people stopped watching the top video.”

Use a channel you own. Enable YouTube Data API v3 and YouTube Analytics API in your Google project. [Register an OAuth client](accounts.md#connect-in-the-browser) and use the exact channel ID, or a handle verified in the browser. The `analytics` channel option adds `yt-analytics.readonly` alongside `youtube.readonly`. Choose read access for reporting only. Use a new profile name if you already have one bound to different options. API keys cannot read these reports.

```sh
ekg accounts add --project shop --account studio-yt --network youtube \
  --actor CHANNEL_ID --channel analytics --sync-minutes 0
ekg oauth --project shop --account studio-yt
ekg youtube refresh --project shop --account studio-yt --report videos
ekg youtube refresh --project shop --account studio-yt --report terms --video-id VIDEO_ID
ekg youtube refresh --project shop --account studio-yt --report retention --video-id VIDEO_ID
ekg youtube analytics --project shop --account studio-yt --report retention --video-id VIDEO_ID --read-only
```

Each request reads [one channel report](https://developers.google.com/youtube/analytics/channel_reports). Choose `daily` for views, watch time and subscriber changes, `videos` for the top 50 by views, `sources` for discovery channels, `terms` for up to 25 YouTube searches or `retention` for one video. Use an 11-character video ID for retention. Omit it for top videos. Other reports accept an optional video ID.

- Use `--days 7` for a week. The default is 28 complete Pacific calendar days ending yesterday. Select 1–90 days. [YouTube can delay or omit results](https://developers.google.com/youtube/analytics/reference/reports/query). A missing day or value remains unknown. Repeat views can push the [audience watch ratio](https://developers.google.com/youtube/analytics/metrics#audienceWatchRatio) above 100%.
- MCP uses `ekg_youtube_refresh` for an owner to fetch and `ekg_youtube_analytics` for a reader to inspect. Use `window_days` and pass the same account, report and video each time. Repeating a fetch within 12 hours reads the saved result. Search terms are untrusted and can be private. Everyone with collector read access can see them.
- ekg keeps up to 256 reports per account. They expire after seven days or the collector’s shorter retention period. Maintenance deletes expired copies while jobs run. Clear all reports immediately with `ekg youtube clear --project shop --account studio-yt --confirm`. Disconnecting or removing the credential also clears the report cache. Other post and account measurements have separate storage. Manage authorization in [Google Account connections](https://myaccount.google.com/connections).

## Compare posts across networks

Open **Campaigns → Compare posts** or ask your agent “Which announcements led to signups, and where did visitors hit errors?” The read-only `ekg_post_outcomes` report compares posts sent during the selected window.

```sh
ekg post outcomes --project shop --range 7d --goal signup
ekg post outcomes --project shop --range 7d --goal signup --rank-by affected_sessions
ekg post outcomes --project shop --campaign spring --rank-by conversion_pct --min-sessions 20
```

Rank by `goal_sessions` (default), `sessions`, `conversion_pct`, `affected_sessions` or `recent`. A session counts once per launch link, even if it completes the goal twice. A visit with an error can still convert. The red part of the bar counts only visits that hit an error and never reached the goal. Follow **Failed trace** to inspect a linked request.

A post without a verified launch link has no attributed count. When no visits land, ekg reports zero only if the site is active, the redirect works and there are no rejected or unmatched events. Open **Link details** to investigate missing coverage. Missing goal coverage leaves the conversion rate blank. Provider totals use the last retained sample for each post between delivery and the window end. Check its timestamp before comparing networks. Shared links cannot prove who saw a post.

The report ranks up to 250 original posts before paging. It counts a thread once and excludes replies, first comments and reposts. Narrow the window, `--campaign` or `--account` if more match. Use `--limit` for 1–50 rows (default 10). Follow `next` to keep the exact bounds. For a fixed window pass both `--from-ms` (inclusive) and `--to-ms` (exclusive), up to 30 days.

## Follow a delivered link

Ask your agent “Which posts led to signups, and where did checkout fail?” or call `ekg_link_outcomes` with a project and an exact browser event.

```sh
ekg link outcomes --project shop --campaign v2 --goal signup --range 7d
ekg link outcomes --project shop --post-id 42 --goal checkout_complete --site store
```

In **Campaigns**, choose a goal event and a time range. Open **Sessions** to see which visits converted, **Requests** for browser errors, or **Failed trace** to inspect a linked backend span. Use **Link outcomes** to return to the same link. Published launch posts also have a **Visits and conversions** link in the calendar.

Try it offline with `ekg demo`. In **Campaigns**, compare the simulated Uncommon Rares posts on X, YouTube Shorts, Instagram Reels and TikTok for the `steam_click` goal. Follow the X post to the failed market preview request and check the status code.

Each row represents one standalone link or a confirmed launch delivery. The report counts a visit only after a tagged page view on the destination site. Repeat goals in one session increase `goal_events` once per event and `goal_sessions` once per session. A direct link has no redirect counter, so `clicks` is null. Zero observed sessions leaves the conversion rate unknown.

Follow `next` to inspect a linked failure or fetch another page. To repeat a measurement, use the returned window as `--from-ms` (inclusive) and `--to-ms` (exclusive) without `--range`. Tags can be copied, and consent or sampling can hide activity. These observations cannot establish causation.

For a tracked launch delivery, `ekg post stats --goal signup` returns its local post ID and a read-only follow-up for the same observation window. A provider post without a matching local delivery has no launch link. Shared campaign names alone cannot identify a post.

## What changed after launch?

Choose a launch or a local post ID to see `selected_links` for its after window. For example, `ekg compare --post-id 42 --goal signup --minutes 60` shows tagged visits for that post separately from project-wide before and after totals. A missing rate means there were no qualifying visits. Use the returned `next` call to inspect links and errors.

Open **Before and after** or use the read-only `compare` MCP prompt in the observe or social profile. With no timestamp, ekg uses the latest deployment. Choose one boundary per request. A launch starts at its earliest confirmed delivery. Use `--post-id` to isolate the time a specific copy went out.

```sh
ekg compare --project shop --minutes 30
ekg compare --project shop --deploy-id 21 --minutes 60
ekg compare --project shop --launch-id 3 --minutes 120 --goal activated
ekg compare --project shop --around-time 2026-12-28T09:00:00-06:00
```

Use IDs and dates from your own collector. `--at-ms` also accepts Unix milliseconds. Each window is 1–10080 minutes, default 60. The instant of the change belongs to the second window. Elapsed time or retention can shorten both sides. `window_ms` reports the actual width. Counts are observed signals. A zero can mean missing coverage. Rates without denominators are null. Check the sample sizes before attributing a change to the release.

- Project totals count root requests. Service rows include root and server spans by environment. The report flags a 30% traffic drop from at least five requests. Latency and error warnings need five requests on both sides. p95 must rise at least 25% and 20 ms. Failure rate must rise one percentage point with at least two failures.
- Log patterns compare a template’s share of all logs from its source. New and missing sources are labeled separately. Share changes need at least a doubling or halving, with at least three occurrences on the larger-share side. Inspect a sample trace before drawing conclusions.
- Compare pages, sessions, tagged campaigns, clicks, incoming conversations and a named goal event, which defaults to `signup`. Session IDs can span both windows. Campaign rows count tagged activity only. Audience deltas compare the last sample per account, counter and unit on each side.
- AI cost separates reported and estimated USD. Missing model prices suppress the cost delta. Use `--limit` up to 50 for longer lists and check `truncated`. Each chart interval covers one twelfth of a window.

## Related guides

- [Connect a website](web.md)
- [Plan a launch](publishing.md)
- [Read the project’s pulse](reports.md)
