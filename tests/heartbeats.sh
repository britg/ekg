#!/bin/sh
# Exercise the same private curl header and receiver that a scheduled job uses.
set -eu
umask 077
tmp=$(mktemp -d)
bin=${EKG_TEST_BINARY:-./ekg}
unset EKG_DB EKG_TOKEN EKG_READ_TOKEN EKG_INGEST_TOKEN EKG_ACCOUNTS EKG_ACCOUNTS_FILE EKG_ALERT_WEBHOOK EKG_ORIGIN EKG_GRPC_PORT
export EKG_HOME="$tmp/collector home" EKG_PROJECT=jobs EKG_LISTEN=127.0.0.1 EKG_PAUSE_JOBS=1 EKG_PORT="${EKG_TEST_PORT:-19674}"
cleanup() {
    "$bin" down --json >/dev/null || true
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

"$bin" up --json >/dev/null
base="http://127.0.0.1:$EKG_PORT"
"$bin" heartbeat add --name backup --every-s 7200 --max-run-s 3600 --confirm >"$tmp/setup"
header_path() {
    name=$(sed -n 's/.*"header_file":"\(heartbeat-[a-f0-9]*-1-v[0-9]*\.header\)".*/\1/p' "$tmp/setup")
    test -n "$name"
    test -f "$EKG_HOME/$name"
    test -n "$(find "$EKG_HOME/$name" -perm 0600 -print)"
    printf '%s\n' "$EKG_HOME/$name"
}
report() {
    curl --disable --noproxy '*' --silent --show-error --max-time 10 --header "@$key" \
        --header 'Content-Type: application/json' --data "$2" -w '%{http_code}' -o "$tmp/receipt" "$base/hb/$1"
}
key=$(header_path)
cp "$key" "$tmp/old"
test "$(report start '{"run_id":"first"}')" = 200
grep -q '"status":"running"' "$tmp/receipt"
test "$(report fail '{"run_id":"first","exit_code":23}')" = 200
test "$(report ok '{"run_id":"first"}')" = 409
"$bin" heartbeat get --id 1 >"$tmp/report"
grep -q '"status":"failed"' "$tmp/report"
grep -q '"last_exit_code":23' "$tmp/report"
test "$(curl --disable --noproxy '*' --silent --show-error --max-time 10 --header "@$key" -o /dev/null -w '%{http_code}' "$base/api/events")" = 401

"$bin" heartbeat rotate --id 1 --confirm >"$tmp/setup"
test ! -e "$key"
key="$tmp/old"
test "$(report ok '{"run_id":"second"}')" = 401
key=$(header_path)
test "$(report start '{"run_id":"second"}')" = 200
test "$(report ok '{"run_id":"second"}')" = 200
"$bin" heartbeat get --id 1 >"$tmp/report"
grep -q '"status":"ok"' "$tmp/report"
grep -q '"token_version":2' "$tmp/report"
grep -q '"run_id":"second"' "$tmp/report"
"$bin" heartbeat change --id 1 --action delete --confirm >/dev/null
test ! -e "$key"
echo 'Job credentials, run receipts, access limits, rotation and recovery passed.'
