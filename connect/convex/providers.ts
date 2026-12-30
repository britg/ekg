import { permits } from "./installations";
import { instagramConfig, unifiedInstagramGrant } from "./instagram";
import { GrantError, post, validToken } from "./tokens";
export { GrantError } from "./tokens";

export const providers = {
  youtube: {
    authorize: "https://accounts.google.com/o/oauth2/v2/auth",
    token: "https://oauth2.googleapis.com/token",
    read: ["youtube.readonly", "yt-analytics.readonly"].map(
      (x) => "https://www.googleapis.com/auth/" + x,
    ),
    publish: ["youtube.upload", "youtube.force-ssl"].map(
      (x) => "https://www.googleapis.com/auth/" + x,
    ),
  },
  instagram: {
    authorize: "https://www.instagram.com/oauth/authorize",
    token: "https://api.instagram.com/oauth/access_token",
    read: ["instagram_business_basic", "instagram_business_manage_insights"],
    publish: [
      "instagram_business_content_publish",
      "instagram_business_manage_comments",
    ],
  },
  tiktok: {
    authorize: "https://www.tiktok.com/v2/auth/authorize/",
    token: "https://open.tiktokapis.com/v2/oauth/token/",
    read: ["user.info.basic", "user.info.stats", "video.list"],
    publish: ["video.publish"],
  },
  x: {
    authorize: "https://x.com/i/oauth2/authorize",
    token: "https://api.x.com/2/oauth2/token",
    read: ["users.read", "tweet.read", "offline.access"],
    publish: ["tweet.write", "media.write"],
  },
};

export type Network = keyof typeof providers;
function configuredOrigin() {
  const value = process.env.CONNECT_ORIGIN || "";
  if (value === "http://127.0.0.1:3211") return value;
  try {
    if (value.startsWith("https://") && new URL(value).origin === value)
      return value;
  } catch {
    /* Managed sign-in stays disabled for invalid settings. */
  }
  return "";
}
export const origin = configuredOrigin();
export const enabled = (name: string, mode: string, installation?: string) => {
  if (
    !origin ||
    !Object.hasOwn(providers, name) ||
    (name === "instagram" && instagramConfig(mode) === null) ||
    !["read", "publish"].includes(mode)
  )
    return false;
  const prefix = name.toUpperCase();
  return !!(
    process.env.PAIRING_KEY &&
    process.env[prefix + "_CLIENT_ID"] &&
    process.env[prefix + "_CLIENT_SECRET"] &&
    (installation !== undefined
      ? permits(installation, name, mode)
      : process.env[prefix + "_ENABLED"] === "true" &&
        (mode === "read" || process.env[prefix + "_PUBLISH"] === "true"))
  );
};

const scopes = (name: Network, mode: string) => [
  ...providers[name].read,
  ...(mode === "publish" ? providers[name].publish : []),
];
const clientId = (name: Network) =>
  process.env[name.toUpperCase() + "_CLIENT_ID"]!;
const pkce = (name: Network) => name === "youtube" || name === "x";
const callback = (name: Network) => origin + "/callback/" + name;

export function authorize(
  name: Network,
  mode: string,
  state: string,
  challenge: string,
) {
  const config = name === "instagram" && instagramConfig(mode);
  const url = new URL(
    config
      ? "https://www.facebook.com/dialog/oauth"
      : providers[name].authorize,
  );
  const params = url.searchParams;
  params.set(name === "tiktok" ? "client_key" : "client_id", clientId(name));
  params.set("redirect_uri", callback(name));
  params.set("response_type", "code");
  params.set("state", state);
  if (config) {
    params.set("config_id", config);
    params.set("prompt", "login");
    return url.href;
  }
  params.set(
    "scope",
    scopes(name, mode).join(
      name === "instagram" || name === "tiktok" ? "," : " ",
    ),
  );
  if (pkce(name)) {
    params.set("code_challenge", challenge);
    params.set("code_challenge_method", "S256");
  }
  if (name === "youtube") {
    params.set("access_type", "offline");
    params.set("prompt", "consent");
  }
  if (name === "instagram") params.set("enable_fb_login", "0");
  return url.href;
}

type Exchange =
  | { code: string; verifier: string; mode: string }
  | { refresh_token: string; client_id: string };
export async function exchange(name: Network, request: Exchange) {
  const id = clientId(name);
  const secret = process.env[name.toUpperCase() + "_CLIENT_SECRET"]!;
  if (name === "instagram" && "code" in request) {
    const config = instagramConfig(request.mode);
    if (config === null) throw new GrantError();
    if (config)
      return unifiedInstagramGrant(id, secret, config, callback(name), request);
  }
  const headers = new Headers({ Accept: "application/json" });
  // TikTok rejects the charset suffix that fetch adds for URLSearchParams.
  if (name === "tiktok")
    headers.set("Content-Type", "application/x-www-form-urlencoded");
  const fields = name === "instagram" ? new FormData() : new URLSearchParams();
  if (name === "x")
    headers.set("Authorization", "Basic " + btoa(id + ":" + secret));
  else {
    fields.set(name === "tiktok" ? "client_key" : "client_id", id);
    fields.set("client_secret", secret);
  }
  if ("code" in request) {
    fields.set("grant_type", "authorization_code");
    fields.set("code", request.code);
    fields.set("redirect_uri", callback(name));
    if (pkce(name)) fields.set("code_verifier", request.verifier);
  } else {
    if (
      name === "instagram" ||
      request.client_id !== id ||
      !validToken(request.refresh_token)
    )
      throw new GrantError();
    fields.set("grant_type", "refresh_token");
    fields.set("refresh_token", request.refresh_token);
  }
  let data = await post(providers[name].token, fields, headers);
  if (name === "instagram" && Array.isArray(data.data)) {
    if (data.data.length !== 1) throw new GrantError();
    data = data.data[0];
  }
  const raw = data.scope ?? data.permissions;
  const granted: string[] = Array.isArray(raw)
    ? raw
    : typeof raw === "string"
      ? raw.split(/[ ,]+/)
      : [];
  if ("code" in request) {
    const requested = scopes(name, request.mode);
    if (
      !requested.every((s) => granted.includes(s)) ||
      granted.some((s) => !requested.includes(s))
    )
      throw new GrantError();
  }
  if (name === "instagram") {
    if (!validToken(data.access_token)) throw new GrantError();
    // Keep credentials in the body even on this second exchange.
    data = await post(
      "https://graph.instagram.com/access_token",
      new URLSearchParams({
        grant_type: "ig_exchange_token",
        client_secret: secret,
        access_token: data.access_token,
      }),
      headers,
    );
  }
  if (
    !validToken(data.access_token) ||
    !Number.isSafeInteger(data.expires_in) ||
    data.expires_in <= 0 ||
    (data.token_type && data.token_type.toLowerCase() !== "bearer") ||
    (data.refresh_token !== undefined && !validToken(data.refresh_token)) ||
    ("code" in request && name !== "instagram" && !data.refresh_token)
  )
    throw new GrantError();
  return {
    provider: name,
    client_id: id,
    access_token: data.access_token,
    expires_in: data.expires_in,
    refresh_token: data.refresh_token,
    refresh_expires_in:
      data.refresh_expires_in ?? data.refresh_token_expires_in,
    open_id: name === "tiktok" ? data.open_id : undefined,
    scope: granted.length ? granted.join(" ") : undefined,
    mode: "code" in request ? request.mode : undefined,
  };
}
