#!/bin/sh
# Use isolated databases, independent of the caller's collector.
set -eu
umask 077
tmp=$(mktemp -d)
binary=${EKG_TEST_BINARY:-./ekg}
unset EKG_RETENTION_DAYS EKG_DB EKG_TOKEN EKG_READ_TOKEN EKG_INGEST_TOKEN EKG_ACCOUNTS EKG_ACCOUNTS_FILE EKG_ALERT_WEBHOOK EKG_ORIGIN EKG_GRPC_PORT EKG_GRPC_ORIGIN
free_port() {
    python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])'
}
mkdir -p "$tmp/user"
export HOME="$tmp/user"
export EKG_HOME="$tmp/first collector" EKG_LISTEN=127.0.0.1 EKG_PAUSE_JOBS=1 EKG_PORT="${EKG_TEST_PORT:-$(free_port)}" EKG_PROJECT=fixture
fg=
cleanup() {
    if test -n "$fg"; then
        kill -TERM "$fg" 2>/dev/null || true
        wait "$fg" || true
    fi
    "$binary" down --json >/dev/null || true
    EKG_HOME="$tmp/other" "$binary" down --json >/dev/null || true
    rm -rf "$tmp"
}
trap cleanup EXIT
trap 'exit 1' HUP INT TERM
"$binary" init --json >"$tmp/setup"
grep -q '"start_command":' "$tmp/setup"
"$binary" status | grep -q '"http_running":false'
if "$binary" doctor --json >"$tmp/status"; then exit 1; fi

"$binary" up --json >"$tmp/a" &
a=$!
"$binary" up --json >"$tmp/b" &
b=$!
wait "$a"
wait "$b"
grep -q '"action":"started"' "$tmp/a" "$tmp/b"
grep -q '"action":"already_running"' "$tmp/a" "$tmp/b"
"$binary" doctor --json | grep -q '"same_database":true'
"$binary" status | grep -q '"http_running":true'
EKG_PAUSE_JOBS=0 "$binary" up --json | grep -q '"jobs_paused":true'
EKG_PAUSE_JOBS=0 "$binary" status | grep -q '"jobs_paused":true'
EKG_ORIGIN=https://example.com "$binary" doctor --json | grep -q "\"collector\":\"http://127.0.0.1:$EKG_PORT\""
"$binary" record --kind event --name first-run > /dev/null
EKG_HOME="$tmp/other" "$binary" status | grep -q '"listener_state":"port_occupied"'
other_port=$(free_port)
EKG_PORT=$other_port "$binary" status | grep -q '"listener_state":"different_port"'
if EKG_HOME="$tmp/other" "$binary" up --json >"$tmp/other-status"; then exit 1; fi
if EKG_PORT=$other_port "$binary" up --json >"$tmp/other-port"; then exit 1; fi
EKG_HOME="$tmp/other" "$binary" down --json | grep -q 'already_stopped'
"$binary" doctor --json >/dev/null
"$binary" down --json | grep -q '"action":"stopped"'
"$binary" down --json | grep -q 'already_stopped'
"$binary" up --json | grep -q '"action":"started"'
"$binary" search --kind event | grep -q 'first-run'
"$binary" down --json | grep -q '"action":"stopped"'

old=$(( ($(date +%s) - 2 * 86400) * 1000 ))
"$binary" record --kind event --name past-retention --at-ms "$old" >/dev/null
"$binary" search --kind event --range 7d | grep -q 'past-retention'
EKG_PAUSE_JOBS=0 EKG_RETENTION_DAYS=1 "$binary" start >"$tmp/log" 2>&1 &
fg=$!
curl -fs --retry 8 --retry-connrefused --retry-delay 1 "http://127.0.0.1:$EKG_PORT/healthz" | grep -q ok
if "$binary" down --json >"$tmp/refusal"; then exit 1; fi
"$binary" doctor --json | grep -q '"mode":"foreground"'
for attempt in 1 2 3 4 5; do
    "$binary" search --kind event --range 7d >"$tmp/events"
    if ! grep -q 'past-retention' "$tmp/events"; then break; fi
    if test "$attempt" = 5; then cat "$tmp/log" >&2; exit 1; fi
    sleep 1
done
grep -q 'first-run' "$tmp/events"
kill -KILL "$fg"
wait "$fg" 2>/dev/null || true
fg=
"$binary" status | grep -q '"listener_state":"stale"'
"$binary" status | grep -q '"action":"restart_collector"'
echo "Collector lifecycle verified"
