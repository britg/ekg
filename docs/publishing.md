[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Plan a launch

Draft and schedule a post, move from Upload-Post, approve several accounts, publish a thread or correct a delivery.

- [Try a private draft](#try-a-private-draft)
- [Schedule a launch](#schedule-a-launch)
- [Customize a cross-post](#customize-a-cross-post)
- [Review several accounts together](#review-several-accounts-together)
- [Publish a thread](#publish-a-thread)
- [Hold a queue or repost an original](#hold-a-queue-or-repost-an-original)
- [Correct a scheduled post](#correct-a-scheduled-post)
- [Correct a live post](#correct-a-live-post)
- [Preview a move from Upload-Post](#preview-a-move-from-upload-post)
- [Schedule reviewed drafts together](#schedule-reviewed-drafts-together)

## Try a private draft

These commands use a separate project and a placeholder Mastodon destination. They require no credentials and send nothing. The profile should report `can_publish: false` and the calendar should show one `draft`.

```sh
ekg accounts add --project sandbox --account rehearsal --network mastodon --base https://social.example
ekg post preview --project sandbox --to rehearsal --text 'Release notes' --campaign rehearsal
ekg post draft --project sandbox --to rehearsal --text 'Release notes' --campaign rehearsal
ekg posts --project sandbox --state draft
```

To publish, [connect a real account](accounts.md#connect-in-the-browser) in your own project. Keep the example profile separate.

## Schedule a launch

Use the [provider guide](https://ekg-blood.vercel.app/integrations) to connect an account with publishing access. Preview the local time, destination and final copy before sending. The commands below do not publish.

```sh
ekg slots add --project shop --account studio --days mon,wed,fri --local-time 09:30 --timezone America/Chicago
ekg slots next --project shop --account studio
ekg post preview --project shop --to studio --text 'Now live' --campaign v2 --next-slot
ekg post draft --project shop --to studio --text 'Now live' --campaign v2
```

A queue slot is a time window for one post. The next available time is reserved separately for each destination when you enqueue. A weekly slot skips missing hours and selects the first occurrence of a repeated hour. To choose a specific repeated hour, use an RFC 3339 timestamp with its UTC offset. Editing an unsent post in Calendar returns it to drafts.

Bring a file into the private media library with `ekg media add FILE --project shop`. Use the resulting `asset:…` reference in `--media`. Attachments support PNG, JPEG, WebP, GIF, MP4, WebM, QuickTime and PDF with network-specific limits. A local file can be up to 256 MiB. Remote clients send chunks up to 4 MiB using the [OpenAPI media endpoints](https://ekg-blood.vercel.app/openapi.json). Some destinations fetch files over HTTPS. Those need a public `EKG_ORIGIN`. The generated file URL expires after two hours.

Inspect `ekg posts --project shop` and `ekg post receipts --project shop --id 1`. A confirmed failure can be edited independently and returned to drafts. If an outcome is uncertain, inspect the destination yourself. Use `ekg post reconcile --help` to record a verified result. Marking it sent never resends the post or its first comment. Confirmed absence permits a separate retry.

### Destination binding and upgrades

Every draft, queued post, launch, thread, follow-up comment and inbox reply records the approved destination identity (account slug, network, host or webhook endpoint, channel, API version, managed/host mode and verified provider identity) and rechecks it before delivery, retry and async polling. Routine credential renewal or token rotation for the same verified identity continues normally, while unverified manual token swaps require live identity proof or a fresh review.

If an account is replaced or work was queued before destination binding (such as a cold upgrade from v0.15.0):

- Unsent items stop in `failed` without calling either destination; in-progress uploads or ambiguous retries move to `uncertain` with their existing receipt preserved.
- To restore delivery on the original destination, reconnect the original account and retry (`ekg post retry`).
- To approve a standalone post or pre-upgrade draft for the current account, inspect the profile and copy, save it back to drafts with `ekg post edit --project shop --id ID` (or **Calendar → Edit → Save changes**), then explicitly schedule or publish it (`ekg post reschedule` or `ekg post publish`). For an unsent thread, review and save part 1 with `ekg thread edit` before calling `ekg thread publish`.
- For `uncertain` items, inspect the destination first and record the verified outcome with `ekg post reconcile`. Launches require a new launch for a changed destination, and inbox replies or follow-up comments stay bound to their original account and non-expired source conversation.

## Customize a cross-post

In **Compose → Customize by account**, choose different text, media, visibility or a first comment for each selected account. Use **Skip shared fields** to omit a shared value. The advanced JSON input accepts other accounts alongside those controls. Use just one method per account.

Each `ekg_post_preview` row carries the same `review_token` for the entire batch. Give the owner the final copy, account, media, disclosures, notification settings and delivery time for every destination. After approval, pass the token back with the unchanged inputs to `ekg_post_enqueue`, a stable `idempotency_key` and `confirm=true`. The web composer requires the token. Older API and CLI clients can omit it. When supplied, changes to any resolved copy, account binding or slot reject the whole transaction. Get a fresh preview before retrying.

For the video preview, set `MOVIE` to the `asset:…` reference returned by `ekg media add` for a video in `shop`.

```sh
ekg post preview --project shop --to sky,studio --text 'Meet release two' \
  --overrides '{"sky":{"bluesky_card":{"uri":"https://example.com/v2","title":"Release notes","description":"See what changed."}},"studio":{"text":"We just shipped release two."}}'
ekg post preview --project shop --to video --media "$MOVIE" \
  --text 'A two-minute tour' --title 'Release two' --visibility unlisted \
  --youtube '{"tags":["release","product tour"],"category_id":"28","default_language":"en-US","notify_subscribers":false}'
```

- **Bluesky** accepts a native [website card](https://docs.bsky.app/docs/advanced-guides/posts#website-card-embeds) via `--bluesky-card` or `bluesky_card` in an account override. Supply your own HTTPS `uri` and `title` plus an optional `description` and `thumb`. The thumbnail must be a completed still JPEG, PNG or WebP `asset:…` in this project, at most [1,000,000 bytes](https://github.com/bluesky-social/atproto/blob/main/packages/api/lexicons/app/bsky/embed/external.json). Include essential visual context in the description. ekg never fetches the destination. Use a card in place of photo or video attachments. Standard links and hashtags in the message still work.
- **YouTube** accepts [upload metadata](https://developers.google.com/youtube/v3/docs/videos) via `--youtube` or `youtube` in an account override. Use a numeric string for a valid category in your region, a BCP 47 language tag, and up to 500 characters of tags including separators and quotes. Set `self_declared_made_for_kids` and `contains_synthetic_media` only from the creator’s choices. Omitting a disclosure leaves it unset. Explicit `false` is sent as false. The upload defaults to private and [subscriber notifications](https://developers.google.com/youtube/v3/docs/videos/insert) default to off. YouTube determines whether any notification is delivered. Omit first comments for private videos and videos made for kids.
- In a launch or post targeting multiple networks, place provider settings on the matching account. A YouTube override merges fields with shared options. An Instagram or Bluesky card override replaces its entire object. A `null` override clears the corresponding object. On `post edit`, omit the object to keep the saved value, pass a replacement or pass `{}` to clear it. Editing scheduled copy in place keeps provider settings unchanged.

## Review several accounts together

Choose **Campaigns → Plan a launch** or ask an agent to run the `announce` prompt. This example uses two connected profiles and places the second link in a Mastodon reply. Both commands leave the posts unpublished.

```sh
ekg launch preview --project shop --campaign v2 --to studio,community \
  --destination-url https://example.com/releases/v2 --text 'Version 2 is here' \
  --overrides '{"community":{"text":"See what changed","link_placement":"first_comment"}}'
ekg launch draft --project shop --campaign v2 --to studio,community \
  --destination-url https://example.com/releases/v2 --text 'Version 2 is here' \
  --overrides '{"community":{"text":"See what changed","link_placement":"first_comment"}}'
```

Use the same arguments in both calls. Each copy gets a distinct `ekg_link` and the account slug as `utm_source`. Set `EKG_ORIGIN` to the collector’s reachable HTTPS origin for short links. They stay private until their posts are scheduled. Without a public collector, direct tagged links support landing page attribution. They cannot record redirect clicks. Set `--link-mode direct` or `--link-mode redirect` to require one behavior.

The default idempotency key is the campaign. Use a different `--idempotency-key` for a follow-up announcement. Retry a draft request with its original arguments to reopen the same posts. A change to any target, schedule slot or draft requires a fresh review. **Launches** shows each delivery and links to the campaign funnel, inbox and performance reports.

Before approving a saved draft, check technical health and social readiness without queuing or sending anything:

```sh
ekg launch readiness --project shop --id ID --range 1h --source checkout
```

`ekg launch readiness` (owner MCP `ekg_launch_readiness`) and the **Pre-launch readiness** panel in **Launches** report scoped service errors, availability, active and recently recovered incidents, remaining error budgets, destination credentials, held queues, stale feeds, latest cached Threads publishing quota and reviewed delivery times while keeping health, uncertainty and freshness distinct. The check is strictly read-only: it never fetches the destination URL, calls live providers, changes the queue or mints a `review_token`.

For Threads accounts, run `ekg creator-options --project shop --account ACCOUNT` (owner MCP `ekg_creator_options`, or **Publishing quota** in **Accounts**) before launching to verify `/me` and fetch `/{threads-user-id}/threads_publishing_limit` (`quota_usage`, `config`, `reply_quota_usage`, `reply_config`). The latest bound snapshot appears read-only in account setup (`ekg accounts` / **Accounts**), post and thread previews (`ekg post preview`, `ekg thread preview`, **Compose**) and launch review/readiness (`ekg launch get`, `ekg launch readiness`, **Launches**) without auto-refreshing, inventing a reset time or reusing evidence after account, host or credential changes. Post and reply counters stay separate, and multi-post plans compare cumulative planned and already-queued items against remaining capacity.

Use `ekg launch get` to review the saved copies, warnings and delivery times. Choose the same delivery mode when you schedule the launch. A new mode, changed time, occupied opening or edit requires a fresh review.

- `--delivery now` queues the group for immediate delivery. This is the plan returned by `launch draft` and by `launch get` without a delivery option.
- `--delivery slots` uses each profile’s next opening. Check the local time and UTC instant for every profile.
- `--delivery time` uses one time for everyone. Supply `--scheduled-at` with a UTC offset or pair a local time with `--timezone`.

For a fixed time, replace `TIMESTAMP` with a future RFC 3339 date and time. Review the first command’s output with the owner. Only after approval, use its token in the second command.

```sh
ekg launch get --project shop --id ID --delivery time --scheduled-at TIMESTAMP
ekg launch schedule --project shop --id ID --delivery time --scheduled-at TIMESTAMP \
  --review-token TOKEN --confirm
```

All posts enter the queue together. Each provider can still accept or reject its own delivery independently.

Once any post leaves the draft stage, `ekg launch get` and the Launches page show saved copy, the original links and the latest available receipts, including failed attempts. History remains readable after a profile disconnects or the collector origin changes. It has no scheduling token. Use `ekg post receipts` for the full attempt history and create a new launch to publish again.

## Publish a thread

Open **Post threads** or use the `thread` commands with native Bluesky, Mastodon, X or Threads accounts. Pass one long `--text` for automatic splitting. To force a break, put `---` on a line by itself. For exact copies, pass `--parts` as an ordered JSON array. Each part takes `text`, up to four `media` asset references and optional `alt` text.

```sh
ekg thread preview --project shop --to studio --parts '[{"text":"Release day"},{"text":"What changed"}]'
ekg thread draft --project shop --to studio --parts '[{"text":"Release day"},{"text":"What changed"}]' --idempotency-key launch-v2-thread
ekg threads --project shop
ekg thread get --project shop --id 1
```

Each destination has a separate draft and revision. Use the actual ID and revision from your results. For Mastodon, choose `--reply-visibility unlisted` to limit the audience of follow-ups. Provider character and media limits vary. When every remaining part is approved, `ekg thread publish` takes `--id`, `--revision` and `--confirm`. It starts immediately unless you add `--at` or `--next-slot`.

A reply waits for its parent’s receipt. If the provider rejects a part, correct it with `thread edit` using its one-based `--position` and review the new revision. If a response is lost, verify the post and use `post reconcile` with the **post** ID. Sent thread parts require the native `--remote-id` and Bluesky additionally requires the record’s `--cid`. Review the remaining thread before resuming. Cancelling a thread leaves published parts online.

## Hold a queue or repost an original

```sh
ekg queue list --project shop
ekg slots suggest --project shop --account studio --timezone America/Chicago
ekg post repost-preview --project shop --account studio --post-id 42 --next-slot
```

- In **Calendar**, pause one account to hold new sends, retries and media awaiting publication. Already-submitted media may still finish at the provider. Review overdue jobs before resuming. Reflow uses future slots or staggered times. Choosing `keep` can send overdue posts immediately.
- Suggested times require at least ten measured posts and repeated activity at the same hours. Inspect the sample and coverage before applying a reviewed suggestion. The suggestion is observational.
- From **Post performance** or **Calendar**, preview a native [Mastodon boost](https://docs.joinmastodon.org/methods/statuses/#boost), [Bluesky repost](https://docs.bsky.app/docs/api/com-atproto-repo-create-record), [X repost](https://docs.x.com/x-api/users/repost-post) or [Threads repost](https://developers.facebook.com/docs/threads/repost-posts). Use a sent `post_id`, an active `track_id` or a `remote_id` you verified. Choose `scheduled_at`, `next_slot` or a `delay_minutes` offset from a known original time. For an authorized repost, repeat the preview arguments in `ekg_post_repost` with `review_token`, `idempotency_key` and `confirm=true`. A repost gets its own receipt and stays separate from original-post analytics.

## Correct a scheduled post

In **Calendar**, choose **Edit copy** on an unsent post. Compare the replacement with the queued copy, verify the account and time, then choose **Save and keep schedule**. The original stays queued until you approve.

```sh
ekg posts --project shop --state queued
ekg post scheduled-edit-preview --project shop --id 42 --text 'Version 2 ships Friday'
```

- An agent can use `ekg_post_scheduled_edit_preview` from the drafts or social profile. After approval, repeat the same arguments with `ekg_post_scheduled_edit` in the social profile, its `review_token` and `confirm: true`. The equivalent CLI command is `ekg post scheduled-edit` with `--review-token` and `--confirm`.
- Supply the full text, including any unchanged lines. Omitted `title` and `first_comment` stay as saved. Use an explicit empty string to remove one where the destination permits it. The account, audience, media, campaign and time stay fixed.
- Reviews expire after ten minutes or one minute before delivery, whichever comes first. A concurrent change invalidates the review. Editing leaves a paused queue paused. If a response is lost, read the post again before deciding what to do.
- Use this for one standalone post with no attempts. Shared cross-posts, launches, threads, replies, reposts and TikTok have separate approval requirements. **Edit as draft** lets you change more fields on eligible posts and clears the schedule when saved.

## Correct a live post

Open a sent receipt in **Calendar** or ask your agent to use the `correct` prompt. Start with the local delivery ID. The preview shows the last copy saved by ekg and sends nothing. Compare it with the current post on the network. Verify the account, audience, link and requested change.

```sh
ekg post live-edit-preview --project shop --id 42 --text 'Version 2 ships Friday'
ekg post unpublish-preview --project shop --id 42
ekg post live-history --project shop --id 42
```

Choose one action. After approval, repeat the exact inputs with `post live-edit` or `post unpublish` and add that preview’s `--review-token` and `--confirm`. A change to the copy, destination, action or attempt history invalidates the review. Only an original receipt recorded by a version of ekg that saved its destination binding qualifies. Imported items, manual confirmations, simulations and earlier deliveries stay under native management.

| Destination | Edit | Remove |
| --- | --- | --- |
| [Mastodon](https://docs.joinmastodon.org/methods/statuses/), LinkedIn, Facebook Page feed posts without media | Text | Delete |
| [WordPress](https://developer.wordpress.org/rest-api/reference/posts/) | Title, body, link, public or private visibility | Move to Trash |
| [DEV](https://developers.forem.com/api/v1) | Title, Markdown, canonical URL | Return to draft |
| [YouTube](https://developers.google.com/youtube/v3/docs/videos/update) | Video title or description, or a separate thumbnail replacement | Delete video |
| Slack bot, Discord bot or webhook, Telegram single message | Message text or caption | Delete message. Telegram limits bot deletion to 48 hours |
| X, Threads, Bluesky | Use the network | Delete. Bluesky requires the original record version |
| Optional [Upload-Post bridge](https://docs.upload-post.com/api/edit-post) | Facebook, LinkedIn and YouTube | [Unpublish](https://docs.upload-post.com/api/unpublish-post) those three plus X, Threads, Pinterest, Mastodon, WordPress and DEV with a platform receipt |

Provider permissions still apply. There is no cross-account cascade. Finish threads and resolve pending replies first. Previous readings, receipts and campaign links stay in ekg. Removal stops polling the item. Networks can retain history or remove related replies.

If a connection drops, check `post live-history` and inspect the provider. Never retry a change while its outcome is unknown. Once verified, record `post live-resolve --project shop --id 42 --change-id ID --state applied --confirm` or choose `unchanged`. Recording the result sends no request.

## Preview a move from Upload-Post

Export your scheduled queue (`GET /api/uploadposts/schedule`, or a single job from `GET /api/uploadposts/schedule/<job_id>`) and optional execution history (`GET /api/uploadposts/history`) as JSON, then preview the migration offline without network writes:

```sh
ekg upload-post preview --project shop --export-file schedule.json --history-file history.json
ekg upload-post migrate --project shop --export-file schedule.json --history-file history.json \
  --review-token TOKEN --confirm
```

- `ekg_upload_post_migrate_preview` (CLI `ekg upload-post preview`) maps destination accounts, source IDs, timestamps (preserving explicit UTC offsets and IANA timezones) and media references while reporting unsupported fields and past, already-sent, in-progress, duplicate or missing-account items.
- `ekg_upload_post_migrate_drafts` (CLI `ekg upload-post migrate`) creates only private, unarmed drafts on explicit confirmation with the preview’s `review_token`. Replaying the same export preserves stable draft identities without duplicating jobs, downloading remote assets or leaking credentials.
- Cancel each transferred Upload-Post job (`DELETE /api/uploadposts/schedule/<job_id>`) and re-check Upload-Post history before scheduling the matching ekg draft so nothing sends twice.

### Bring recurring time slots across

Export your profile’s [queue settings response](https://docs.upload-post.com/api/queue-system/) (`GET /api/uploadposts/queue/settings`) as JSON, then preview, verify local queue state and apply offline for one explicit destination:

```sh
# 1. Preview mapped weekdays (0=Mon..6=Sun), timezone, DST shifts, collisions and warnings
ekg upload-post slots-preview --project shop --account studio --export-file queue-settings.json

# 2. Verify existing windows and queue pause state before approving
ekg slots list --project shop
ekg queue list --project shop

# 3. Apply the approved recurring slots with the preview's review_token
ekg upload-post slots-import --project shop --account studio --export-file queue-settings.json \
  --review-token TOKEN --confirm
ekg slots next --project shop --account studio
```

- Upload-Post queue settings apply across a whole profile and the ordinary response omits a profile identity, so confirm the chosen `account` before applying (a mismatched `profile_username` on an Upload-Post bridge or malformed/ambiguous identity fields are blocked).
- Unconfigured defaults (`configured: false`), automatic slots (`slots_mode: "auto"` or active/malformed `auto_*` metadata), multi-post capacity (`max_posts_per_slot > 1`), manual `full_slots` exceptions, DST-skipped or ambiguous active hours, overlapping existing windows, duplicate JSON keys and unrecognized rules are rejected before writing.
- Owner-only MCP uses inline `export` JSON (`ekg_upload_post_slots_preview` in `drafts`, `social` or `all`; `ekg_upload_post_slots_import` in `social` or `all`) without reading server files. Confirming adds only approved non-overlapping slots, preserves existing windows, reservations, drafts and pause state, and replays idempotently only for the same destination identity.

## Schedule reviewed drafts together

After importing private drafts from Upload-Post or a CSV/JSON content calendar (or saving standalone future drafts), review and queue a bounded selection of 1–100 draft IDs together without retyping each post:

```sh
# 1. Import drafts from Upload-Post and/or a CSV calendar (creates private drafts only)
ekg upload-post migrate --project shop --export-file schedule.json --review-token UP_TOKEN --confirm
ekg calendar import --project shop --file week.csv --review-token CAL_TOKEN --confirm
ekg posts --project shop --state draft

# 2. Preview exact copy, media, provider settings, destinations, local time and UTC
ekg post drafts-schedule-preview --project shop --post-ids 11,12,13 --timezone America/Chicago

# 3. After explicit owner approval and retiring any moved Upload-Post jobs, queue atomically
ekg post drafts-schedule --project shop --post-ids 11,12,13 --timezone America/Chicago \
  --review-token REVIEW_TOKEN --confirm
```

- **Same review over CLI and MCP**: Agents call `ekg_post_drafts_schedule_preview` (available in `drafts`, `social` and `all`) and, only after explicit approval, repeat the exact arguments with `review_token` and `confirm=true` in `ekg_post_drafts_schedule` (`social` or `all`).
- **Preserved future dates and explicit fallback plans**: Valid future draft dates (at least 60 seconds ahead) are preserved by default, and drafts with missing, past or imminent dates are rejected instead of silently sending now. Supply explicit per-draft future times with `--times '{"12":"2027-02-10T09:30"}'` or choose `--missing-time next_slot`, `--missing-time time --at TIMESTAMP` or `--missing-time stagger --at TIMESTAMP --spacing-minutes 60`.
- **Expiring plan binding and revalidation**: One `review_token` (valid for up to ten minutes, or until one minute before the earliest scheduled post) binds every selected draft’s exact copy, media assets, provider settings, destination identity, queue pause state, times and conflicts. Editing a draft, changing an account or creating a slot collision invalidates the preview until you re-preview.
- **All-or-none queueing and safe retries**: All selected drafts enter `queued` together or none do; unrelated drafts remain untouched in `draft`. Exact retries with an already-applied `review_token` replay idempotently without duplicates.
- **Dedicated workflows stay enforced**: Coordinated launches (`ekg_launch_schedule`), multi-post threads (`ekg_thread_publish`), inbox reply suggestions (`ekg_inbox_suggestion_approve`), replies, reposts (`ekg_post_repost`), TikTok Direct Post (`ekg_post_tiktok_review` / `ekg_post_tiktok_submit`) and native Reddit (`ekg_post_reddit_review` / `ekg_post_reddit_submit`) are rejected with actionable reasons so their creator and community approvals cannot be bypassed.

## Related guides

- [Connect social accounts](accounts.md)
- [Prepare media and articles](media.md)
- [Measure a launch](outcomes.md)
