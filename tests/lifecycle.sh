#!/bin/sh
# Use isolated databases, independent of the caller's collector.
set -eu
umask 077
tmp=$(mktemp -d)
binary=${EKG_TEST_BINARY:-./ekg}
unset EKG_DB EKG_TOKEN EKG_READ_TOKEN EKG_INGEST_TOKEN EKG_ACCOUNTS EKG_ACCOUNTS_FILE EKG_ALERT_WEBHOOK EKG_ORIGIN EKG_GRPC_PORT EKG_GRPC_ORIGIN
free_port() {
    python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])'
}
mkdir -p "$tmp/user"
export HOME="$tmp/user"
export EKG_HOME="$tmp/first collector" EKG_LISTEN=127.0.0.1 EKG_PAUSE_JOBS=1 EKG_PORT="${EKG_TEST_PORT:-$(free_port)}" EKG_PROJECT=fixture
fg=
rx=
restore_port=
cleanup() {
    if test -n "$fg"; then
        kill -TERM "$fg" 2>/dev/null || true
        wait "$fg" || true
    fi
    "$binary" down --json >/dev/null || true
    EKG_HOME="$tmp/other" "$binary" down --json >/dev/null || true
    if test -n "$restore_port" && test -d "$tmp/restored"; then
        EKG_HOME="$tmp/restored" EKG_PORT="$restore_port" "$binary" down --json >/dev/null 2>&1 || true
    fi
    if test -n "$rx"; then
        kill -TERM "$rx" 2>/dev/null || true
        wait "$rx" 2>/dev/null || true
    fi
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

"$binary" start >"$tmp/log" 2>&1 &
fg=$!
curl -fs --retry 8 --retry-connrefused --retry-delay 1 "http://127.0.0.1:$EKG_PORT/healthz" | grep -q ok
if "$binary" down --json >"$tmp/refusal"; then exit 1; fi
"$binary" doctor --json | grep -q '"mode":"foreground"'
kill -KILL "$fg"
wait "$fg" 2>/dev/null || true
fg=
"$binary" status | grep -q '"listener_state":"stale"'
"$binary" status | grep -q '"action":"restart_collector"'

# Cold backup and paused restore of a due post against an ephemeral loopback receiver.
python3 -c '
import json, os, signal, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
port_file, log_file = sys.argv[1], sys.argv[2]
class Receiver(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))))
        with open(log_file, "a", encoding="utf-8") as out:
            out.write(json.dumps(body) + "\n")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b"{\"id\":\"receipt-1\"}")
    def log_message(self, *args):
        pass
for sig in (signal.SIGTERM, signal.SIGHUP):
    signal.signal(sig, lambda *_: sys.exit(0))
server = HTTPServer(("127.0.0.1", 0), Receiver)
with open(port_file + ".tmp", "w", encoding="utf-8") as out:
    out.write(str(server.server_port))
os.replace(port_file + ".tmp", port_file)
server.serve_forever()
' "$tmp/rx.port" "$tmp/rx.log" &
rx=$!
i=0
while test ! -s "$tmp/rx.port"; do
    i=$((i + 1))
    test "$i" -lt 100
    sleep 0.05
done
rx_port=$(cat "$tmp/rx.port")

printf '[{"id":"announce","network":"webhook","base":"http://127.0.0.1:%s"}]\n' "$rx_port" >"$tmp/accounts.json"
EKG_ACCOUNTS_FILE="$tmp/accounts.json" "$binary" post preview --targets announce --text 'Restored announcement' >"$tmp/preview"
token=$(sed -n 's/.*"review_token":"\([0-9a-f]*\)".*/\1/p' "$tmp/preview")
test "${#token}" = 64
EKG_ACCOUNTS_FILE="$tmp/accounts.json" "$binary" post enqueue --targets announce --text 'Restored announcement' \
    --review-token "$token" --idempotency-key restore-check --confirm >"$tmp/enqueued"
grep -q '"state":"queued"' "$tmp/enqueued"

"$binary" backup create --to "$tmp/backup" --accounts-file "$tmp/accounts.json" --json >"$tmp/created"
grep -q '"pending_posts":1' "$tmp/created"
"$binary" backup preflight --from "$tmp/backup" --json >"$tmp/preflight"
grep -q '"ready":true' "$tmp/preflight"
restore_port=$(free_port)
while test "$restore_port" = "$EKG_PORT"; do restore_port=$(free_port); done
"$binary" backup restore --from "$tmp/backup" --to "$tmp/restored" --port "$restore_port" --json >"$tmp/restore"
grep -q '"restore_hold":true' "$tmp/restore"
grep -q '"jobs_paused":true' "$tmp/restore"

unset EKG_PAUSE_JOBS
restored() {
    EKG_HOME="$tmp/restored" EKG_PORT="$restore_port" \
        EKG_ACCOUNTS_FILE="$tmp/restored/restored-config/accounts.json" "$@"
}
if restored env EKG_PAUSE_JOBS=0 "$binary" up --json >"$tmp/live-refusal" 2>&1; then exit 1; fi
restored "$binary" up --json >"$tmp/rehearsal-up"
grep -q '"jobs_paused":true' "$tmp/rehearsal-up"
restored "$binary" doctor --json | grep -q '"jobs_paused":true'
restored "$binary" posts >"$tmp/review-posts"
grep -q '"state":"queued"' "$tmp/review-posts"
grep -q '"attempts":0' "$tmp/review-posts"
restored "$binary" post receipts | grep -q '"count":0'
restored "$binary" backup cutover --json >"$tmp/cutover-preview"
grep -q '"hold_active":true' "$tmp/cutover-preview"
grep -q '"pending_posts":1' "$tmp/cutover-preview"
if restored "$binary" backup cutover --confirm --json >"$tmp/cutover-running" 2>&1; then exit 1; fi
restored "$binary" down --json | grep -q '"action":"stopped"'
test ! -s "$tmp/rx.log"

restored "$binary" backup cutover --confirm --json >"$tmp/cutover"
grep -q '"hold_active":false' "$tmp/cutover"
grep -q '"cutover_ready":true' "$tmp/cutover"
restored env EKG_PAUSE_JOBS=0 "$binary" up --json >"$tmp/live-up"
grep -q '"jobs_paused":false' "$tmp/live-up"
i=0
while ! restored "$binary" posts >"$tmp/sent" || ! grep -q '"state":"sent"' "$tmp/sent"; do
    i=$((i + 1))
    test "$i" -lt 100
    sleep 0.1
done
grep -q '"remote_id":"receipt-1"' "$tmp/sent"
grep -q '"attempts":1' "$tmp/sent"
restored "$binary" post receipts | grep -q '"remote_id":"receipt-1"'
restored "$binary" down --json | grep -q '"action":"stopped"'
test "$(wc -l < "$tmp/rx.log" | tr -d ' ')" = 1
grep -q 'Restored announcement' "$tmp/rx.log"
echo "Collector lifecycle and paused restore verified"
