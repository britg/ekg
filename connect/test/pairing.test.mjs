import { test } from "node:test";
import assert from "node:assert/strict";
import { createHash, randomBytes } from "node:crypto";
import { createServer } from "node:http";
import { once } from "node:events";

const base = "http://127.0.0.1:3211";
const digest = (s, encoding = "hex") =>
  createHash("sha256").update(s).digest(encoding);
const random = () => randomBytes(32).toString("hex");
function send(path, data, key) {
  return fetch(base + "/v1/" + path, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(key && { Authorization: "Bearer " + key }),
    },
    body: JSON.stringify(data),
    redirect: "manual",
  });
}

for (const provider of ["youtube", "tiktok", "x"]) {
  test(
    provider +
      " pair once, verify the collector, renew or deny without leaking tokens",
    (t) => pair(t, provider),
  );
}

async function pair(t, provider) {
  const tiktok = provider === "tiktok";
  const x = provider === "x";
  const key = x ? process.env.FIRST_KEY : undefined;
  const post = (path, body) => send(path, body, key);
  const mode = x ? "publish" : "read",
    verifier = random(),
    binding = random();
  const challenge = digest(verifier, "base64url"),
    pin = verifier.slice(0, 8);
  const start = {
    provider,
    mode,
    binding,
    challenge,
    code_challenge: digest(pin),
  };
  const mock = createServer(async (req, res) => {
    let body = "";
    for await (const data of req) body += data;
    const form = new URLSearchParams(body);
    const valid =
      (!tiktok ||
        (req.headers["content-type"] === "application/x-www-form-urlencoded" &&
          form.get("client_key") === "local-tiktok")) &&
      (x
        ? req.headers.authorization ===
            "Basic " + btoa("local-x:local-secret") &&
          !form.has("client_secret")
        : form.get("client_secret") === "local-secret") &&
      ((form.get("code") === "authorization" &&
        form.get("code_verifier") === (tiktok ? null : verifier)) ||
        form.get("refresh_token") === "renew");
    res.writeHead(valid ? 200 : 400, { "Content-Type": "application/json" });
    res.end(
      JSON.stringify({
        access_token: "access",
        refresh_token: "renew",
        expires_in: 3600,
        scope: x
          ? "users.read tweet.read offline.access tweet.write media.write"
          : tiktok
            ? "user.info.basic,user.info.stats,video.list"
            : "https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/yt-analytics.readonly",
      }),
    );
  });
  mock.listen(18470, "127.0.0.1");
  await once(mock, "listening");
  t.after(() => mock.close());
  assert.equal(
    (await send("start", { ...start, mode: "publish" })).status,
    503,
  );
  if (x) {
    assert.equal(
      (
        await send(
          "start",
          { ...start, provider: "youtube", mode: "read" },
          random(),
        )
      ).status,
      403,
    );
    assert.equal((await post("start", { ...start, mode: "read" })).status, 503);
    const status = await fetch(base + "/v1/status", {
      headers: { Authorization: "Bearer " + key },
    });
    assert.deepEqual((await status.json()).x, { read: false, publish: true });
    assert.deepEqual((await (await fetch(base + "/v1/status")).json()).x, {
      read: false,
      publish: false,
    });
  }
  for (const denied of [true, false]) {
    const init = await post("start", start);
    assert.equal(init.status, 200);
    const { flow } = await init.json();
    const claim = { flow, verifier, binding, provider, mode };
    assert.equal((await post("claim", claim)).status, 202);
    const authorize = (pin) =>
      fetch(base + "/v1/authorize", {
        method: "POST",
        headers: { Origin: base },
        body: new URLSearchParams({ flow, pin }),
        redirect: "manual",
      });
    const wrong = await authorize(pin === "aaaaaaaa" ? "bbbbbbbb" : "aaaaaaaa");
    assert.equal(wrong.headers.get("location"), base + "/failed");
    const response = await authorize(pin);
    const target = new URL(response.headers.get("location"));
    assert.equal(
      target.hostname,
      x ? "x.com" : tiktok ? "www.tiktok.com" : "accounts.google.com",
    );
    assert.equal(
      target.searchParams.get("code_challenge"),
      tiktok ? null : challenge,
    );
    if (x)
      assert.equal(
        target.searchParams.get("scope"),
        "users.read tweet.read offline.access tweet.write media.write",
      );
    const cookie = response.headers.get("set-cookie").split(";")[0];
    const query = new URLSearchParams({
      state: target.searchParams.get("state"),
      ...(denied ? { error: "access_denied" } : { code: "authorization" }),
    });
    const callback = async (cookie, name = provider) =>
      (
        await fetch(base + "/callback/" + name + "?" + query, {
          headers: { cookie },
          redirect: "manual",
        })
      ).headers.get("location");
    assert.equal(await callback(""), base + "/failed");
    assert.equal(await callback(cookie, x ? "tiktok" : "x"), base + "/failed");
    assert.equal(
      await callback(cookie),
      base + (denied ? "/failed" : "/complete"),
    );
    assert.equal(await callback(cookie), base + "/failed");
    for (const other of [{ verifier: random() }, { binding: random() }]) {
      assert.equal((await post("claim", { ...claim, ...other })).status, 410);
    }
    if (x)
      assert.equal(
        (await send("claim", claim, process.env.SECOND_KEY)).status,
        410,
      );
    const results = await Promise.all([
      post("claim", claim),
      post("claim", claim),
    ]);
    assert.deepEqual(results.map((r) => r.status).sort(), [
      denied ? 403 : 200,
      410,
    ]);
    if (!denied) {
      const grant = await results.find((r) => r.ok).json();
      assert.equal(grant.access_token, "access");
      assert.ok(!JSON.stringify(grant).includes("local-secret"));
      const refresh = {
        provider,
        client_id: grant.client_id,
        refresh_token: grant.refresh_token,
      };
      if (x) {
        assert.notEqual(grant.refresh_token, "renew");
        assert.equal((await send("refresh", refresh)).status, 400);
        assert.equal(
          (await send("refresh", refresh, process.env.SECOND_KEY)).status,
          400,
        );
        assert.equal(
          (await post("refresh", { ...refresh, provider: "youtube" })).status,
          400,
        );
        assert.equal(
          (await post("refresh", { ...refresh, refresh_token: "renew" }))
            .status,
          503,
        );
      }
      const renewed = await (await post("refresh", refresh)).json();
      assert.equal(renewed.access_token, "access");
      if (x) {
        assert.notEqual(renewed.refresh_token, "renew");
        assert.equal(
          (
            await post("refresh", {
              ...refresh,
              refresh_token: renewed.refresh_token,
            })
          ).status,
          200,
        );
      }
    }
  }
}
