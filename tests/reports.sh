#!/bin/sh
# Exercise the HTTP worker pool and snapshot connection against the same WAL.
set -eu
umask 077
tmp=$(mktemp -d)
bin=${EKG_TEST_BINARY:-./ekg}
unset EKG_DB EKG_TOKEN EKG_READ_TOKEN EKG_INGEST_TOKEN EKG_ACCOUNTS EKG_ACCOUNTS_FILE EKG_ALERT_WEBHOOK EKG_ORIGIN
export EKG_HOME="$tmp" EKG_PROJECT=demo-check EKG_LISTEN=127.0.0.1 EKG_PAUSE_JOBS=1 EKG_PORT="${EKG_TEST_PORT:-19673}"
cleanup() {
    "$bin" down --json >/dev/null || true
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
"$bin" up --json >/dev/null
api="http://127.0.0.1:$EKG_PORT/api"
reader=$("$bin" key reader)
ingest=$("$bin" key ingest)
now=$(date +%s)
boundary=$(( (now-120)*1000 ))
prior=$((boundary-1))
write_events() {
    curl -fsS --max-time 20 -H "Authorization: Bearer $ingest" -H 'Content-Type: application/json' \
        --data "$1" "$api/events" >/dev/null
}
compare() {
    curl -fsS --max-time 20 -H "Authorization: Bearer $reader" -H 'Content-Type: application/json' \
        --data '{"project":"demo-check","minutes":1}' "$api/tools/ekg_compare"
}
write_events "[{\"name\":\"release\",\"kind\":\"deploy\",\"at_ms\":$boundary},{\"name\":\"chat\",\"kind\":\"span\",\"value\":19,\"at_ms\":$prior,\"attrs\":{\"gen_ai.request.model\":\"small\",\"gen_ai.usage.input_tokens\":100}}]"
compare > "$tmp/first"
grep -q '"input_tokens":100' "$tmp/first"
grep -q '"ai_calls":-1' "$tmp/first"
jobs=""
for count in 1 2 3 4 5 6 7 8; do
    compare > "$tmp/read$count" &
    jobs="$jobs $!"
    write_events "{\"name\":\"signup\",\"kind\":\"event\",\"session_id\":\"session$count\",\"at_ms\":$boundary}" &
    jobs="$jobs $!"
done
for job in $jobs; do wait "$job"; done
compare > "$tmp/end"
grep -q '"goals":8' "$tmp/end"
grep -q '"goal_sessions":8' "$tmp/end"
"$bin" compare --minutes 1 > "$tmp/local"
test "$(cat "$tmp/end")" = "$(cat "$tmp/local")"
curl -fsS --max-time 20 -H "Authorization: Bearer $reader" -H 'Content-Type: application/json' \
    --data '{"project":"demo-check","cadence":"daily"}' "$api/tools/ekg_digest_preview" > "$tmp/digest"
grep -q '"review_token":""' "$tmp/digest"
grep -q '"goals":8' "$tmp/digest"
grep -q '"event":"project_life"' "$tmp/digest"
if grep -q 'session1' "$tmp/digest"; then exit 1; fi
"$bin" digest list | grep -q '"count":0'
echo 'Concurrent report snapshots, ingest, CLI agreement and private digest verified'

write_events '[
  {"kind":"span","source":"inventory","name":"reserve","trace_id":"1234567890abcdef1234567890abcdef","span_id":"1234567890abcdef","value":19.5,
   "attrs":{"otel.span.kind":3,"otel.status":{"code":2},"otel.events":[{"name":"exception","attributes":[{"key":"password","value":{"stringValue":"example-sensitive-data"}}]}]}},
  {"kind":"log","name":"out of stock","level":"warn","trace_id":"1234567890abcdef1234567890abcdef","span_id":"1234567890abcdef","attrs":{"retry":3}},
  {"kind":"log","name":"other warning","level":"warn","attrs":{"retry":5}}
]'
"$bin" search --read-only --kind log --min-level warn \
    --attribute-filters '[{"key":"retry","mode":"gte","value":2}]' \
    --any-span '{"source":"inventory","event_name":"exception","otel_status":"error"}' > "$tmp/matched"
grep -q '"count":1' "$tmp/matched"
grep -q 'out of stock' "$tmp/matched"
curl -fsS --max-time 20 -H "Authorization: Bearer $reader" -H 'Content-Type: application/json' \
    --data '{"project":"demo-check","trace_id":"1234567890abcdef1234567890abcdef","span_id":"1234567890abcdef"}' \
    "$api/tools/ekg_inspect_span" > "$tmp/inspection"
grep -q '"self_ms":19.5' "$tmp/inspection"
grep -q '"name":"exception"' "$tmp/inspection"
grep -q 'out of stock' "$tmp/inspection"
if grep -Eq 'other warning|example-sensitive-data' "$tmp/inspection"; then exit 1; fi
echo 'Cross-signal filters and reader span inspection verified'

python3 tests/infra.py
