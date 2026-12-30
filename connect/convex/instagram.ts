import { GrantError, post, validToken } from "./tokens";

const graph = "https://graph.facebook.com/v27.0";
const idPattern = /^[1-9][0-9]{0,31}$/;

// Only installations with neither setting use the original Instagram Login.
// Missing, identical or malformed configurations must never switch login types.
export function instagramConfig(mode: string) {
  const read = process.env.INSTAGRAM_READ_CONFIG_ID;
  const publish = process.env.INSTAGRAM_PUBLISH_CONFIG_ID;
  if (read === undefined && publish === undefined) return undefined;
  if (!idPattern.test(process.env.INSTAGRAM_CLIENT_ID || "")) return null;
  const selected = mode === "read" ? read : publish;
  return selected && read !== publish && idPattern.test(selected)
    ? selected
    : null;
}

function metaId(value: unknown) {
  if (
    (typeof value !== "string" && !Number.isSafeInteger(value)) ||
    !idPattern.test(String(value))
  )
    throw new GrantError();
  return String(value);
}

// When Meta restricts a permission to specific assets, the selected account
// needs to be covered by every permission. Omitted targets cover all assets.
function eligibleIds(granular: unknown, scopes: string[]) {
  if (granular === undefined) return undefined;
  if (!Array.isArray(granular)) throw new GrantError();
  let ids: string[] | undefined;
  for (const grant of granular) {
    if (!scopes.includes(grant?.scope)) throw new GrantError();
    if (grant.target_ids === undefined) continue;
    if (!Array.isArray(grant.target_ids)) throw new GrantError();
    const targets: string[] = grant.target_ids.map(metaId);
    ids = ids ? ids.filter((id) => targets.includes(id)) : targets;
    if (!ids.length) throw new GrantError();
  }
  return ids;
}

function batchResult(entry: { code: number; body: string }) {
  if (entry?.code === 429 || entry?.code >= 500) throw new Error("Unavailable");
  if (entry?.code !== 200) throw new GrantError();
  // Graph can send granular target IDs as 17-digit JSON integers. Preserve
  // their digits when available and let metaId reject any rounded number.
  const value = JSON.parse(entry.body, (_, n, context?: { source?: string }) =>
    typeof n === "number" && !Number.isSafeInteger(n) && context?.source
      ? context.source
      : n,
  );
  if (!value || value.error) throw new GrantError();
  return value;
}

export async function unifiedInstagramGrant(
  client_id: string,
  secret: string,
  config_id: string,
  redirect_uri: string,
  { mode, code }: { mode: string; code: string },
) {
  const headers = new Headers({ Accept: "application/json" });
  const issued = Math.floor(Date.now() / 1000);
  const token = await post(
    graph + "/oauth/access_token",
    new URLSearchParams({
      client_id,
      client_secret: secret,
      redirect_uri,
      code,
    }),
    headers,
  );
  const access_token = token.access_token;
  if (
    !validToken(access_token) ||
    (token.token_type !== undefined &&
      (typeof token.token_type !== "string" ||
        token.token_type.toLowerCase() !== "bearer"))
  )
    throw new GrantError();

  // A Graph batch keeps the app credential and the token being inspected
  // inside the POST body. /me is the system user, never the Instagram actor.
  const encoded = encodeURIComponent(access_token);
  const batch = await post(
    graph + "/",
    new URLSearchParams({
      access_token: client_id + "|" + secret,
      batch: JSON.stringify([
        { method: "GET", relative_url: "debug_token?input_token=" + encoded },
        {
          method: "GET",
          relative_url: "me?fields=client_business_id&access_token=" + encoded,
        },
      ]),
    }),
    headers,
  );
  if (!Array.isArray(batch) || batch.length !== 2) throw new GrantError();
  const debug = batchResult(batch[0]).data;
  const owner = batchResult(batch[1]);
  // client_business_id ties /me to the client portfolio. The debug_token
  // reference does not guarantee a type field, so check it when present.
  const scopes = ["instagram_basic", "instagram_manage_insights"];
  if (mode === "publish")
    scopes.push("instagram_content_publish", "instagram_manage_comments");
  if (
    debug?.is_valid !== true ||
    debug.error ||
    (debug.type !== undefined && debug.type !== "SYSTEM_USER") ||
    metaId(debug.app_id) !== client_id ||
    metaId(debug.user_id) !== metaId(owner.id) ||
    !Array.isArray(debug.scopes) ||
    debug.scopes.length !== scopes.length ||
    !scopes.every((scope) => debug.scopes.includes(scope))
  )
    throw new GrantError();

  // Zero explicitly means no expiry. Observe any earlier data-access cutoff.
  const limits = [debug.expires_at];
  if (debug.data_access_expires_at !== undefined)
    limits.push(debug.data_access_expires_at);
  if (token.expires_in !== undefined) {
    if (!Number.isSafeInteger(token.expires_in) || token.expires_in < 0)
      throw new GrantError();
    if (token.expires_in) limits.push(issued + token.expires_in);
  }
  let expires_at_ms = 0;
  for (const limit of limits) {
    if (!Number.isSafeInteger(limit) || limit < 0) throw new GrantError();
    if (!limit) continue;
    const end = limit * 1000;
    if (!Number.isSafeInteger(end) || end <= Date.now()) throw new GrantError();
    if (!expires_at_ms || end < expires_at_ms) expires_at_ms = end;
  }
  return {
    provider: "instagram",
    login: "unified",
    mode,
    client_id,
    config_id,
    client_business_id: metaId(owner.client_business_id),
    instagram_ids: eligibleIds(debug.granular_scopes, scopes),
    access_token,
    expires_at_ms,
    scope: scopes.join(" "),
  };
}
