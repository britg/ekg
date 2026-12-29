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
- `PAIRING_KEY` is a fresh base64-encoded 32-byte key. Generate with `openssl rand -base64 32` and store privately. Rotating it invalidates pending codes.
- Each of `YOUTUBE`, `INSTAGRAM`, `TIKTOK` and `X` takes the suffixes `_CLIENT_ID`, `_CLIENT_SECRET`, `_ENABLED` and `_PUBLISH`. Use TikTok's client key for its ID. Set flags to `true` only for approved access. Publishing requires both flags. Keep client secrets out of collector builds and static assets.

### Trust boundary

The owner enters an eight-character code from Accounts in the browser. The service binds the browser using a short-lived cookie and checks the OAuth state on return. The collector proves possession of the original verifier before a single-use code exchange. A failed exchange requires starting over. Attempts expire after ten minutes. Expired rows are cleaned up every minute.

The service processes tokens during exchange and renewal. It stores verification hashes and encrypted pending codes in Convex, never access tokens or refresh tokens. Only operate a service you trust. Avoid request body and callback query logging. Review infrastructure log retention and configure traffic limits before broad rollout. Confirm the identity on the collector before saving. Disconnect locally and revoke provider access when finished.
