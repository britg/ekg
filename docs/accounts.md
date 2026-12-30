[ekg](../README.md) / [Guides](../README.md#find-a-workflow)

# Connect social accounts

Watch a public profile, authorize publishing, renew credentials or disconnect an account.

- [Sign in with a social network](#sign-in-with-a-social-network)
- [Watch an audience](#watch-an-audience)
- [Connect in the browser](#connect-in-the-browser)
- [Review Reddit posts](#review-reddit-posts)
- [Read Google Business Profile reviews](#read-google-business-profile-reviews)
- [Existing OAuth credentials](#existing-oauth-credentials)
- [Disconnect Google and remove imported data](#disconnect-google-and-remove-imported-data)

## Sign in with a social network

Open **Accounts** on your collector as the owner. Choose **YouTube Shorts**, **Instagram Reels** (Business or Creator), **TikTok** or **X**. By default, building from source leaves managed sign-in disabled. Selecting a network opens **Advanced** with that network selected. [Register a profile and configure your own app](#connect-in-the-browser) or choose Upload-Post.

A distributor can configure a trusted HTTPS sign-in service at build time with `EKG_CONNECT_ORIGIN`. The collector shows that address before you continue. The collector ignores runtime changes to that address. If the service changes between builds, start a new sign-in. The collector won’t send a pending verifier or an existing refresh token to a different service.

Accounts shows the managed access offered for each network. You can start without a developer app, handle or channel ID. The provider may still require app approval or tester access, including for read-only YouTube. If sign-in is unavailable, no account is added. Choose **Advanced** for manual profiles, your own developer app or Upload-Post.

1. Choose **Read only** for analytics when available. Continue with **Read and publish** only if you need it. For YouTube, review the collector privacy terms.
2. Select **Continue**. Keep the collector tab open. Open the sign-in link in a new tab, check that the address matches the service shown on the collector, type the eight-character code there and authorize the selected account. The request expires after ten minutes. Never paste the code or sign-in link into chat.
3. Return to the collector and select **Check connection**. If sign-in is still pending, finish in the other tab and check again. **Cancel** ends the local request.
4. Check the name, provider ID and access level. **Confirm connection** saves the verified identity under a generated local account name and sets hourly sync. **Discard** leaves your accounts unchanged. The review expires after ten minutes.

Use **Reconnect** on an existing profile to add publishing access or renew consent. Choose the original identity. Review any queued posts before confirming. New YouTube profiles include YouTube Analytics. TikTok publishing uses Direct Post with creator review. Connecting alone sends no posts.

For a local handoff, run the following command or call `ekg_oauth_setup` with `project` and `network` (`youtube`, `instagram`, `tiktok` or `x`). To reconnect, pass the existing `account` from `ekg_accounts_list` in place of `network`. Give the owner the returned `connect_url`. The managed guide lists the access this collector offers. Developer settings remain in **Advanced**. Profiles with a saved developer client keep their own setup instructions.

```sh
ekg oauth --project shop --network youtube
```

Opening Accounts or generating a handoff makes no request to the connection service. When you continue, the collector sends the network, access choice, pairing challenges and a digest binding the request to your local project and profile. The service handles the provider token exchange. The collector claims the result over HTTPS with its private verifier and checks the identity directly with the network. The verifier and staged credentials use owner-only files. After confirmation, the collector renews YouTube, TikTok and X access by sending the refresh token to the same service that issued the grant. Legacy Instagram Login renews directly with Meta. Manual app connections keep using the provider directly. To withdraw authorization, revoke the app at the provider.

With [Instagram Unified Login](../connect/README.md#instagram-api-with-unified-login), choose the business portfolio and share only the professional account you need. If several accounts qualify, select one in the collector. Check the handle, numeric ID, portfolio and permissions before saving. Read access covers the profile, media and insights. Opting into publishing also grants comment management. To change accounts, add a new profile. If access expires, is revoked or the account moves to another portfolio, reconnect the original account. The collector has no permission to renew this business token automatically.

### Google blocks YouTube access during testing

When Google says the app is limited to developer-approved testers, the YouTube sign-in app is still in Testing. Even read-only analytics needs approval. Choose the Google account that manages the channel. For a Brand Account, use a manager’s Google email.

- **Managed sign-in** — Ask the operator of the sign-in service shown on the connection screen to add that email as a test user.
- **Your own app** — Select the project that owns your YouTube OAuth client in [Google Auth Platform → Audience](https://console.cloud.google.com/auth/audience). Choose **Test users → Add users**, enter the email and save.

Start again from **Social accounts → YouTube Shorts**. If the profile is already saved, choose **Reconnect**. [Google’s testing rules](https://support.google.com/cloud/answer/15549945?hl=en) expire the YouTube authorization after seven days. Adding a tester does not publish the app.

### Limit managed sign-in on a collector

Operators can [restrict managed sign-in to specific installations](../connect/README.md#restrict-managed-access-to-individual-installations). Keep the optional `EKG_CONNECT_KEY` in the collector's private runtime environment. It is separate from MCP and telemetry keys. The sign-in service enforces its own permissions independently of the options shown here.

Set `EKG_CONNECT_MODES` in the collector environment and restart it. Use the same setting for local CLI and MCP handoffs. For example, this offers read-only YouTube and both Instagram choices.

```sh
export EKG_CONNECT_MODES='youtube:read instagram:read instagram:publish'
```

- Leave it unset to keep the distributor’s choices. Distributors can [set defaults at build time](../deploy/RELEASING.md#configure-release-builds). A build without a sign-in service always uses Advanced. An override cannot grant permissions that the service has disabled.
- Use space-separated, lowercase `network:mode` pairs. Networks are `youtube`, `instagram`, `tiktok` and `x`. Each `read` or `publish` choice needs its own entry. A lone `publish` entry offers **Read and publish** only.
- Set `none` to turn off new managed sign-ins. An empty value or any invalid entry, including `none` mixed with other entries, disables the entire list.

By default, the list applies only when starting a managed sign-in or reconnecting. Pending requests and stored grants keep working.

To enforce the list on existing grants as well, set both variables for the collector, CLI and MCP processes. Restart them with the same settings, including on a new host **before using a restored backup**. The backup contains credentials, but the process environment determines the policy.

```sh
export EKG_CONNECT_MODES='youtube:read instagram:publish'
export EKG_ENFORCE_CONNECT_MODES=1
```

- Each managed grant needs its exact mode. In this example a YouTube **Read and publish** grant pauses even for reads. Sign in again with read-only access to use that profile. A build without a sign-in service has no managed modes to allow.
- Disallowed requests cannot be claimed or saved. Cancel them or start again with an allowed mode. Accounts reports `token_state: "paused"` and `freshness.pause_reason: "connect_modes"`. Reads, sync, renewal and publishing stop for that grant. Stored credentials, local history and queued posts remain in place.
- Review queued posts before allowing the mode again, replacing the credential or setting `EKG_ENFORCE_CONNECT_MODES=0`. Overdue posts can run immediately. Use a separate queue pause to keep them on hold.
- You can disconnect and remove the local credential while paused. For Google, use the reviewed `ekg secret revoke ACCOUNT --local-only` flow and revoke access separately in your Google account. The collector will not send the paused token to Google.

Direct tokens, host-configured accounts and OAuth grants from your own app remain independent of this policy.

## Watch an audience

No credentials are needed to read a public GitHub repository, Bluesky handle or Hacker News search. Measurements are snapshots. The first sample establishes a baseline.

```sh
ekg accounts add --project shop --account repo --network github --actor octocat/Hello-World
ekg accounts sync --project shop --account repo
ekg social --project shop --range 24h
```

Check `ekg integrations` for private networks. Register the account first. Pipe credentials from a secret manager into `ekg secret set ACCOUNT --stdin` on the collector host. They are stored in owner-only files and omitted from the database and tool responses. For opt-in owner-only Bluesky direct conversations, create a Bluesky app password with **Allow access to your direct messages** enabled and see [Manage your inbox](inbox.md#read-private-bluesky-direct-conversations). Use `ekg accounts remove --account ACCOUNT` to disconnect and `ekg secret remove ACCOUNT` to erase the local credential.

## Connect in the browser

To use your own app, register a profile under **Accounts → Advanced**. For a profile with `can_login`, open **Sign in** and expand **Advanced** if shown. You can also use `ekg_oauth_setup` with the existing account name. For example, replace the instance, start the collector and run these commands in a separate terminal.

```sh
ekg accounts add --project shop --account studio --network mastodon --base https://mastodon.social
ekg oauth --project shop --account studio
```

Open `connect_url` as the owner. Check the requested permissions. Start with read-only access. Enable publishing only if requested. Finish authorization in the same browser. Verify the returned handle and provider ID, then confirm or discard. Check `ekg accounts --project shop` and try `ekg accounts sync --project shop --account studio`. Reconnecting a profile retains its scheduled posts. Review the queue before granting write access.

- Mastodon registers ekg when you start. Use an instance that supports [authorization code with PKCE](https://docs.joinmastodon.org/spec/oauth/).
- For [X](https://docs.x.com/fundamentals/authentication/oauth-2-0/user-access-token) and [YouTube](https://developers.google.com/identity/protocols/oauth2/native-app), register the exact `redirect_uri` shown by ekg. Pipe the client JSON into `ekg secret set ACCOUNT --kind client --stdin` on your collector. Include `client_id` and `client_secret`, or just the ID for public X clients. Google’s downloaded Desktop or Web client JSON also works. Enable YouTube Data API v3 and use a channel ID or @handle as the profile actor. Use a desktop client for loopback or a web client for HTTPS.
- [Google Search Console](analytics.md#follow-search-visits-to-goals-and-errors) verifies one exact property with read-only access.
- For a [LinkedIn member](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow), enable Sign In with LinkedIn using OpenID Connect. Add Share on LinkedIn for publishing. Set up an HTTPS callback with the client ID and secret. [Approved native clients](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow-native) can use the loopback callback with the client ID alone. The read-only choice verifies identity. Organization reporting needs a separate profile with an organization URN and its own grant.
- For a [Facebook Page](https://developers.facebook.com/docs/pages-api/getting-started/), use `ekg accounts add --account updates --network facebook --actor 123456789` with the exact numeric Page ID. Set `EKG_ORIGIN` to the HTTPS origin. Register the callback shown by `ekg oauth --account updates`, then store the Meta App ID and App Secret as `client_id` and `client_secret`. Sign in as a Page manager. Start with `pages_show_list`, `pages_read_engagement` and `read_insights` (for [Page post lifetime views and unique viewers](outcomes.md#facebook-page-post-insights); requires the Page `ANALYZE` or `MANAGE` task and Meta App Review in live mode—declining or lacking `read_insights` keeps basic reactions, comments and shares working). Publishing adds `pages_manage_posts`. Choose a mode that includes comments for inbox reads (`pages_read_user_content`) or first comments and replies (also `pages_manage_engagement`), or choose least-privilege `private-replies` (adds `pages_read_user_content` and `pages_messaging` with the `MESSAGING` task without post publishing or `read_insights`) or `publish-private-replies`. Access depends on Page tasks and app approval. Check the Page name and ID before saving. ekg verifies granted permissions on the ephemeral user token, discards both user tokens and keeps the [long-lived Page token](https://developers.facebook.com/docs/facebook-login/guides/access-tokens/get-long-lived/) with its verified permission evidence on the collector. Reconnect if access changes. Manual Page tokens still work for publishing and reads through `ekg secret set updates --stdin`, but unverified manual tokens cannot send private replies.
- For [Threads](https://developers.facebook.com/docs/threads/get-started/get-access-tokens-and-permissions) or [Instagram professional accounts](https://developers.facebook.com/docs/instagram-platform/instagram-api-with-instagram-login/business-login), register the exact HTTPS callback. Pipe that product’s app ID and secret as `client_id` and `client_secret` with `--kind client`. Check the requested permissions, app mode and review requirements. For Threads publishing capacity, run `ekg creator-options --project shop --account ACCOUNT` (or click **Publishing quota** in **Accounts**) as the owner; ekg verifies `/me` against the numeric profile ID and reads separate post and reply counters and the provider window from `/{threads-user-id}/threads_publishing_limit` without inventing a reset time or reusing evidence across accounts, hosts or credentials. When estimating demand, ekg reserves one post per queued native repost. The provider reports actual use at the next refresh. For Instagram Login, choose least-privilege `private-replies` (`instagram_business_basic`, `instagram_business_manage_comments`, `instagram_business_manage_messages`) or `publish-private-replies`; ekg persists private-reply eligibility only after affirmative granted permissions and keeps it through token renewals. For Instagram via Facebook Login, configure `--network instagram --channel facebook --actor IG_ID` with the exact numeric professional IG ID and sign in with your Meta App via `ekg oauth`; choose `private-replies` (`pages_show_list`, `pages_read_engagement`, `instagram_basic`, `instagram_manage_comments`, `instagram_manage_messages`) or `publish-private-replies` to verify and store the linked Page token bound to that IG ID. Replacing credentials clears prior private-reply proof, and unverified manual tokens remain ineligible for private replies.
- For LinkedIn members, Threads and Instagram Login, leave `--actor` unset to verify the destination in your browser. For example, run `ekg accounts add --project shop --account author --network linkedin` and `ekg oauth --project shop --account author`. The first confirmed provider ID stays bound to the profile even after you erase a credential. Choose a fresh account name for a different identity.
- For [TikTok Login Kit](https://developers.tiktok.com/doc/login-kit-web/), supply `client_key` and `client_secret` through private client registration. Use a desktop client for loopback or a web client for HTTPS. Choose `--channel inbox --sync-minutes 0` for a handoff to the creator, or `--channel direct` for a separate Direct Post profile. Enable the required publishing product. Request profile stats and video reads only when needed.
- For [Pinterest](https://developers.pinterest.com/docs/getting-started/set-up-authentication-and-authorization/), register an app with the exact HTTPS or loopback callback. Use `client_id` and `client_secret`. For a sandbox client use `--version sandbox` at profile creation. After authorization run `ekg pinterest boards --project shop --account pins`. Check the public board and bind its ID using `ekg pinterest bind --project shop --account pins --board-id ID --confirm`. The board stays bound to this profile. Create a separate profile to publish elsewhere.
- [Reddit](#review-reddit-posts) requires your own approved OAuth client. Each profile publishes to one community, with an explicit review for every submission.
- For [Google Business Profile](https://developers.google.com/my-business/content/policies), use your own approved Google Cloud project for owner-only personal automation (never an indirect third-party proxy). Enable the Account Management, Business Information, Verifications and Google My Business v4 APIs (Local Posts and Reviews) and sign in with `business.manage`; the OAuth subject stays bound to the authenticated personal account even when binding or reconnecting to a location group. Run `ekg google-business locations --project shop --account gbp` to inspect authorized locations, location-level owner standing (`locations.admins.list`), Voice of Merchant eligibility and limitations, then permanently bind one eligible location with `ekg google-business bind --project shop --account gbp --location-account accounts/ID --location locations/ID --confirm`. Read reviews on demand for that bound verified location with [owner-only `ekg google-business reviews`](#read-google-business-profile-reviews). Preview each `STANDARD` update (up to 1,500 characters, optional HTTPS call-to-action or `CALL`, optional single HTTPS photo) with `ekg post preview` and pass its exact `review_token` whenever queueing, publishing, rescheduling or retrying. Live provider verification is tracked separately under #112.
- For a remote collector, set `EKG_ORIGIN` to its HTTPS origin and preserve the Host header at the reverse proxy. Keep callback query strings out of access logs. The default loopback link works in a browser on the collector machine.
- The browser request and review each expire after ten minutes. Discarding an authorization leaves the old credential in place locally. Revoke unwanted grants at the provider. `ekg secret remove ACCOUNT --kind client` removes the client registration from this collector. The active access credential is separate.

## Review Reddit posts

Reddit starts disabled. Only enable it for a client approved under Reddit’s [Responsible Builder Policy](https://support.reddithelp.com/hc/en-us/articles/42728983564564-Responsible-Builder-Policy). Use the account owner’s consent for each submission. No scraping, automated engagement or mass posting.

1. Run `ekg accounts add --project shop --account rd --network reddit --version approved`. Register the exact HTTPS or loopback callback. Pipe a private JSON object with `client_id`, `client_secret` and `"approved_client": true` to `ekg secret set rd --kind client --stdin` on the collector.
2. Run `ekg oauth --project shop --account rd`. Verify the username before connecting. Reads need `identity mysubreddits read`. Publishing adds `submit flair`. Browser approval permanently pins the Reddit user ID. Optional `--actor` accepts a username, `u/username` or `t2_` followed by the account ID. A bare value always means a username.
3. Choose a community and read its rules, requirements and flair choices. Replace `NAME` with the community you checked.

```sh
ekg reddit communities --project shop --account rd
ekg reddit community --project shop --account rd --subreddit NAME
ekg reddit bind --project shop --account rd --subreddit NAME --confirm
```

Save a private draft, then review it with its returned ID. For a link post, replace `--text` and its value with `--link` and an HTTPS URL.

```sh
ekg post draft --project shop --to rd --title 'Release notes' --text 'What we shipped this week'
ekg post reddit-review --project shop --id ID
```

For a future delivery, pass the same `--scheduled-at` timestamp with an explicit UTC offset to both review and submit. Check the account, community, rules, title, content, flair and timing with the owner. If any of these change before approval, repeat the review. Only after approval, run `ekg post reddit-submit --project shop --id ID --review-token TOKEN --confirm` within ten minutes. If delivery is `uncertain`, inspect Reddit for the receipt before considering another submission. Live verification in an approved private community is pending in #111.

## Read Google Business Profile reviews

Reading reviews for one bound, verified Google Business Profile location is strictly **owner-only**, **explicit**, and **on demand** via Google’s [`accounts.locations.reviews.list`](https://developers.google.com/my-business/reference/rest/v4/accounts.locations.reviews/list) API under [Google Business Profile API policies](https://developers.google.com/my-business/content/policies).

1. **Required Google Cloud access:** Use your own Google Cloud project with approved Google Business Profile Basic API access (quota starts at 0 until Google approves access) for personal owner-only automation—never an indirect third-party proxy. Enable **My Business Account Management API**, **My Business Business Information API**, **My Business Verifications API** and **Google My Business API v4**, and authorize OAuth scope `https://www.googleapis.com/auth/business.manage` (read-only local mode in ekg still allows reading reviews while blocking local post publishing).
2. **Location verification & credential binding:** Bind one verified location per profile using `ekg google-business locations` and `ekg google-business bind` (or set `actor` to `accounts/ID` and `channel` to `locations/ID` in host configuration). On every reviews request, ekg re-verifies the authenticated personal owner account, the exact bound account and location, location-level `PRIMARY_OWNER` or `OWNER` standing via `locations.admins.list`, and both `hasVoiceOfMerchant=true` and `hasBusinessAuthority=true` via `VoiceOfMerchantState`.
   - **Managed profiles** require a verified individual Google Business Profile owner before the first review read. Browser sign-in (`ekg oauth`) pins the caller’s `PERSONAL` account as `subject_id` and checks ownership of any preconfigured account and location. If you supplied `--actor`, `--channel` and a manual OAuth grant, run `ekg google-business bind` with the same IDs to verify and pin the owner. Binding, review reads and delivery also check Voice of Merchant. The owner stays pinned across group and organization bindings, token rotation, secret removal and reconnection.
   - **Host-configured profiles** (`EKG_ACCOUNTS` or `EKG_ACCOUNTS_FILE` with `token` or `token_env`) use a fixed account and location with a bearer token that ekg cannot refresh. They work without `bind`. For a read-only `LOCATION_GROUP` or `ORGANIZATION` with no owner pinned by a prior delivery, ekg verifies the current caller’s ownership on each read. Use a managed OAuth profile for permanent owner pinning and automatic refresh.
   - **Upgrading a previously unpinned managed profile:** If you created a managed `google-business` profile with `--actor` and `--channel` and stored credentials via `ekg secret set` (including profiles where an earlier matching `ekg google-business bind` was a no-op), upgrade it before reading reviews:
     1. Run `ekg accounts --project shop` and check whether the managed `google-business` profile has `actor` and `location` set with an empty `subject_id`.
     2. Confirm the stored credential belongs to the intended individual owner, then verify and pin that owner with the profile's exact IDs (or reconnect in the browser as that owner with `ekg oauth --project shop --account gbp`):
        ```sh
        ekg google-business bind --project shop --account gbp --location-account accounts/ID --location locations/ID --confirm
        ```
     3. Re-run `ekg accounts --project shop` to confirm `subject_id` is now set to the individual `accounts/PERSONAL_ID`, then read reviews with `ekg google-business reviews --project shop --account gbp`.
     4. Already-pinned managed profiles, fixed host-configured profiles and automated local update jobs require no manual change. If a renewable credential ever rotates to a different individual—even an eligible co-owner on the same `LOCATION_GROUP` or `ORGANIZATION`—ekg stops with a corrective action before returning reviews or publishing; reconnect as the original owner (`ekg oauth` or `ekg secret set --kind oauth --stdin`) or create a separate profile for the second owner.
   - **Conservative admin evidence check (until #112):** ekg requires `locations.admins.list` to return a non-pending `PRIMARY_OWNER` or `OWNER` entry with an immutable `Admin.account` resource (`accounts/ID`) matching the authenticated personal account (or the owning group account for a `LOCATION_GROUP`/`ORGANIZATION`). Entries that omit `Admin.account` (such as opaque admin IDs or display names alone, including unverified personal/inherited admin payload shapes) fail closed conservatively until live Google responses are verified under #112.
3. **Bounded on-demand reads & token renewal:**

```sh
ekg google-business reviews --project shop --account gbp --limit 20
ekg google-business reviews --project shop --account gbp --limit 20 --order-by 'rating desc' --reply-status unreplied
ekg google-business reviews --project shop --account gbp --limit 20 --order-by 'rating desc' --page-token NEXT_PAGE_TOKEN
```

- Each call fetches one bounded page (`--limit` 1–50, default 20), always sends the effective `orderBy` parameter (`updateTime desc`, `rating desc` or `rating`) so page traversal stays consistent, distinguishes reviews with (`has_reply: true`, `reply_status: "replied"`) or without (`has_reply: false`, `reply_status: "unreplied"`) a current owner reply, and returns `next_page_token` when more pages remain. Keep `--order-by` and `--limit` unchanged when passing `--page-token`.
- **Single refresh on HTTP 401:** For a renewable managed OAuth grant, an HTTP `401` on account, location, admin/verification or review reads triggers at most one forced token refresh, then re-runs all personal identity, account, location, admin and Voice of Merchant checks with the rotated credential before fetching reviews. Transient renewal failures (`429`, `408`, `5xx`, network errors) leave the grant active so the next attempt can recover; only a definitively rejected refresh or repeated `401` deactivates the credential. Non-renewable host credentials deactivate on `401` until updated and resumed with `ekg secret resume ACCOUNT`.
- **No persistence or polling:** Reviewer identities, review bodies, ratings and pagination tokens are never stored in SQLite, logs, telemetry, exports, prompts or reader surfaces. If the provider is unreachable, rate-limited (`429`), denies access (`403`), rejects the token (`401`) or ownership/verification changes, ekg fails closed without displaying stale reviews.
- **Read-only view:** ekg does not send, edit or delete review replies from this view. Live Google Business Profile API approval and test-location verification are tracked separately under #112.

## Existing OAuth credentials

For renewable grants from X, YouTube, Search Console, Google Business Profile, TikTok and eligible LinkedIn applications, pipe one JSON object to `ekg secret set ACCOUNT --kind oauth --stdin`. Include `client_id` (or TikTok's `client_key`), `access_token`, `refresh_token`, and `client_secret` if the client requires it. Provide `expires_in` in seconds at issue time or `expires_at_ms` for an existing token. Set `refresh_expires_at_ms` if known. The collector renews on demand near expiry or once after a 401. Store rotated credentials only on the host. Use the provider's authorization flow to get the first grant.

To restrict a manual grant to reads, add `"read_only": true`. LinkedIn access-only grants require an expiry. Reconnect those before the deadline. For [Threads](https://developers.facebook.com/docs/threads/get-started/long-lived-tokens) and legacy Instagram Login, ekg exchanges short tokens for long-lived ones. With background jobs enabled, ekg attempts renewal around day 45 of a 60-day grant, even with sync off. Check **Accounts** for a retry time after a failed renewal. Keep the collector running. Once access has expired, sign in again.

If authorization fails, inspect `ekg accounts`. A rejected credential pauses automatic requests. Replace it with `ekg secret set`. For host-configured profiles, update the secret in your environment, restart and run `ekg secret resume ACCOUNT`. Check the next sync before retrying any posts.

## Disconnect Google and remove imported data

Open `/privacy` on the collector to review where data goes. Set `EKG_PRIVACY_URL` to your public HTTPS privacy or contact page without credentials, a query or a fragment. The person connecting a Google account reviews the terms and requested access in their browser. Agents must leave that step to the account owner.

**Disable on this collector** in Accounts stops scheduled access and clears cached YouTube Analytics or Search Console reports. It keeps the local grant. To disconnect a managed YouTube or Search Console profile and delete imported data, preview on the collector host.

```sh
ekg secret revoke studio --project shop
# Review the account, impact, shared clients and scope before confirming.
ekg secret revoke studio --project shop --review-token TOKEN --confirm
```

- [Google revocation](https://developers.google.com/identity/protocols/oauth2/web-server#tokenrevoke) can affect **all OAuth clients in the same Google Cloud project** for this Google user. The matching local client list cannot identify every affected app. Use `--local-only` on **both** commands for a local purge without contacting Google. Use this for an API key and manage the key in Google Cloud. Add `--remove-client` on both commands to discard the profile’s local client registration too.
- Resolve outstanding posts and changes and let active digests finish first. A review expires after ten minutes. If the impact or credential changes, preview again. Confirmation first disables the profile, clears imported observations, inbox items, tracked metrics and reports, and pauses dependent rules and digests. It keeps the profile binding, authored material, delivery history and backups. Published content stays on the platform.
- Check `revoked` and `remote` separately from local cleanup. If Google cannot confirm revocation, ekg keeps the profile disabled and retains the credential for a fresh review and retry. If Google reports an invalid token, local cleanup completes. Check [Google Account connections](https://myaccount.google.com/connections) for remaining grants. Host-configured accounts must be managed at their source.
- With jobs running, saved YouTube Analytics reports expire within seven days. Imported YouTube counters, titles and comment text age out after 30 days even on a longer retention setting. Seven days of continuous credential rejection or removal on a managed YouTube profile trigger cleanup of imported channel data. Run the explicit command for immediate removal. See the [YouTube developer policies](https://developers.google.com/youtube/terms/developer-policies) and [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy) before hosting for others.

## Related guides

- [Plan a launch](publishing.md)
- [Manage your inbox](inbox.md)
- [Measure a launch](outcomes.md)
