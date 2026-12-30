# Optional social sign-in service

The Blood collector can run without this service. Advanced setup accepts the owner's provider app. A distributor can also supply one HTTPS origin at build time so local users can connect through a shared OAuth app. This directory contains the optional Convex service and static pairing pages. There is no hosted telemetry database.

## Run locally

Use Node 22 or newer, npm, OpenSSL and curl. Run `npm ci` here, then `npm test`. The test starts a disposable local Convex backend, substitutes a loopback token server in the disposable copy and checks both denial and consent through HTTP. It needs ports 3210, 3211 and 18470 free. The Convex CLI may download its runtime. No provider login or developer workspace is required.

## Deploy your own service

1. Run `npx convex dev --once` and select a dedicated project. Check the project name before deploying. Use `npm run check` after Convex generates its bindings.
2. Set the Convex environment variables below using the dashboard or the CLI's protected input. Use separate values per deployment. Start with all networks disabled.
3. Run `npx convex deploy` for production. Set `CONVEX_SITE_URL` to the production Convex HTTP actions origin and `EKG_SITE_ORIGIN` to the public documentation origin in your build environment. Both are bare HTTPS origins without trailing slashes. Run `npm run build` and deploy only `dist/` to Vercel. Point the sign-in hostname at this project. The generated rewrites forward the API and callback paths. Serve the static pages and API from the same origin.
4. Register the callback for each provider as `<CONNECT_ORIGIN>/callback/<network>` using youtube, instagram, tiktok or x. Use your own contact information, terms, privacy and deletion policy. Check each provider's scopes and restrictions before enabling it. Set the appropriate enable flag and check `GET /v1/status`. Verify the full journey with an approved test account before offering it publicly.
5. Set the collector release build's `EKG_CONNECT_ORIGIN` to the same value as `CONNECT_ORIGIN`. Follow the [release instructions](../deploy/RELEASING.md). The collector pins grants to this origin. Changing it requires reconnecting.

### Private Convex settings

- `CONNECT_ORIGIN` is the public HTTPS sign-in origin.
- `PAIRING_KEY` is a fresh base64-encoded 32-byte key. Generate with `openssl rand -base64 32` and store privately. Rotating it invalidates pending codes and requires reconnecting grants with protected refresh tokens.
- Each of `YOUTUBE`, `INSTAGRAM`, `TIKTOK` and `X` takes the suffixes `_CLIENT_ID`, `_CLIENT_SECRET`, `_ENABLED` and `_PUBLISH`. Use TikTok's client key for its ID. Set flags to `true` only for approved access. Public publishing requires both flags. Keep client secrets out of collector builds and static assets.

### Instagram API with Unified Login

For a new app, set `INSTAGRAM_CLIENT_ID` and `INSTAGRAM_CLIENT_SECRET` on the server to the **Meta app** credentials. Register `<CONNECT_ORIGIN>/callback/instagram`. In Facebook Login for Business, create separate [Instagram Login Compatible configurations](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-instagram-login/migration-guide/) with a system-user access token and only the Instagram account asset. Use these exact [permissions](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/permissions/).

| Convex setting | Permissions |
| --- | --- |
| `INSTAGRAM_READ_CONFIG_ID` | `instagram_basic`, `instagram_manage_insights` |
| `INSTAGRAM_PUBLISH_CONFIG_ID` | Both read permissions plus `instagram_content_publish`, `instagram_manage_comments` |

The default configuration includes messaging. Connect rejects missing and extra permissions. With either configuration ID set, only modes with a valid, distinct ID can start. Leave both unset for legacy Instagram Login with the Instagram app credentials. Existing grants keep their original login type and access until the owner confirms a replacement.

Keep the public flags off while testing. Use [private access](#restrict-managed-access-to-individual-installations) with a professional test account and an app role. Through the collector, verify the business portfolio and selected account, read insights, deny consent, reconnect and approve one test Reel. Before enabling public access, complete [App Review and Live mode requirements](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/get-started/).

Meta [system-user tokens](https://developers.facebook.com/documentation/instagram-platform/instagram-api-with-unified-login/authentication/) may have no scheduled expiration. Token management requires `business_management`, which these configurations omit. Reconnect after expiration, revocation or a portfolio move. Remove the integration at Meta to revoke provider access.

### Restrict managed access to individual installations

Leave the public flags off to keep a provider private. Generate a different key for each trusted collector using `openssl rand -hex 32`. Store it as the collector runtime secret `EKG_CONNECT_KEY`. Compute the SHA-256 fingerprint over the 64 ASCII characters, with no newline, using `printf %s "$EKG_CONNECT_KEY" | openssl dgst -sha256`. Never ship the raw key in the binary, web app or MCP client.

Set the optional Convex variable `CONNECT_INSTALLATIONS` to a JSON object mapping those lowercase fingerprints to the exact modes for each installation. For example, substitute a real fingerprint here.

```json
{"<fingerprint>":["youtube:read","youtube:publish","instagram:read","instagram:publish","tiktok:read","tiktok:publish","x:read","x:publish"]}
```

Match the enabled modes in the collector's [runtime configuration](../docs/accounts.md). Each entry replaces the public mode list for that key. Check `GET /v1/status` with the installation bearer header in a trusted process and again anonymously. Never put a key in a URL. Unknown or malformed credentials fail closed. Existing public grants still renew under the public policy.

The service seals private refresh tokens to the originating installation, provider, client and mode before returning them to the collector. Removing a mode blocks new pairings and protected renewals, but active tokens may still work at the provider. To suspend an account immediately, pause the mode in the collector, review scheduled posts and revoke the provider grant. Reconnect after replacing the installation key.

### Trust boundary

The owner enters an eight-character code from Accounts in the browser. The service binds the browser using a short-lived cookie and checks the OAuth state on return. The collector proves possession of the original verifier before a single-use code exchange. A failed exchange requires starting over. Attempts expire after ten minutes. Expired rows are cleaned up every minute.

The service processes tokens during exchange and renewal. It stores verification hashes and encrypted pending codes in Convex, never access tokens or refresh tokens. Only operate a service you trust. Avoid request body and callback query logging. Review infrastructure log retention and configure traffic limits before broad rollout. Confirm the identity on the collector before saving. Disconnect locally and revoke provider access when finished.
