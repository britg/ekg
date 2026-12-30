export class GrantError extends Error {}

export async function post(
  endpoint: string,
  body: URLSearchParams | FormData,
  headers: Headers,
) {
  const response = await fetch(endpoint, {
    method: "POST",
    redirect: "error",
    body,
    headers,
  });
  if (response.status === 429 || response.status >= 500)
    throw new Error("Unavailable");
  if (!response.ok) throw new GrantError();
  const value = await response.json();
  if (value.error) throw new GrantError();
  return value;
}

export const validToken = (value: unknown): value is string =>
  typeof value === "string" && /^[!-~]{1,16384}$/.test(value);
