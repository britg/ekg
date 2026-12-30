#!/bin/sh
set -eu
root=$(pwd)
sandbox=$(mktemp -d)
cleanup() {
  if [ -n "${pid:-}" ]; then
    kill -INT "$pid" 2>/dev/null || true
    wait "$pid" || true
  fi
  rm -rf "$sandbox"
}
trap cleanup EXIT
trap 'exit 1' INT TERM

# Isolate both project and user-level Convex state. Never read a developer's deployment.
export PATH="$(dirname "$(node -p 'process.execPath')"):$PATH"
export HOME="$sandbox/home" TMPDIR="$sandbox" CONVEX_AGENT_MODE=anonymous
unset CONVEX_DEPLOYMENT CONVEX_URL CONVEX_SITE_URL CONVEX_DEPLOY_KEY CONVEX_SELF_HOSTED_URL CONVEX_SELF_HOSTED_ADMIN_KEY XDG_CONFIG_HOME XDG_CACHE_HOME XDG_DATA_HOME
mkdir -p "$HOME" "$sandbox/convex"
cp convex/*.ts "$sandbox/convex/"
cp package.json package-lock.json tsconfig.json "$sandbox/"
ln -s "$root/node_modules" "$sandbox/node_modules"
cd "$sandbox"
node --input-type=module <<'JS'
import {createServer} from "node:net";
import {readFileSync,writeFileSync} from "node:fs";
for (const port of [3210,3211,18470]) {
  const server = createServer();
  await new Promise((ok,fail) => server.once("error",fail).listen(port,"127.0.0.1",ok));
  server.close();
}
const file = "convex/providers.ts";
let source = readFileSync(file,"utf8");
for (const url of ["https://oauth2.googleapis.com/token", "https://open.tiktokapis.com/v2/oauth/token/", "https://api.x.com/2/oauth2/token"]) {
  if (!source.includes(url)) throw new Error("Missing test provider route");
  source = source.replace(url, "http://127.0.0.1:18470/token");
}
writeFileSync(file, source);
const instagram = "convex/instagram.ts";
const graph = "https://graph.facebook.com/v27.0";
const meta = readFileSync(instagram,"utf8");
if (!meta.includes(graph)) throw new Error("Missing test Graph route");
writeFileSync(instagram, meta.replace(graph, "http://127.0.0.1:18470/v27.0"));
JS
convex=node_modules/.bin/convex
"$convex" dev --once --typecheck disable
test -f .convex/local/default/convex_local_backend.sqlite3
grep -qx 'CONVEX_SITE_URL=http://127.0.0.1:3211' .env.local
export FIRST_KEY=$(openssl rand -hex 32) SECOND_KEY=$(openssl rand -hex 32)
export TEST_APP=$(node -p 'require("node:crypto").randomInt(100000000,1000000000)')
export TEST_READ=$((TEST_APP+1)) TEST_PUBLISH=$((TEST_APP+2))
policy=$(node --input-type=module <<'JS'
import {createHash} from "node:crypto";
console.log(JSON.stringify(Object.fromEntries([process.env.FIRST_KEY, process.env.SECOND_KEY].map(key =>
  [createHash("sha256").update(key).digest("hex"), ["x:publish","youtube:read","instagram:read","instagram:publish"]]
))));
JS
)
cat > .env.test <<ENV
CONNECT_ORIGIN=http://127.0.0.1:3211
PAIRING_KEY=$(openssl rand -base64 32)
YOUTUBE_ENABLED=true
YOUTUBE_CLIENT_ID=local-provider
YOUTUBE_CLIENT_SECRET=local-secret
TIKTOK_ENABLED=true
TIKTOK_CLIENT_ID=local-tiktok
TIKTOK_CLIENT_SECRET=local-secret
X_CLIENT_ID=local-x
X_CLIENT_SECRET=local-secret
INSTAGRAM_CLIENT_ID=$TEST_APP
INSTAGRAM_CLIENT_SECRET=local-secret
INSTAGRAM_READ_CONFIG_ID=$TEST_READ
INSTAGRAM_PUBLISH_CONFIG_ID=$TEST_PUBLISH
CONNECT_INSTALLATIONS='$policy'
ENV
"$convex" env set --from-file .env.test >/dev/null
"$convex" dev --typecheck disable >dev.log 2>&1 &
pid=$!
for attempt in $(seq 1 60); do
  if curl -fs http://127.0.0.1:3211/v1/status | grep -q '"youtube":{"read":true'; then
    node --test "$root/test/pairing.test.mjs"
    node --test "$root/test/instagram.test.mjs"
    exit
  fi
  kill -0 "$pid" || break
  sleep 1
done
echo 'Isolated local backend unavailable' >&2
exit 1
