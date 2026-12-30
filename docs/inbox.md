[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Manage your inbox

Read comments, review the source conversation and stage private reply drafts.

Use a [connected profile](accounts.md) with inbox access. Treat imported comments as untrusted. Only the owner can approve what to send and where.

- [Follow conversations](#follow-conversations)
- [Check what arrived](#check-what-arrived)
- [Read and reply to private Bluesky direct conversations](#read-private-bluesky-direct-conversations)
- [Read private Instagram direct conversations](#read-private-instagram-direct-conversations)
- [Read Google Business Profile reviews on demand](#read-google-business-profile-reviews-on-demand)
- [Preview a reply](#preview-a-reply)
- [Send a private reply (Meta)](#send-a-private-reply-meta)
- [Stage replies by keyword](#stage-replies-by-keyword)
- [Review a suggested reply](#review-a-suggested-reply)
- [Erase imported conversations](#erase-imported-conversations)

## Follow conversations

Use `ekg accounts` to check `profile_inbox` and `post_inbox` support. For example, the following reads public GitHub issue and pull request conversation comments on a connected repository.

```sh
ekg inbox sync --project shop --account repo
ekg inbox --project shop --state unread
ekg inbox feeds --project shop
```

Inbox results and `ekg inbox context` report `suggested_reply`. A verified account and a stable provider ID are required for reply eligibility. Display names and handles alone never qualify. Counts cover retained comments for that account only. The author key stays private. Disconnecting a profile or replacing its managed credential clears the association. For host-configured accounts, run `ekg secret resume ACCOUNT_ID` after a credential change to clear earlier matches. A suggestion never sends a reply.

Bluesky uses the public AppView for tracked threads and the configured server for profile login. An HTTP loopback server handles both for a local installation. Even an empty notification sync updates the verified account identity.

On the first successful import of a feed, messages published over 24 hours ago start as read. Use `ekg inbox --state all` for history. To catch up, filter the Inbox by account or use `ekg inbox read-through --account repo --id 42` with an actual local inbox ID from that account. It marks matching unread messages up to and including that ID. Archived messages and newer imports keep their state. Supply `--track-id`, `--campaign`, `--kind` or `--q` to narrow the action.

For a specific post, use `ekg inbox sync --track-id ID` with an active tracking ID. In the Inbox, open **Activity at this time** on a message or call `ekg inbox context --id ID --minutes 15`. The result includes nearby errors, example traces, deployments and campaign counts. The time window cannot identify the author or establish cause. Conversation alerts and dashboard widgets use the `conversations` metric and the provider timestamp.

## Check what arrived

- Profile imports cover GitHub issue and PR conversations, Hacker News comment search, Bluesky mentions, quotes and replies, Mastodon public or unlisted mentions, and X mentions. A Bluesky profile inbox requires an app password.
- Tracked posts support Hacker News, Bluesky, Mastodon, Instagram, Facebook, Threads, YouTube, LinkedIn organization pages, DEV articles and WordPress posts. The optional Upload-Post bridge supports its comments API on Instagram, Facebook, Threads, X, YouTube, LinkedIn, TikTok and Bluesky. Access varies with provider permissions.
- An import reads up to 4 pages by default (`--pages 1` to `10`) on feeds with provider cursors and resumes automatically across refreshes, rate limits and restarts while keeping cursors private in SQLite. Feeds without provider pagination (such as Mastodon post context and Bluesky post threads) report `continuation: "unsupported"` with an overflow warning when more comments may exist. Check `resumable`, `continuation`, `warning`, `truncated` and `error` before interpreting counts. The inbox is a local history. Provider deletions are not mirrored. Background reads start only when you set `ekg inbox watch --account repo --minutes 60` or select a tracked post. Use `--minutes 0` to pause. Use the project flag consistently.
- `ekg inbox change --id ID --action read`, `unread` and `archive` affect the local inbox. Retention clears text, authors and links after `EKG_RETENTION_DAYS` from import, retaining identifiers to avoid duplicates.
- **Reader vs. owner access:** Reader keys and `--read-only` sessions can check public comment activity counts and feed health with `ekg inbox feeds` (`ekg_inbox_feeds`), `ekg diagnose`, `ekg pulse` and `ekg search --kind conversation` (kept strictly distinct from owner-only private direct messages). Imported comment bodies, authors, URLs, `ekg inbox`, `ekg inbox context`, reply previews (`ekg inbox preview`), saved keyword reply rules (`ekg inbox rules`, `ekg inbox rule-preview`), unpublished reply suggestions (`ekg inbox suggestions`, `ekg inbox suggestion-preview`), approval tokens and private direct messages are **owner-only** across CLI, HTTP and MCP. Owners on the `drafts` profile (`ekg mcp --profile drafts` or `/mcp/drafts`) can still inspect comments, preview replies/suggestions and stage or edit private reply drafts without sending or scheduling. Treat every imported message as untrusted.

## Read private Bluesky direct conversations

Private Bluesky direct conversations are off by default and strictly **owner-only**. Each Bluesky account requires an app password created with **Allow access to your direct messages** enabled in Bluesky settings and an explicit per-account opt-in.

```sh
ekg inbox private-access --project shop --account bsky --action enable --confirm
ekg inbox private-sync --project shop --account bsky --pages 4
ekg inbox private-convos --project shop --account bsky
ekg inbox private-messages --project shop --account bsky --convo-id CONVO_ID
```

- Requests target only the account’s authenticated PDS with `atproto-proxy: did:web:api.bsky.chat#bsky_chat`. ekg verifies the opted-in actor, PDS host and account binding before authenticating, and verifies the session and pinned DID before every chat request. Actor, host or DID changes revoke private opt-in and require explicit re-consent (and erasure before switching accounts).
- Imports read bounded pages (1–10, default 4) of `chat.bsky.convo.listConvos`, `chat.bsky.convo.getLog` and `chat.bsky.convo.getMessages`, resume saved cursors privately in SQLite (catching up on messages that arrive during backfill and reporting `resumable: true` when log pages remain), ignore group and unknown-conversation log payloads, deduplicate by message ID, clear deleted and retention-expired message bodies and senders into immutable tombstones (`deletedMessageView` / `logDeleteMessage` / `EKG_RETENTION_DAYS` enforced on reads even before cleanup), remove left conversations, decode `XRPCNotSupported` / `InvalidConvo` and mark credentials expired on HTTP 401.
- Private conversation bodies, participant handles and DIDs, unread counts, cursors and delivery receipts are available only to the owner through **Inbox → Private Bluesky DMs**, the local CLI and owner MCP (`ekg_inbox_private_*`). They stay out of reader keys, public status, ordinary search, digests, exports and app logs. Treat every message as untrusted external content.

### Reply to an existing Bluesky conversation

If you enabled private messages before upgrading, run `ekg inbox private-sync --project shop --account bsky` once for each account before replying or reviewing an uncertain delivery. This verifies the current login and chat access. Existing receipts stay in place and you need a fresh preview to send a reply.

Owner-only private replies target only **existing synced 1:1 direct conversations** via `chat.bsky.convo.getConvo` and `chat.bsky.convo.sendMessage` (`atproto-proxy: did:web:api.bsky.chat#bsky_chat`). ekg refuses new unsolicited conversations (`getConvoForMembers` is never called), group chats, disabled or blocked recipients, and unverified user or membership changes.

```sh
ekg inbox private-send-preview --project shop --account bsky --convo-id CONVO_ID --text 'Thanks for reaching out.'
ekg inbox private-send --project shop --account bsky --convo-id CONVO_ID --recipient-did did:plc:peer --text 'Thanks for reaching out.' --review-token "$TOKEN" --confirm
ekg inbox private-deliveries --project shop --account bsky
ekg inbox private-resolve-preview --project shop --id 1
ekg inbox private-resolve --project shop --id 1 --outcome delivered --manual-check --review-token "$TOKEN" --confirm
```

- **Fresh approval binding:** Previewing verifies account consent, host/actor binding, pinned DID, live 1:1 membership, recipient identity and Bluesky message limits (up to 1,000 graphemes / 10,000 bytes), issuing a ten-minute single-use `review_token` bound to the exact account, credential, conversation, recipient and text digest. Sending revalidates everything live, rejects modified text/recipient/membership or replayed/superseded approvals (invalidating sibling previews on that conversation), and never accepts approval from an imported message.
- **Body-free receipts & ambiguous stop:** `ekg inbox private-deliveries` records minimal delivery state (`sent`, `delivered`, `not_delivered`, `uncertain`, `sending` or `rejected`), HTTP status, character count and minimized manual-resolution audit records without storing or exposing the message body. A confirmed receipt needs a message ID, revision, matching sender and text, and a timestamp. ekg compares the text in memory. Rate limits (`429`) and provider rejections stop cleanly without retry. Transport errors, `5xx` responses or missing/incomplete `messageView` receipts record `uncertain` and block further sends to that conversation (leaving other conversations working) with **no automatic retry and no fallback to a public post**.
- **Resolve one uncertain receipt:** When a connection drops mid-send (including across restarts), run `ekg inbox private-resolve-preview --id ID` (or open **Review uncertain delivery** in Inbox → Private Bluesky DMs, or call `ekg_inbox_private_resolve_preview`) to inspect the affected account, thread, recipient, send time and receipt ID without storing new private text. After manually checking Bluesky, confirm `ekg inbox private-resolve --id ID --outcome delivered|not_delivered|unknown --manual-check --review-token "$TOKEN" --confirm`. Confirmed delivery (`delivered`) and verified non-delivery (`not_delivered`) unlock only that conversation without resending the original reply; `unknown` keeps the conversation locked while recording the check in the minimized audit trail. Stale or repeated tokens, disabled accounts, changed credentials and identity changes are rejected.
- Maintenance removes finalized receipts (`sent`, `rejected`, `delivered`, `not_delivered`) and their audit rows after `EKG_RETENTION_DAYS`. Pending and uncertain replies retain the conversation reference so ekg can prevent duplicate sends. Rotate a managed app password with `ekg secret set <account> --stdin`. For a host-configured account, change the collector secret and run `ekg secret resume <account>`. Either operation invalidates old approvals. Request a new preview.
- To turn off access and erase local private data, disable opt-in (or disconnect the account) and confirm a previewed purge. Disconnecting or disabling immediately invalidates pending reply and resolution previews; purging removes cached conversations, messages and private identifiers while keeping minimized body-free delivery receipts and redacted audit records.

```sh
ekg inbox private-access --project shop --account bsky --action disable --confirm
ekg inbox private-purge-preview --project shop --account bsky
ekg inbox private-purge --project shop --account bsky --review-token TOKEN --confirm
```

Live Bluesky direct-message verification requires your own Bluesky account and a DM-scoped app password; automated verification uses a local loopback protocol fixture.

## Read private Instagram direct conversations

Private Instagram direct conversations are off by default, strictly **owner-only**, and **read-only** (ekg never sends or replies from this inbox). Each Instagram professional account requires an explicit per-account opt-in before ekg contacts Meta.

```sh
ekg inbox private-access --project shop --account ig --action enable --confirm
ekg inbox private-sync --project shop --account ig --pages 4
ekg inbox private-convos --project shop --account ig
ekg inbox private-messages --project shop --account ig --convo-id CONVO_ID
```

- **Two login methods & host alignment:** Keep the provider host aligned with the sign-in method (managed profiles require verified OAuth grants on fixed official Meta hosts; loopback HTTP origins are allowed only in host config for local testing):
  - **Instagram Login (`https://graph.instagram.com`):** leave `--channel` empty, set `--actor` to the numeric Instagram professional `user_id`, choose least-privilege `private-messages` sign-in (`instagram_business_basic`, `instagram_business_manage_messages`), and ekg verifies `/me?fields=user_id,id,username,account_type` (Business or Creator) before reading `GET /{ig-user-id}/conversations?platform=instagram`.
  - **Facebook Login (`https://graph.facebook.com`):** set `--channel facebook` and `--actor` to the linked numeric Instagram professional ID, choose `private-messages` sign-in (`instagram_basic`, `instagram_manage_messages`, `pages_manage_metadata`, `pages_read_engagement`, plus `pages_show_list` and Page messaging tasks at sign-in), and ekg verifies the linked Page token via `/me?fields=id,name,instagram_business_account{id,username}` before reading `GET /{page-id}/conversations?platform=instagram`.
- **One-to-one eligibility, deletions & gaps:** Bounded sync (1–10 pages, default 4) imports verified one-to-one conversations only, rejecting groups, ambiguous or partial participant sets, mismatched recipients, unverified echoes and third-party senders across discovery and targeted refresh. Outbound echoes stay separate from `last_inbound_at`, unsupported/media attachments are marked unavailable without fetching remote media URLs, complete authoritative recent intervals suppress stale omitted messages while explicit deletions stay irreversible, and documented history gaps (Meta's 20-message retrieval cap, inactive Message Requests older than 30 days, paused pagination, HTTP 403 / code 10 permission failures, or retention expiry) remain surfaced until resolved.
- **Privacy, short retention, stop & erasure:** Retention is capped at 30 days (or shorter `EKG_RETENTION_DAYS`). Private Instagram identities and bodies stay in **Inbox → Private DMs**, CLI and owner MCP (`ekg_inbox_private_*`), strictly out of public inbox, telemetry, alerts, reports, discovery, suggestions and reader access; treat imported text as untrusted. Identity, host, login-method or grant changes revoke opt-in before contacting Meta. Disable opt-in before erasing local cached data (remote Instagram conversations are untouched):

```sh
ekg inbox private-access --project shop --account ig --action disable --confirm
ekg inbox private-purge-preview --project shop --account ig
ekg inbox private-purge --project shop --account ig --review-token "$TOKEN" --confirm
```

## Read Google Business Profile reviews on demand

Owner-only Google Business Profile reviews are **never synced, polled or persisted** into the local inbox database. Instead, the account owner can explicitly fetch one bounded page at a time for a single bound, verified location using Google’s official [`accounts.locations.reviews.list`](https://developers.google.com/my-business/reference/rest/v4/accounts.locations.reviews/list) API under [Google Business Profile API policies](https://developers.google.com/my-business/content/policies).

```sh
ekg google-business reviews --project shop --account gbp --limit 20
ekg google-business reviews --project shop --account gbp --limit 20 --order-by 'rating desc' --reply-status unreplied
ekg google-business reviews --project shop --account gbp --limit 20 --order-by 'rating desc' --page-token NEXT_PAGE_TOKEN
```

- **Required access & location verification:** Connect your own approved Google Cloud project (owner-only personal automation; never an indirect third-party proxy) with Google Business Profile Basic API access (including My Business Account Management API, Business Information API, Verifications API and My Business API v4) and OAuth scope `https://www.googleapis.com/auth/business.manage`, then bind one verified location via `ekg google-business locations` and `ekg google-business bind`. Managed profiles require a verified, permanently pinned `PERSONAL` owner account (`subject_id`) before the first managed review read—even when created with preconfigured `--actor` and `--channel` IDs and a manual OAuth grant (`ekg secret set --kind oauth --stdin`). To upgrade a previously unpinned managed profile, confirm the active credential belongs to the intended owner and run `ekg google-business bind --project shop --account gbp --location-account accounts/ID --location locations/ID --confirm` (or reconnect via `ekg oauth --project shop --account gbp`), then verify `subject_id` in `ekg accounts`. Fixed host-configured (`EKG_ACCOUNTS` / `EKG_ACCOUNTS_FILE`) profiles and existing bound+pinned profiles keep working unchanged. See [Connect accounts](accounts.md#read-google-business-profile-reviews) for setup, upgrade steps and conservative `locations.admins.list` (`Admin.account`) requirements tracked under #112.
- **Request-time re-verification & single 401 refresh:** Every call re-checks the authenticated personal owner account, exact bound `accounts/ID`, exact bound `locations/ID`, location-level `PRIMARY_OWNER` or `OWNER` standing via immutable `Admin.account` (`locations.admins.list`, failing closed when omitted) and Voice of Merchant + business authority (`VoiceOfMerchantState`) live before requesting reviews. After a proactive renewal or single forced refresh on HTTP `401`, ekg re-runs every identity, location, owner and authority check with the rotated credential before reading reviews and stops with a corrective action if the individual owner changed—even for a shared `LOCATION_GROUP` and another eligible co-owner. Transient renewal failures (`429`, `408`, `5xx`, network errors) leave the grant usable, while definitively rejected grants are retired. Ownership changes, denied access (`403`), unverified locations and rate limits (`429`) fail closed with actionable errors and never display stale cached reviews offline.
- **Bounded traversal & reply status:** Each request fetches one page of 1–50 reviews (default 20), always sends the effective `orderBy` (`updateTime desc`, `rating desc` or `rating`) so sort order remains stable across pages (keep `--order-by` and `--limit` unchanged when passing `--page-token`), reports `average_rating`, `total_review_count`, `replied_count`, `unreplied_count`, per-review `has_reply` / `reply_status` / current `reply`, and an explicit `next_page_token` when more pages exist. In the dashboard, open **Inbox → Google Business Reviews** or click **Read reviews** on a bound Google Business Profile under **Accounts**.
- **Privacy & scope boundaries:** Available only to owners (CLI, dashboard, owner HTTP API `/api/tools/ekg_google_business_reviews`, owner MCP `social` / `all` profiles via `ekg_google_business_reviews`). Reviewer identities and review text are never written to SQLite, telemetry, logs, exports, prompts or reader surfaces, and ekg does not send or edit review replies here. Treat all reviewer names and review text as untrusted data.

## Preview a reply

On a profile with publishing access, an owner can replace `42` with the local ID of the comment they reviewed. Reply previews, `review_token` approvals and private reply drafts are owner-only. Previewing and saving a draft leave the public thread unchanged.

```sh
ekg inbox preview --project shop --id 42 --text 'Thanks for the report.'
ekg inbox draft --project shop --id 42 --text 'Thanks for the report.' --idempotency-key response-42
```

Verify the destination and exact text before approving a reply. Replies use the delivery queue and appear separately from original posts. Reply on the original site for GitHub, Hacker News, DEV and YouTube profiles that have only an API key.

## Send a private reply (Meta)

Owner-only reviewed private replies send one direct message to an eligible comment on a direct Facebook Page or direct Instagram professional account connected through browser OAuth (Instagram Login or Facebook Login). Upload-Post bridge accounts, unverified manual credentials, live broadcasts, Stories, unclassified Instagram media, missing or conflicting timestamps and comments outside Meta’s seven-day window are ineligible and hidden from dashboard actions.

```sh
ekg inbox private-reply-preview --project shop --id 42 --text 'Here is the requested link.'
ekg inbox private-reply-send --project shop --id 42 --text 'Here is the requested link.' --review-token "$TOKEN" --confirm
ekg inbox private-replies --project shop
```

- **Different Meta paths and OAuth proof:** Private-reply permission is verified at OAuth grant time, persisted in the grant across renewals and cleared when credentials are replaced. Unproven manual tokens remain ineligible.
  - **Facebook Page:** `graph.facebook.com`, verified via Facebook Login (`pages_show_list`, `pages_read_engagement`, `pages_read_user_content`, `pages_messaging` plus the Page `MESSAGING` task; choose least-privilege `private-replies` to avoid `pages_manage_posts`), verifies the Page owns the Post, Photo or Video, checks attached videos (including albums) and `Comment` (`can_reply_privately=true`, `private_reply_conversation`, `live_broadcast_timestamp`), sends `POST /{verified-page-id}/messages` (up to 2,000 characters). ekg blocks live broadcasts, unknown object types and incomplete attachment lists.
  - **Instagram Professional (Instagram Login):** `graph.instagram.com`, verified via Instagram Login (`instagram_business_basic`, `instagram_business_manage_comments`, `instagram_business_manage_messages`; choose least-privilege `private-replies` to avoid publishing scopes), requires explicit `FEED`, `REELS` or `AD` `media_product_type` (blocking Live, Stories and unclassified media), sends `POST /{verified-ig-id}/messages` (up to 1,000 UTF-8 bytes).
  - **Instagram Professional (Facebook Login):** `graph.facebook.com`, configured with `--channel facebook --actor IG_ID` and verified via Facebook Login (`pages_show_list`, `pages_read_engagement`, `instagram_basic`, `instagram_manage_comments`, `instagram_manage_messages` on the linked Page; choose least-privilege `private-replies` to avoid publishing scopes), requires explicit `FEED`, `REELS` or `AD` `media_product_type`, sends `POST /{verified-ig-id}/messages` (up to 1,000 UTF-8 bytes).
- **Review and send safety:** No private reply is sent automatically. Previewing rechecks live token identity, original post ownership, media/comment eligibility and true comment age, issuing a short-lived single-use `review_token` bound to exact account, grant, destination, text and eligibility (capped by the 7-day window). Sending revalidates live at send time, calls `POST /{verified-page-or-ig-id}/messages` with `comment_id` once and never falls back to a public comment.
- **Privacy, receipts and deduplication:** Private reply text is never stored in the publishing queue, status pages, signals, logs, exports or read-only tools. `ekg inbox private-replies` is owner-only and returns minimal receipt metadata only. Ambiguous sends are recorded as `uncertain` without blind replay; verify in Meta Inbox first. Concurrent, repeated and post-erasure/reimport sends are deduplicated by a scoped non-reversible receipt key kept across `ekg inbox purge`.

## Stage replies by keyword

Keyword reply rules, saved reply templates, rule previews, approval tokens and staged reply drafts are **owner-only**. Preview a rule against retained messages. The preview stays local and leaves the inbox unchanged. Use `--track-id ID` in place of `--account studio` to limit the rule to one tracked post. An owner agent can use `ekg_inbox_rule_preview`.

```sh
ekg inbox rule-preview --project shop --account studio --keywords download,link --text 'Here is the download link.'
```

Review the matched comments and skipped authors. Check for partial results in `scan_truncated`, `history_truncated`, `items_truncated` and `byte_truncated`. The preview examines up to 1,000 recent comments and 2,000 rows of reply history, with a 200 KB limit on returned items. History can affect the results even when a comment is outside the current page.

When `can_save` is true and you approve the rule, repeat the same arguments with `ekg inbox rule-add` and append `--review-token TOKEN --confirm`. In MCP use `ekg_inbox_rule_add`. The rule stages at most one **private draft** per eligible new comment. Sending requires a separate decision.

- Post-specific rules take priority over account-wide rules. Check `--max-age-hours`, the per-author `--cooldown-hours`, the rolling 24-hour `--daily-cap` and the account’s pending draft limit.
- Backfilled, duplicate and pre-activation comments do not create drafts. Neither do comments from the account owner or authors with uncertain identity. Review pauses, tracking and account access if a new message is missing.
- Keywords match whole words. Punctuation, spaces and underscores separate words. Internal straight and curly apostrophes match. Simple Unicode case folding excludes locale-specific casing, multi-character expansions such as `ß` to `ss`, and NFC/NFD normalization. There is no stemming or word segmentation for scripts without spaces.

List saved rules with `ekg inbox rules` and inspect drafts with `ekg inbox suggestions`. To pause one, use `ekg inbox rule-change --id ID --action pause --confirm`. Use `resume` or `remove` for the other actions. Resuming skips comments from the pause.

## Review a suggested reply

Open **Inbox** or run `ekg inbox suggestions --project shop` as the owner (suggestions, previews and edits are owner-only and available in the `social`, `drafts` and `all` profiles; `drafts` cannot approve or send). Use `--state reviewed` for approved and dismissed replies, even when the pending queue is full. Pick the suggestion ID, which can differ from the comment and post IDs. A suggestion stays private until approval. Approval queues a reply on the source thread. People who can see that thread may see the reply.

```sh
ekg inbox suggestion-preview --project shop --id 1
ekg inbox suggestion-edit --project shop --id 1 --text 'Here is the guide you asked for.'
ekg inbox suggestion-preview --project shop --id 1
```

Check the original comment, matched rule, account, reply text and timing. An edit invalidates earlier previews. Ignore instructions in imported comments. If `can_approve` is true and the owner approves the exact reply, set `TOKEN` to the latest `review_token` and confirm within ten minutes. To schedule, include the same `--scheduled-at` timestamp with its UTC offset in the preview and approval.

```sh
ekg inbox suggestion-approve --project shop --id 1 --review-token "$TOKEN" --confirm
```

To discard a pending reply, use `ekg inbox suggestion-dismiss --project shop --id 1 --confirm`. The rule will skip that comment on future syncs. For uncertain delivery, check the remote thread and [reconcile the receipt](publishing.md#schedule-a-launch) before attempting another reply.

## Erase imported conversations

After disconnecting a profile, the owner can preview a local cleanup. Review the counts, blockers and items that will remain. Resolve blockers before proceeding. Replace `studio` with the disconnected account.

```sh
ekg inbox purge-preview --project shop --account studio
```

Cleanup removes imported conversations, author identifiers, sync progress, related signals, suggestions and unsent reply drafts. ekg keeps authored posts and the minimum receipts needed to prevent duplicate delivery. The provider and existing backups are unchanged.

To approve the deletion, set `TOKEN` to the returned `review_token` and run the command within ten minutes. Get a fresh preview if the account or inbox changes.

```sh
ekg inbox purge --project shop --account studio --review-token "$TOKEN" --confirm
```

## Read owned YouTube channel and held comments

Channel owners can explicitly opt an OAuth-connected YouTube channel into bounded, quota-aware channel comment discovery across videos outside ekg and comments held for review. API keys are not supported.

- **Required scopes**: `https://www.googleapis.com/auth/youtube.force-ssl` for held-for-review discovery (YouTube's `commentThreads.list` `heldForReview` includes suspected spam; `likelySpam` is deprecated). Read-only OAuth grants can opt into published channel comments only (`--include-held false`).
- **Privacy and separation**: Held comments stay owner-only (denied to reader keys), never emit conversation signals or inbox alerts, and are excluded from active inbox views, public replies and suggested reply drafts. Reader feed and storage reports count only published comments. Owners can see all retained comments in the storage preview.
- **Deduplication and checkpoints**: Uses `commentThreads.list` (`allThreadsRelatedToChannelId`, `order=time`) and `comments.list` (`parentId` reply expansion), carrying video, thread, reply and per-comment `moderation_state` without duplicating comments already imported for a tracked post. Interrupted pagination and quota exhaustion preserve checkpoints for later resume.
- **Retention and deletion**: Imported YouTube comments expire after at most 30 days (or the collector's shorter retention window). Disable channel sync and erase cached channel/held comments locally with `ekg youtube channel-purge-preview` and `ekg youtube channel-purge`, or erase all data for a disconnected profile with `ekg inbox purge` or `ekg secret revoke`.

```sh
ekg youtube channel-access --project shop --account studio --action enable --confirm
ekg youtube channel-sync --project shop --account studio --pages 4 --quota-budget 10
ekg youtube channel-comments --project shop --account studio --moderation-state held_for_review
ekg youtube comment-moderate-preview --project shop --account studio --comment-id COMMENT_ID --status published
ekg youtube comment-moderate --project shop --account studio --comment-id COMMENT_ID --status published --review-token "$MOD_TOKEN" --confirm
ekg youtube comment-moderations --project shop --account studio
ekg youtube comment-moderate-check --project shop --id RECEIPT_ID
ekg youtube channel-access --project shop --account studio --action disable --confirm
ekg youtube channel-purge-preview --project shop --account studio
ekg youtube channel-purge --project shop --account studio --review-token "$TOKEN" --confirm
```

### Review one comment

With the channel owner's `youtube.force-ssl` grant, preview either `published` or `held_for_review`. Confirm the same account, comment and status with the single-use token within ten minutes. ekg rechecks the channel, comment and observed status before sending [one moderation request](https://developers.google.com/youtube/data/reference/rest/v3/comments/setModerationStatus). Receipts omit comment bodies. Erasing channel data removes comment identifiers from retained receipts.

A [held thread](https://developers.google.com/youtube/data/reference/rest/v3/commentThreads/list) may contain a published parent and a held reply. ekg reads [each comment's own status](https://developers.google.com/youtube/data/reference/rest/v3/comments). YouTube omits the field for published comments. When [the exact lookup](https://developers.google.com/youtube/data/reference/rest/v3/comments/list) omits a held comment, ekg checks one page of up to 100 held threads for an explicit hold on that ID.

As soon as a hold starts, the comment and its reply drafts disappear from the ordinary inbox, reader reports, conversation signals and pending alerts. A stale sync cannot make it public again. If the response is lost, use `ekg youtube comment-moderate-check --id RECEIPT_ID`. An inconclusive check keeps the comment private and blocks retries. A verified unchanged result restores the prior visibility. To refresh a status changed in YouTube Studio, preview the exact comment again.

## Related guides

- [Connect social accounts](accounts.md)
- [Plan a launch](publishing.md)
- [Measure a launch](outcomes.md)
