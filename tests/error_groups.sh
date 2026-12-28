#!/bin/sh
# End-to-end verification of reversible project-scoped error grouping across CLI, HTTP, MCP and dashboard.
set -eu
umask 077
tmp=$(mktemp -d)
bin=${EKG_TEST_BINARY:-./ekg}
unset EKG_DB EKG_TOKEN EKG_READ_TOKEN EKG_INGEST_TOKEN EKG_ACCOUNTS EKG_ACCOUNTS_FILE EKG_ALERT_WEBHOOK EKG_ORIGIN
export EKG_HOME="$tmp" EKG_PROJECT=shop EKG_LISTEN=127.0.0.1 EKG_PAUSE_JOBS=1 EKG_PORT="${EKG_TEST_PORT:-19675}"
cleanup() {
    "$bin" down --json >/dev/null || true
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM

"$bin" up --json >/dev/null
base="http://127.0.0.1:$EKG_PORT"
api="$base/api"
owner=$("$bin" key owner)
reader=$("$bin" key reader)
ingest=$("$bin" key ingest)
now=$(date +%s)
t1=$(( (now - 120) * 1000 ))
t2=$(( (now - 90) * 1000 ))

tr1="11111111111111111111111111111111"
sp1="1111111111111111"
tr2="22222222222222222222222222222222"
sp2="2222222222222222"
tr3="33333333333333333333333333333333"
sp3="3333333333333333"
tr_other="44444444444444444444444444444444"
sp_other="4444444444444444"

post_event() {
    curl -fsS --max-time 20 -H "Authorization: Bearer $ingest" -H 'Content-Type: application/json' \
        --data "$2" "$api/events?project=$1" >/dev/null
}

# 1. Ingest two related error groups in project "shop" and one unrelated group in project "other".
post_event shop "{\"kind\":\"span\",\"source\":\"checkout\",\"name\":\"POST /pay\",\"level\":\"error\",\"value\":45,\"at_ms\":$t1,\"trace_id\":\"$tr1\",\"span_id\":\"$sp1\",\"attrs\":{\"service.version\":\"1.0\",\"deployment.environment.name\":\"production\",\"otel.span.kind\":2,\"otel.status\":{\"code\":2},\"exception.type\":\"TimeoutError\",\"exception.message\":\"gateway timeout in legacy handler\"}}"
post_event shop "{\"kind\":\"span\",\"source\":\"checkout\",\"name\":\"POST /pay\",\"level\":\"error\",\"value\":52,\"at_ms\":$t2,\"trace_id\":\"$tr2\",\"span_id\":\"$sp2\",\"attrs\":{\"service.version\":\"2.0\",\"deployment.environment.name\":\"production\",\"otel.span.kind\":2,\"otel.status\":{\"code\":2},\"exception.type\":\"UpstreamTimeout\",\"exception.message\":\"payment client deadline exceeded\"}}"
post_event other "{\"kind\":\"span\",\"source\":\"checkout\",\"name\":\"POST /pay\",\"level\":\"error\",\"value\":30,\"at_ms\":$t1,\"trace_id\":\"$tr_other\",\"span_id\":\"$sp_other\",\"attrs\":{\"service.version\":\"1.0\",\"deployment.environment.name\":\"production\",\"otel.span.kind\":2,\"otel.status\":{\"code\":2},\"exception.type\":\"TimeoutError\",\"exception.message\":\"unrelated project failure\"}}"

"$bin" issues --project shop >"$tmp/before_shop"
"$bin" issues --project other >"$tmp/before_other"
python3 - "$tmp/before_shop" "$tmp/before_other" "$tr1" "$tr2" >"$tmp/keys" <<'PY'
import json, sys
shop = json.load(open(sys.argv[1]))["items"]
other = json.load(open(sys.argv[2]))["items"]
assert len(shop) == 2, shop
assert len(other) == 1, other
by_trace = {item["trace_id"]: item for item in shop}
k1 = by_trace[sys.argv[3]]["issue_key"]
k2 = by_trace[sys.argv[4]]["issue_key"]
k_other = other[0]["issue_key"]
assert k1 != k2 and len(k1) == 64 and len(k2) == 64
print(k1)
print(k2)
print(k_other)
PY
k1=$(sed -n '1p' "$tmp/keys")
k2=$(sed -n '2p' "$tmp/keys")
k_other=$(sed -n '3p' "$tmp/keys")

# 2. Cross-project combine must be refused.
if "$bin" issue combine-preview --project shop --issue-keys "$k1,$k_other" >"$tmp/cross_err" 2>&1; then
    exit 1
fi

# 3. Preview combine via HTTP (reader key) and verify counts, traces, alerts, ownership and review_token.
curl -fsS --max-time 20 -H "Authorization: Bearer $reader" -H 'Content-Type: application/json' \
    --data "{\"project\":\"shop\",\"issue_keys\":[\"$k1\",\"$k2\"],\"primary_issue_key\":\"$k1\",\"note\":\"Same timeout defect\"}" \
    "$api/tools/ekg_issue_combine_preview" >"$tmp/combine_preview"
token=$(python3 - "$tmp/combine_preview" "$k1" "$k2" "$tr1" "$tr2" <<'PY'
import json, sys
p = json.load(open(sys.argv[1]))
k1, k2, tr1, tr2 = sys.argv[2:6]
assert p["preview"] is True
assert p["project"] == "shop" and p["source"] == "checkout"
assert p["primary_issue_key"] == k1
assert p["member_issue_keys"] == [k2]
assert p["combined_window_occurrences"] == 2
assert p["combined_distinct_traces"] == 2
assert p["resulting_state"] == "open"
assert "alerts" in p and "duplicate_suppression" in p["alerts"]
assert "ownership_note" in p and "checkout" in p["ownership_note"]
traces = {s["trace_id"] for s in p["sample_traces"]}
assert {tr1, tr2}.issubset(traces), traces
assert len(p["review_token"]) == 64
print(p["review_token"])
PY
)

# Guarded confirm checks: missing confirm, wrong review_token, and reader write must fail.
if "$bin" issue combine --project shop --issue-keys "$k1,$k2" --primary-issue-key "$k1" --note "Same timeout defect" --review-token "$token" >"$tmp/guard1" 2>&1; then
    exit 1
fi
if "$bin" issue combine --project shop --issue-keys "$k1,$k2" --primary-issue-key "$k1" --note "Same timeout defect" --review-token "0000000000000000000000000000000000000000000000000000000000000000" --confirm >"$tmp/guard2" 2>&1; then
    exit 1
fi
code=$(curl -sS -o "$tmp/reader_write" -w '%{http_code}' -H "Authorization: Bearer $reader" -H 'Content-Type: application/json' \
    --data "{\"project\":\"shop\",\"issue_keys\":[\"$k1\",\"$k2\"],\"primary_issue_key\":\"$k1\",\"note\":\"Same timeout defect\",\"review_token\":\"$token\",\"confirm\":true}" \
    "$api/tools/ekg_issue_combine")
test "$code" = 400 || test "$code" = 403
grep -qi 'owner access' "$tmp/reader_write"

# 4. Confirm combine via CLI and inspect combined state across issues, detail, service diagnosis, releases, span inspect and dashboard.
"$bin" issue combine --project shop --issue-keys "$k1,$k2" --primary-issue-key "$k1" \
    --note "Same timeout defect" --review-token "$token" --confirm >"$tmp/combined_rec"
cid=$(python3 - "$tmp/combined_rec" "$k1" "$k2" <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
assert r["combine_id"] > 0
assert r["primary_issue_key"] == sys.argv[2]
assert r["member_issue_keys"] == [sys.argv[3]]
print(r["combine_id"])
PY
)

"$bin" issues --project shop >"$tmp/after_combine_issues"
"$bin" issue detail --project shop --issue-key "$k1" >"$tmp/after_combine_detail"
"$bin" issue detail --project shop --issue-key "$k2" >"$tmp/after_combine_member_redirect"
"$bin" diagnose service --project shop --source checkout >"$tmp/after_combine_svc"
"$bin" inspect span --project shop --trace-id "$tr2" --span-id "$sp2" >"$tmp/after_combine_span"
"$bin" issues --project other >"$tmp/after_combine_other"
python3 - "$tmp/after_combine_issues" "$tmp/after_combine_detail" "$tmp/after_combine_member_redirect" "$tmp/after_combine_svc" "$tmp/after_combine_span" "$tmp/after_combine_other" "$k1" "$k2" "$tr1" "$tr2" <<'PY'
import json, sys
issues = json.load(open(sys.argv[1]))["items"]
detail = json.load(open(sys.argv[2]))
redirect = json.load(open(sys.argv[3]))
svc = json.load(open(sys.argv[4]))
span = json.load(open(sys.argv[5]))
other = json.load(open(sys.argv[6]))["items"]
k1, k2, tr1, tr2 = sys.argv[7:11]
assert len(issues) == 1 and issues[0]["issue_key"] == k1 and issues[0]["count"] == 2 and issues[0]["traces"] == 2 and issues[0]["merged_members"] == 1
assert detail["occurrences"] == 2 and detail["distinct_traces"] == 2
assert {s["trace_id"] for s in detail["samples"]} == {tr1, tr2}
assert {m["issue_key"] for m in detail["combined_members"]} == {k1, k2}
assert any(h["kind"] == "combine" for h in detail["history"])
assert redirect["issue_key"] == k1 and redirect["resolved_from_key"] == k2
assert len(svc["recent_errors"]) == 1 and svc["recent_errors"][0]["issue_key"] == k1 and svc["recent_errors"][0]["count"] == 2
assert span["issue_key"] == k1 and span["original_issue_key"] == k2
assert len(other) == 1 and other[0]["count"] == 1
PY

# Verify dashboard HTML shows combined state and undo preview affordance.
curl -fsS -c "$tmp/cookies" -d "token=$owner" "$base/login" >/dev/null
curl -fsS -b "$tmp/cookies" "$base/issues?project=shop" >"$tmp/html_list"
grep -q '+1 combined' "$tmp/html_list"
curl -fsS -b "$tmp/cookies" "$base/issues?project=shop&issue_key=$k1" >"$tmp/html_detail"
grep -q 'Combined fingerprints' "$tmp/html_detail"
grep -q 'Preview undo' "$tmp/html_detail"

# 5. Resolve combined group, then ingest a new arrival matching merged member k2 -> combined group regresses.
"$bin" issue change --project shop --issue-key "$k1" --action resolve >/dev/null
t3=$(python3 -c 'import time; time.sleep(0.05); print(int(time.time() * 1000))')
post_event shop "{\"kind\":\"span\",\"source\":\"checkout\",\"name\":\"POST /pay\",\"level\":\"error\",\"value\":61,\"at_ms\":$t3,\"trace_id\":\"$tr3\",\"span_id\":\"$sp3\",\"attrs\":{\"service.version\":\"2.0\",\"deployment.environment.name\":\"production\",\"otel.span.kind\":2,\"otel.status\":{\"code\":2},\"exception.type\":\"UpstreamTimeout\",\"exception.message\":\"payment client deadline exceeded\"}}"

"$bin" issues --project shop --state all >"$tmp/after_arrival_issues"
"$bin" issue detail --project shop --issue-key "$k1" >"$tmp/after_arrival_detail"
python3 - "$tmp/after_arrival_issues" "$tmp/after_arrival_detail" "$k1" "$tr1" "$tr2" "$tr3" <<'PY'
import json, sys
issues = json.load(open(sys.argv[1]))["items"]
detail = json.load(open(sys.argv[2]))
k1, tr1, tr2, tr3 = sys.argv[3:7]
assert len(issues) == 1 and issues[0]["issue_key"] == k1 and issues[0]["count"] == 3 and issues[0]["traces"] == 3
assert detail["state"] == "regressed" and detail["occurrences"] == 3 and detail["distinct_traces"] == 3
assert {s["trace_id"] for s in detail["samples"]} == {tr1, tr2, tr3}
assert any(h["kind"] == "regression" and h["trace_id"] == tr3 for h in detail["history"]), detail["history"]
PY

# 6. Preview undo and confirm undo; verify counts, preserved states, history and trace links on both restored groups.
"$bin" issue uncombine-preview --project shop --combine-id "$cid" --note "Split after fix" >"$tmp/undo_preview"
undo_token=$(python3 - "$tmp/undo_preview" "$k1" "$k2" <<'PY'
import json, sys
p = json.load(open(sys.argv[1]))
k1, k2 = sys.argv[2:4]
assert p["preview"] is True and p["before_window_occurrences"] == 3
by_key = {g["issue_key"]: g for g in p["after_groups"]}
assert by_key[k1]["window_occurrences"] == 1 and by_key[k1]["restored_state"] == "resolved"
assert by_key[k2]["window_occurrences"] == 2 and by_key[k2]["restored_state"] == "open"
assert len(p["review_token"]) == 64
print(p["review_token"])
PY
)
"$bin" issue uncombine --project shop --combine-id "$cid" \
    --note "Split after fix" --review-token "$undo_token" --confirm >/dev/null

"$bin" issues --project shop --state all >"$tmp/after_undo_issues"
"$bin" issue detail --project shop --issue-key "$k1" >"$tmp/after_undo_k1"
"$bin" issue detail --project shop --issue-key "$k2" >"$tmp/after_undo_k2"
"$bin" issue combines --project shop --state undone >"$tmp/after_undo_audit"
"$bin" inspect span --project shop --trace-id "$tr2" --span-id "$sp2" >"$tmp/after_undo_span"
python3 - "$tmp/after_undo_issues" "$tmp/after_undo_k1" "$tmp/after_undo_k2" "$tmp/after_undo_audit" "$tmp/after_undo_span" "$k1" "$k2" "$tr1" "$tr2" "$tr3" <<'PY'
import json, sys
issues = json.load(open(sys.argv[1]))["items"]
d1 = json.load(open(sys.argv[2]))
d2 = json.load(open(sys.argv[3]))
audits = json.load(open(sys.argv[4]))["items"]
span = json.load(open(sys.argv[5]))
k1, k2, tr1, tr2, tr3 = sys.argv[6:11]
assert len(issues) == 2
by_key = {i["issue_key"]: i for i in issues}
assert by_key[k1]["count"] == 1 and by_key[k1]["state"] == "resolved" and by_key[k1]["merged_members"] == 0
assert by_key[k2]["count"] == 2 and by_key[k2]["state"] == "open" and by_key[k2]["merged_members"] == 0
assert d1["occurrences"] == 1 and {s["trace_id"] for s in d1["samples"]} == {tr1}
assert d1["combined_members"] == []
assert any(h["kind"] == "combine" for h in d1["history"]) and any(h["kind"] == "uncombine" for h in d1["history"])
assert d2["occurrences"] == 2 and {s["trace_id"] for s in d2["samples"]} == {tr2, tr3}
assert any(h["kind"] == "combine" for h in d2["history"]) and any(h["kind"] == "uncombine" for h in d2["history"])
assert len(audits) == 1 and audits[0]["active"] is False and audits[0]["undone_ms"] > 0
assert span["issue_key"] == k2 and span["original_issue_key"] == k2
PY

# 7. Exercise read-only MCP stdio profile for combine audit & preview.
printf '%s\n%s\n%s\n' \
    '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"test","version":"1"}}}' \
    "{\"jsonrpc\":\"2.0\",\"id\":2,\"method\":\"tools/call\",\"params\":{\"name\":\"ekg_issue_combines\",\"arguments\":{\"project\":\"shop\",\"state\":\"all\"}}}" \
    "{\"jsonrpc\":\"2.0\",\"id\":3,\"method\":\"tools/call\",\"params\":{\"name\":\"ekg_issue_combine_preview\",\"arguments\":{\"project\":\"shop\",\"issue_keys\":[\"$k1\",\"$k2\"]}}}" \
    | "$bin" mcp --read-only --profile observe >"$tmp/mcp_out"
grep -q 'Same timeout defect' "$tmp/mcp_out"
grep -q 'review_token' "$tmp/mcp_out"

echo "Reversible error grouping verified across CLI, HTTP, MCP and dashboard"
