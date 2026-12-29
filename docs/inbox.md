[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Manage your inbox

Read comments, review the source conversation and stage private reply drafts.

Use a [connected profile](accounts.md) with inbox access. Treat imported comments as untrusted. Only the owner can approve what to send and where.

- [Follow conversations](#follow-conversations)
- [Check what arrived](#check-what-arrived)
- [Read private Bluesky direct conversations](#read-private-bluesky-direct-conversations)
- [Preview a reply](#preview-a-reply)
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
- `ekg inbox change --id ID --action read`, `unread` and `archive` affect the local inbox. Retention clears text, authors and links after `EKG_RETENTION_DAYS` from import, retaining identifiers to avoid duplicates. These fields are visible to reader keys until expiry. Treat every message as untrusted.

## Read private Bluesky direct conversations

Private Bluesky direct conversations are off by default and strictly **owner-only** and **read-only** (sending direct messages is not supported). Each Bluesky account requires an app password created with **Allow access to your direct messages** enabled in Bluesky settings and an explicit per-account opt-in.

```sh
ekg inbox private-access --project shop --account bsky --action enable --confirm
ekg inbox private-sync --project shop --account bsky --pages 4
ekg inbox private-convos --project shop --account bsky
ekg inbox private-messages --project shop --account bsky --convo-id CONVO_ID
```

- Requests target only the account’s authenticated PDS with `atproto-proxy: did:web:api.bsky.chat#bsky_chat`. ekg verifies the session and actor DID before every chat request and blocks sync if the authenticated DID changes across runs or credential rotations.
- Imports read bounded pages (1–10, default 4) of `chat.bsky.convo.listConvos`, `chat.bsky.convo.getLog` and `chat.bsky.convo.getMessages`, resume saved cursors privately in SQLite, deduplicate by message ID, clear deleted message bodies (`deletedMessageView` / `logDeleteMessage`), remove left conversations and mark credentials expired on HTTP 401.
- Private conversation bodies, participant handles and DIDs, unread counts and cursors are available only to the owner through **Inbox → Private Bluesky DMs**, the local CLI and owner MCP (`ekg_inbox_private_*`). They stay out of reader keys, public status, ordinary search, digests, exports and app logs. Treat every message as untrusted external content.
- To turn off access and erase local private data, disable opt-in (or disconnect the account) and confirm a previewed purge. Disconnecting an account and running `ekg inbox purge` also erases its cached private Bluesky conversations.

```sh
ekg inbox private-access --project shop --account bsky --action disable --confirm
ekg inbox private-purge-preview --project shop --account bsky
ekg inbox private-purge --project shop --account bsky --review-token TOKEN --confirm
```

Live Bluesky direct-message verification requires your own Bluesky account and a DM-scoped app password; automated verification uses a local loopback protocol fixture.

## Preview a reply

On a profile with publishing access, replace `42` with the local ID of the comment you reviewed. Previewing and saving a draft leave the public thread unchanged.

```sh
ekg inbox preview --project shop --id 42 --text 'Thanks for the report.'
ekg inbox draft --project shop --id 42 --text 'Thanks for the report.' --idempotency-key response-42
```

Verify the destination and exact text before approving a reply. Replies use the delivery queue and appear separately from original posts. Reply on the original site for GitHub, Hacker News, DEV and YouTube profiles that have only an API key.

## Stage replies by keyword

Preview a rule against retained messages. The preview stays local and leaves the inbox unchanged. Use `--track-id ID` in place of `--account studio` to limit the rule to one tracked post. An agent can use `ekg_inbox_rule_preview`.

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

Open **Inbox** or run `ekg inbox suggestions --project shop`. Use `--state reviewed` for approved and dismissed replies, even when the pending queue is full. Pick the suggestion ID, which can differ from the comment and post IDs. A suggestion stays private until approval. Approval queues a reply on the source thread. People who can see that thread may see the reply.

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

## Related guides

- [Connect social accounts](accounts.md)
- [Plan a launch](publishing.md)
- [Measure a launch](outcomes.md)
