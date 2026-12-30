import { httpRouter } from "convex/server";
import { httpAction } from "./_generated/server";
import { internal } from "./_generated/api";
import {
  authorize,
  enabled,
  exchange,
  GrantError,
  origin,
  providers,
  type Network,
} from "./providers";
import { challenge, hex, randomId, seal, sha256, unseal } from "./protection";

import { identify, protect, renewal } from "./installations";

const router = httpRouter();
const noStore = {
  "Cache-Control": "private, no-store",
  "Referrer-Policy": "no-referrer",
  "X-Content-Type-Options": "nosniff",
  "X-Robots-Tag": "noindex",
};
const json = (value: object, status = 200) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { ...noStore, "Content-Type": "application/json" },
  });
const failure = (error: string, status = 400) => json({ error }, status);
const redirect = (location: string, cookie?: string) =>
  new Response(null, {
    status: 303,
    headers: {
      ...noStore,
      Location: location,
      ...(cookie ? { "Set-Cookie": cookie } : {}),
    },
  });
const validId = (s: unknown): s is string =>
  typeof s === "string" && /^[0-9a-f]{64}$/.test(s);
const unavailable = () => failure("provider_unavailable", 503);
const cookieName = "__Host-ekg_pair";
const cookie = (value: string) =>
  cookieName +
  "=" +
  value +
  "; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=" +
  (value ? 600 : 0);
const denied = () => redirect(origin + "/failed");
const api = internal.pairing;

router.route({
  path: "/v1/status",
  method: "GET",
  handler: httpAction(async (_, req) => {
    const installation = await identify(req);
    if (installation === null) return failure("invalid_installation", 403);
    return json(
      Object.fromEntries(
        Object.keys(providers).map((p) => [
          p,
          {
            read: enabled(p, "read", installation),
            publish: enabled(p, "publish", installation),
          },
        ]),
      ),
    );
  }),
});

for (const action of ["start", "claim", "refresh"]) {
  router.route({
    path: "/v1/" + action,
    method: "POST",
    handler: httpAction(async (ctx, req) => {
      if (
        req.headers.has("origin") ||
        req.headers.get("content-type")?.split(";")[0] !== "application/json" ||
        Number(req.headers.get("content-length")) > 20000
      )
        return failure("invalid_request");
      const installation = await identify(req);
      if (installation === null) return failure("invalid_installation", 403);
      const raw = await req.text();
      if (raw.length > 20000) return failure("invalid_request");
      let body;
      try {
        body = JSON.parse(raw);
      } catch {
        return failure("invalid_request");
      }
      const { provider, mode, binding, verifier, flow } = body ?? {};
      if (typeof provider !== "string" || !Object.hasOwn(providers, provider))
        return failure("invalid_provider");
      try {
        if (action === "refresh") {
          const grant = await renewal(
            installation,
            provider,
            body.client_id,
            body.refresh_token,
          );
          if (!grant) throw new GrantError();
          if (!enabled(provider, grant.mode, grant.id)) return unavailable();
          const next = await exchange(provider as Network, {
            client_id: body.client_id,
            refresh_token: grant.token,
          });
          return json(await protect(next, grant.id, grant.mode));
        }
        if (!validId(binding) || (mode !== "read" && mode !== "publish"))
          return failure("invalid_request");
        if (!enabled(provider, mode, installation)) return unavailable();
        if (action === "start") {
          if (
            typeof body.challenge !== "string" ||
            !/^[\w-]{43}$/.test(body.challenge) ||
            !validId(body.code_challenge)
          )
            return failure("invalid_challenge");
          const flow = randomId();
          const ok = await ctx.runMutation(api.start, {
            flow,
            provider,
            mode,
            binding,
            challenge: body.challenge,
            pin: body.code_challenge,
            installation,
          });
          return ok ? json({ flow, expires_in: 600 }) : failure("busy", 429);
        }
        if (!validId(flow) || !validId(verifier))
          return failure("invalid_request");
        const result = await ctx.runMutation(api.claim, {
          flow,
          binding,
          provider,
          mode,
          challenge: await challenge(verifier),
          installation,
        });
        if (!result) return failure("invalid_or_expired", 410);
        if (!result.outcome) return json({ status: "pending" }, 202);
        if (result.outcome === "denied") return failure("access_denied", 403);
        const code = await unseal(result.outcome, result.state);
        const grant = await exchange(provider as Network, {
          code,
          verifier,
          mode,
        });
        return json(await protect(grant, installation, mode));
      } catch (e) {
        return e instanceof GrantError
          ? failure("invalid_grant")
          : unavailable();
      }
    }),
  });
}

router.route({
  path: "/v1/authorize",
  method: "POST",
  handler: httpAction(async (ctx, req) => {
    if (
      req.headers.get("origin") !== origin ||
      !req.headers
        .get("content-type")
        ?.startsWith("application/x-www-form-urlencoded") ||
      Number(req.headers.get("content-length")) > 512
    )
      return denied();
    const data = new URLSearchParams(await req.text());
    const flow = data.get("flow");
    const pin = data.get("pin")?.trim().toLowerCase();
    if (!validId(flow) || !pin || !/^[a-f0-9]{8}$/.test(pin)) return denied();
    const nonce = randomId();
    const state = randomId();
    const row = await ctx.runMutation(api.authorize, {
      flow,
      pin: hex(await sha256(pin)),
      browser: hex(await sha256(nonce)),
      state: hex(await sha256(state)),
    });
    if (!row || !enabled(row.provider, row.mode, row.installation))
      return denied();
    return redirect(
      authorize(row.provider as Network, row.mode, state, row.challenge),
      cookie(nonce),
    );
  }),
});

for (const provider of Object.keys(providers)) {
  router.route({
    path: "/callback/" + provider,
    method: "GET",
    handler: httpAction(async (ctx, req) => {
      const params = new URL(req.url).searchParams;
      const state = params.get("state");
      const nonce = req.headers
        .get("cookie")
        ?.split(/;\s*/)
        .find((c) => c.startsWith(cookieName + "="))
        ?.slice(cookieName.length + 1);
      if (
        !validId(state) ||
        !validId(nonce) ||
        params.getAll("state").length !== 1
      )
        return denied();
      const code = params.get("code");
      const success =
        code &&
        code.length <= 4096 &&
        params.getAll("code").length === 1 &&
        !params.has("error");
      try {
        const digest = hex(await sha256(state));
        const outcome = success ? await seal(code, digest) : "denied";
        const ok = await ctx.runMutation(api.callback, {
          state: digest,
          provider,
          browser: hex(await sha256(nonce)),
          outcome,
        });
        if (!ok) return denied();
        return redirect(
          origin + (success ? "/complete" : "/failed"),
          cookie(""),
        );
      } catch {
        return denied();
      }
    }),
  });
}
export default router;
