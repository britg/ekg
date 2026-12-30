import { hex, sha256, seal, unseal } from "./protection";

// The policy contains only per-installation fingerprints and provider modes.
// A presented credential must match a configured entry, even for public modes.
function modes(id: string): string[] | null {
  try {
    const policy = JSON.parse(process.env.CONNECT_INSTALLATIONS || "{}");
    if (!policy || !Object.hasOwn(policy, id)) return null;
    const list = policy[id];
    return Array.isArray(list) &&
      list.every((value) => typeof value === "string")
      ? list
      : null;
  } catch {
    return null;
  }
}

export async function identify(request: Request) {
  const header = request.headers.get("Authorization");
  if (header === null) return undefined;
  const key = /^Bearer ([a-f0-9]{64})$/.exec(header)?.[1];
  if (!key) return null;
  const id = hex(await sha256(key));
  return modes(id) ? id : null;
}

export function permits(id: string, provider: string, mode: string) {
  return modes(id)?.includes(provider + ":" + mode) === true;
}

// A raw provider renewal token would outlive the installation policy. Return a
// sealed token to this collector only, binding it to the original grant.
const context = (id: string, provider: string, client: string, mode: string) =>
  JSON.stringify(["refresh", id, provider, client, mode]);

export async function protect<
  T extends { provider: string; client_id: string; refresh_token?: string },
>(grant: T, id: string | undefined, mode: string) {
  if (id && grant.refresh_token) {
    const sealed = await seal(
      grant.refresh_token,
      context(id, grant.provider, grant.client_id, mode),
    );
    grant.refresh_token = "ekg1." + mode + "." + sealed;
    if (grant.refresh_token.length > 16384) throw new Error("Token too large");
  }
  return grant;
}

export async function renewal(
  id: string | undefined,
  provider: string,
  client: unknown,
  token: unknown,
) {
  if (
    typeof client !== "string" ||
    typeof token !== "string" ||
    !token ||
    token.length > 16384
  )
    return null;
  // Existing public grants remain usable after a collector opts in. They can
  // only renew through the public policy, never on a private entitlement.
  if (!token.startsWith("ekg1.")) return { mode: "read", id: undefined, token };
  const parts = token.split(".");
  const mode = parts[1];
  if (!id || parts.length !== 4 || !["read", "publish"].includes(mode))
    return null;
  try {
    const raw = await unseal(
      parts.slice(2).join("."),
      context(id, provider, client, mode),
    );
    return { mode, id, token: raw };
  } catch {
    return null;
  }
}
