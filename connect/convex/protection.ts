const utf8 = new TextEncoder();
export const hex = (bytes: Uint8Array) =>
  Array.from(bytes, (x) => x.toString(16).padStart(2, "0")).join("");
export const randomId = () => hex(crypto.getRandomValues(new Uint8Array(32)));
export const sha256 = async (value: string) =>
  new Uint8Array(await crypto.subtle.digest("SHA-256", utf8.encode(value)));
const encode = (bytes: Uint8Array) => btoa(String.fromCharCode(...bytes));
const decode = (s: string) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
export const challenge = async (value: string) =>
  encode(await sha256(value))
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");

async function key() {
  const bytes = decode(process.env.PAIRING_KEY!);
  if (bytes.length !== 32) throw new Error("Pairing unavailable");
  return crypto.subtle.importKey("raw", bytes, "AES-GCM", false, [
    "encrypt",
    "decrypt",
  ]);
}

export async function seal(code: string, state: string) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const result = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv, additionalData: utf8.encode(state) },
    await key(),
    utf8.encode(code),
  );
  return encode(iv) + "." + encode(new Uint8Array(result));
}

export async function unseal(payload: string, state: string) {
  const [iv, data] = payload.split(".");
  const bytes = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: decode(iv), additionalData: utf8.encode(state) },
    await key(),
    decode(data),
  );
  return new TextDecoder().decode(bytes);
}
