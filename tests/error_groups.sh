#!/bin/sh
# End-to-end public CLI journey for reversible project-scoped error group combining.
set -eu
umask 077
tmp=$(mktemp -d)
bin=${EKG_TEST_BINARY:-./ekg}
unset EKG_DB EKG_TOKEN EKG_READ_TOKEN EKG_INGEST_TOKEN EKG_ACCOUNTS EKG_ACCOUNTS_FILE EKG_ALERT_WEBHOOK EKG_ORIGIN
export EKG_HOME="$tmp" EKG_PROJECT=shop EKG_PAUSE_JOBS=1
trap 'rm -rf "$tmp"' EXIT
trap 'exit 1' HUP INT TERM

t1=$(( ($(date +%s) - 90) * 1000 ))
t2=$(( t1 + 10000 ))
tr1="11111111111111111111111111111111"; tr2="22222222222222222222222222222222"; tr3="33333333333333333333333333333333"

"$bin" record --project shop --kind span --source checkout --name "POST /pay" --level error --value 45 --at-ms "$t1" --trace-id "$tr1" --span-id 1111111111111111 --attrs '{"service.version":"1.0","deployment.environment.name":"production","otel.span.kind":2,"otel.status":{"code":2},"exception.type":"TimeoutError","exception.message":"legacy gateway timeout"}' >/dev/null
"$bin" record --project shop --kind span --source checkout --name "POST /pay" --level error --value 52 --at-ms "$t2" --trace-id "$tr2" --span-id 2222222222222222 --attrs '{"service.version":"2.0","deployment.environment.name":"production","otel.span.kind":2,"otel.status":{"code":2},"exception.type":"UpstreamTimeout","exception.message":"payment deadline exceeded"}' >/dev/null
"$bin" record --project other --kind span --source checkout --name "POST /pay" --level error --value 30 --at-ms "$t1" --trace-id 44444444444444444444444444444444 --span-id 4444444444444444 --attrs '{"service.version":"1.0","deployment.environment.name":"production","otel.span.kind":2,"otel.status":{"code":2},"exception.type":"TimeoutError","exception.message":"other project error"}' >/dev/null

k1=$("$bin" issues --project shop | python3 -c "import json,sys; d={i['trace_id']:i['issue_key'] for i in json.load(sys.stdin)['items']}; assert len(d)==2; print(d['$tr1'])")
k2=$("$bin" issues --project shop | python3 -c "import json,sys; d={i['trace_id']:i['issue_key'] for i in json.load(sys.stdin)['items']}; print(d['$tr2'])")
ko=$("$bin" issues --project other | python3 -c "import json,sys; print(json.load(sys.stdin)['items'][0]['issue_key'])")

if "$bin" issue combine-preview --project shop --issue-keys "$k1,$ko" >/dev/null 2>&1; then exit 1; fi
tok=$("$bin" issue combine-preview --project shop --issue-keys "$k1,$k2" --primary-issue-key "$k1" --note "Same timeout" | python3 -c 'import json,sys; p=json.load(sys.stdin); assert p["preview"] and p["combined_window_occurrences"]==2 and p["combined_distinct_traces"]==2; print(p["review_token"])')
if "$bin" issue combine --project shop --issue-keys "$k1,$k2" --primary-issue-key "$k1" --note "Same timeout" --review-token "$tok" >/dev/null 2>&1; then exit 1; fi
cid=$("$bin" issue combine --project shop --issue-keys "$k1,$k2" --primary-issue-key "$k1" --note "Same timeout" --review-token "$tok" --confirm | python3 -c 'import json,sys; print(json.load(sys.stdin)["combine_id"])')

"$bin" issues --project shop | python3 -c "import json,sys; xs=json.load(sys.stdin)['items']; assert len(xs)==1 and xs[0]['issue_key']=='$k1' and xs[0]['count']==2 and xs[0]['traces']==2"
"$bin" issue change --project shop --issue-key "$k1" --action resolve >/dev/null
python3 -c 'import time; time.sleep(0.05)'
"$bin" record --project shop --kind span --source checkout --name "POST /pay" --level error --value 61 --trace-id "$tr3" --span-id 3333333333333333 --attrs '{"service.version":"2.0","deployment.environment.name":"production","otel.span.kind":2,"otel.status":{"code":2},"exception.type":"UpstreamTimeout","exception.message":"payment deadline exceeded"}' >/dev/null
"$bin" issue detail --project shop --issue-key "$k1" | python3 -c "import json,sys; d=json.load(sys.stdin); assert d['state']=='regressed' and d['occurrences']==3 and {s['trace_id'] for s in d['samples']}=={'$tr1','$tr2','$tr3'}"

utok=$("$bin" issue uncombine-preview --project shop --combine-id "$cid" --note "Split after fix" | python3 -c "import json,sys; p=json.load(sys.stdin); g={x['issue_key']:x for x in p['after_groups']}; assert g['$k1']['window_occurrences']==1 and g['$k2']['window_occurrences']==2; print(p['review_token'])")
"$bin" issue uncombine --project shop --combine-id "$cid" --note "Split after fix" --review-token "$utok" --confirm >/dev/null
"$bin" issues --project shop --state all | python3 -c "import json,sys; g={x['issue_key']:x for x in json.load(sys.stdin)['items']}; assert g['$k1']['count']==1 and g['$k1']['state']=='resolved' and g['$k2']['count']==2 and g['$k2']['state']=='open'"
"$bin" issue detail --project shop --issue-key "$k2" | python3 -c "import json,sys; d=json.load(sys.stdin); assert {s['trace_id'] for s in d['samples']}=={'$tr2','$tr3'} and any(h['kind']=='uncombine' for h in d['history'])"
"$bin" issues --project other | python3 -c 'import json,sys; assert len(json.load(sys.stdin)["items"])==1'
echo "Reversible error grouping CLI journey verified"
