#!/bin/sh
# Use a fresh collector on loopback with every background action paused.
set -eu
umask 077
tmp=$(mktemp -d)
bin=${EKG_TEST_BINARY:-./ekg}
unset EKG_DB EKG_TOKEN EKG_READ_TOKEN EKG_INGEST_TOKEN EKG_ACCOUNTS EKG_ACCOUNTS_FILE EKG_ALERT_WEBHOOK EKG_ORIGIN
export EKG_HOME="$tmp" EKG_PROJECT=private-project EKG_PUBLIC_STATUS=pages EKG_LISTEN=127.0.0.1 EKG_PAUSE_JOBS=1 EKG_PORT="${EKG_TEST_PORT:-19672}"
cleanup() {
    "$bin" down --json >/dev/null || true
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

"$bin" up --json >/dev/null
base="http://127.0.0.1:$EKG_PORT/status"
"$bin" record --kind span --name chat --value 42 --unit ms --attrs '{"gen_ai.request.model":"small","gen_ai.usage.input_tokens":60,"gen_ai.usage.output_tokens":5,"gen_ai.input.messages":"private-input"}' >/dev/null
"$bin" ai >"$tmp/report"
grep -q '"total_tokens":65' "$tmp/report"
"$bin" search --kind span >"$tmp/spans"
if grep -q private-input "$tmp/spans"; then exit 1; fi

"$bin" monitors add --name private-source --url https://private.example/health > /dev/null
"$bin" status draft --slug public --title 'Test services' --revision 0 --components '[{"label":"API","monitor_id":1}]' >"$tmp/review"
for path in "$base" "$base.json" "$base/public" "$base/public.json"; do
    test "$(curl -sS -o /dev/null -w '%{http_code}' "$path")" = 404
done
publish_review() {
    token=$(sed -n 's/.*"review_token":"\([0-9a-f]*\)".*/\1/p' "$tmp/review")
    test "${#token}" = 64
    "$bin" status publish --revision "$1" --review-token "$token" --confirm >/dev/null
}
publish_review 1
"$bin" status update-draft --revision 2 --phase investigating --title 'Upload delay' --text 'Investigating slow uploads.' >"$tmp/review"
curl -fsS "$base/public" >"$tmp/page"
grep -q 'Test services' "$tmp/page"
if grep -q 'Upload delay' "$tmp/page"; then exit 1; fi
publish_review 3
curl -fsS "$base/public.json?project=other" >"$tmp/page"
grep -q 'Upload delay' "$tmp/page"
grep -q '"label":"API"' "$tmp/page"
if grep -Eq 'private|review_token|monitor_id|slo_id' "$tmp/page"; then exit 1; fi
"$bin" status hide --revision 4 --confirm >/dev/null
for path in "$base/public" "$base/public.json"; do
    test "$(curl -sS -o /dev/null -w '%{http_code}' "$path")" = 404
done
echo "Private AI capture, status approval and anonymous visibility verified"
