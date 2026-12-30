import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash, randomBytes } from "node:crypto";
import { once } from "node:events";
import { createServer } from "node:http";

const base = "http://127.0.0.1:3211";
const callback = base + "/callback/instagram";
const { FIRST_KEY, TEST_APP, TEST_READ, TEST_PUBLISH } = process.env;
const read = ["instagram_basic", "instagram_manage_insights"];
const publish = [
  ...read,
  "instagram_content_publish",
  "instagram_manage_comments",
];
const digest = (s, format = "hex") =>
  createHash("sha256").update(s).digest(format);

async function connect(mode, code) {
  const verifier = randomBytes(32).toString("hex");
  const pin = verifier.slice(0, 8);
  const binding = digest("shop/instagram/" + mode);
  const post = (action, data) =>
    fetch(base + "/v1/" + action, {
      method: "POST",
      headers: {
        Authorization: "Bearer " + FIRST_KEY,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ provider: "instagram", mode, binding, ...data }),
    });
  const start = await post("start", {
    challenge: digest(verifier, "base64url"),
    code_challenge: digest(pin),
  });
  assert.equal(start.status, 200);
  const { flow } = await start.json();
  const dialog = await fetch(base + "/v1/authorize", {
    method: "POST",
    headers: { Origin: base },
    body: new URLSearchParams({ flow, pin }),
    redirect: "manual",
  });
  const url = new URL(dialog.headers.get("location"));
  assert.equal(
    url.origin + url.pathname,
    "https://www.facebook.com/dialog/oauth",
  );
  assert.equal(
    url.searchParams.get("config_id"),
    mode === "read" ? TEST_READ : TEST_PUBLISH,
  );
  assert.equal(url.searchParams.get("client_id"), TEST_APP);
  assert.equal(url.searchParams.get("redirect_uri"), callback);
  assert.equal(url.searchParams.get("response_type"), "code");
  assert.equal(url.searchParams.has("scope"), false);
  const query = new URLSearchParams({
    code,
    state: url.searchParams.get("state"),
  });
  const result = await fetch(callback + "?" + query, {
    headers: { Cookie: dialog.headers.get("set-cookie").split(";")[0] },
    redirect: "manual",
  });
  assert.equal(result.headers.get("location"), base + "/complete");
  return post("claim", { flow, verifier });
}

test("private Instagram sign-in checks the business and exact mode before returning access", async (t) => {
  const graph = createServer(async (req, res) => {
    let body = "";
    for await (const chunk of req) body += chunk;
    const form = new URLSearchParams(body);
    assert.equal(req.method, "POST");
    assert.equal(req.headers.authorization, undefined);
    res.setHeader("Content-Type", "application/json");
    if (req.url === "/v27.0/oauth/access_token") {
      assert.equal(form.get("client_id"), TEST_APP);
      assert.equal(form.get("client_secret"), "local-secret");
      assert.equal(form.get("redirect_uri"), callback);
      return res.end(
        JSON.stringify({ access_token: "access-" + form.get("code") }),
      );
    }
    assert.equal(req.url, "/v27.0/");
    assert.equal(form.get("access_token"), TEST_APP + "|local-secret");
    const [debug, owner] = JSON.parse(form.get("batch"));
    const token = new URL(debug.relative_url, base).searchParams.get(
      "input_token",
    );
    assert.equal(
      owner.relative_url,
      "me?fields=client_business_id&access_token=" + token,
    );
    const data = {
      is_valid: true,
      type: "SYSTEM_USER",
      app_id: TEST_APP,
      user_id: "11",
      expires_at: token === "access-expired" ? 1 : 0,
      scopes:
        token === "access-read" || token === "access-expired" ? read : publish,
      granular_scopes: [
        { scope: read[0], target_ids: [JSON.rawJSON("17840000000000137")] },
      ],
    };
    const business = {
      id: "11",
      client_business_id: token === "access-orphan" ? null : "22",
    };
    res.end(
      JSON.stringify([
        { code: 200, body: JSON.stringify({ data }) },
        { code: 200, body: JSON.stringify(business) },
      ]),
    );
  });
  graph.listen(18470, "127.0.0.1");
  await once(graph, "listening");
  t.after(() => graph.close());
  for (const mode of ["read", "publish"]) {
    const response = await connect(mode, mode);
    assert.equal(response.status, 200);
    const grant = await response.json();
    assert.equal(grant.login, "unified");
    assert.equal(grant.client_business_id, "22");
    assert.deepEqual(grant.instagram_ids, ["17840000000000137"]);
    assert.equal(grant.scope, (mode === "read" ? read : publish).join(" "));
    assert.equal(grant.expires_at_ms, 0);
    assert.equal(grant.refresh_token, undefined);
  }
  for (const [mode, code] of [
    ["read", "publish"],
    ["publish", "read"],
    ["publish", "orphan"],
    ["read", "expired"],
  ]) {
    const denied = await connect(mode, code);
    assert.equal(denied.status, 400);
    assert.deepEqual(await denied.json(), { error: "invalid_grant" });
  }
});
