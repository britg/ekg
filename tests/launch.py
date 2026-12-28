"""Send a real trace, ask a reader agent about it, then deliver a reviewed post locally."""
import gzip
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import ProxyHandler, Request, build_opener


class Destination(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.received.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"id":"receipt-1"}')


def interrupted(signum, frame):
    raise SystemExit(128 + signum)


signal.signal(signal.SIGTERM, interrupted)
signal.signal(signal.SIGHUP, interrupted)
binary = shutil.which(os.getenv("EKG_TEST_BINARY", "./ekg"))
if not binary:
    raise SystemExit("Build ekg or set EKG_TEST_BINARY first.")
with tempfile.TemporaryDirectory() as home, HTTPServer(("127.0.0.1", 0), Destination) as site:
    site.received = []
    site.timeout = 15
    destination = {"id": "news", "network": "webhook", "base": f"http://127.0.0.1:{site.server_port}"}
    env = dict(PATH=os.environ["PATH"], HOME=home, EKG_HOME=home, EKG_PROJECT="shop",
               EKG_LISTEN="127.0.0.1", EKG_PORT=os.getenv("EKG_TEST_PORT", "19675"),
               EKG_ACCOUNTS=json.dumps([destination]))

    def run(*args, stdin=None):
        return subprocess.check_output([binary, *args], env=env, input=stdin, text=True, timeout=20).strip()

    try:
        run("up", "--json")
        run("record", "--kind", "span", "--name", "synthetic", "--trace-id", "11223344" * 4, "--span-id", "55667788" * 2, "--value", "5")
        pre = json.loads(run("status"))
        assert not pre["steps"]["trace"]["verified"] and pre["steps"]["trace"]["span_count"] == 0
        cal = os.path.join(home, "calendar.csv")
        with open(cal, "w", encoding="utf-8") as handle:
            handle.write(
                "row_id,targets,local_time,timezone,campaign,text\n"
                "pre,news,2026-03-07 09:00,America/Chicago,spring,Before DST\n"
                "gap,news,2026-03-08 02:30,America/Chicago,spring,Skipped hour\n"
                "bad,ghost,2026-03-07 09:00,America/Nowhere,spring,\n"
                "dup,news,2026-03-09 09:00,America/Chicago,spring,After DST\n"
                "dup2,news,2026-03-09 10:00,America/New_York,spring,Collides\n"
            )
        prev = json.loads(run("calendar", "import-preview", "--project", "cal", "--file", cal))
        errs = {r["row"]: {e["code"] for e in r["errors"]} for r in prev["rows"]}
        assert prev["valid_rows"] == 1 and prev["invalid_rows"] == 4 and not prev["can_import"]
        assert "dst_nonexistent" in errs[2] and {"invalid_timezone", "invalid_destination", "missing_text"} <= errs[3]
        assert "file_collision" in errs[4] and "file_collision" in errs[5]
        assert json.loads(run("posts", "--project", "cal"))["count"] == 0
        assert subprocess.run([binary, "calendar", "import", "--project", "cal", "--file", cal,
                               "--review-token", prev["review_token"], "--confirm"], env=env, capture_output=True).returncode != 0
        part = json.loads(run("calendar", "import", "--project", "cal", "--file", cal,
                              "--review-token", prev["review_token"], "--skip-invalid", "--confirm"))
        assert part["created_count"] == 1 and part["skipped_invalid_rows"] == 4 and part["queued_count"] == 0
        with open(cal, "w", encoding="utf-8") as handle:
            handle.write(
                "row_id,targets,local_time,timezone,campaign,text\n"
                "pre,news,2026-03-07 09:00,America/Chicago,spring,Before DST\n"
                "gap,news,2026-03-08 09:00,America/Chicago,spring,Fixed DST\n"
                "fall,news,2026-11-01T01:30:00-05:00,,autumn,Explicit offset\n"
            )
        fixed = json.loads(run("calendar", "import-preview", "--project", "cal", "--file", cal, "--timezone", "UTC"))
        assert fixed["can_import"] and fixed["drafts_already_imported"] == 1 and fixed["drafts_to_create"] == 2
        assert fixed["rows"][1]["scheduled_at"] == "2026-03-08T14:00:00Z" and fixed["rows"][2]["scheduled_at"] == "2026-11-01T06:30:00Z"
        imp = json.loads(run("calendar", "import", "--project", "cal", "--file", cal, "--timezone", "UTC",
                             "--review-token", fixed["review_token"], "--confirm"))
        rep = json.loads(run("calendar", "import", "--project", "cal", "--file", cal, "--timezone", "UTC",
                             "--review-token", fixed["review_token"], "--confirm"))
        assert imp["created_count"] == 2 and rep["idempotent_replay"] and rep["created_count"] == 0
        assert json.loads(run("posts", "--project", "cal", "--state", "draft"))["count"] == 3
        assert json.loads(run("posts", "--project", "cal", "--state", "queued"))["count"] == 0 and not site.received

        now = time.time_ns()
        span = {"traceId": "abc12345" * 4, "spanId": "def67890" * 2, "kind": 2, "name": "GET /shop",
                "startTimeUnixNano": str(now - 10_000_000), "endTimeUnixNano": str(now)}
        payload = {"resourceSpans": [{"scopeSpans": [{"spans": [span]}]}]}
        headers = {"Authorization": "Bearer " + run("key", "ingest"), "Content-Type": "application/json"}
        headers["Content-Encoding"] = "gzip"
        request = Request(f"http://127.0.0.1:{env['EKG_PORT']}/v1/traces/", gzip.compress(json.dumps(payload).encode()), headers)
        with build_opener(ProxyHandler({})).open(request, timeout=5) as response:
            assert response.status == 200

        messages = [
            {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18",
             "capabilities": {}, "clientInfo": {"name": "shop", "version": "1"}}},
            {"method": "notifications/initialized"},
            {"id": 2, "method": "tools/call", "params": {"name": "ekg_diagnose", "arguments": {"project": "shop"}}},
            {"id": 3, "method": "tools/list"},
            {"id": 4, "method": "tools/call", "params": {"name": "ekg_setup_status", "arguments": {"project": "shop"}}},
        ]
        stdin = "".join(json.dumps({"jsonrpc": "2.0", **msg}) + "\n" for msg in messages)
        replies = run("mcp", "--profile", "pulse", "--read-only", stdin=stdin)
        results = {r["id"]: r["result"] for r in map(json.loads, replies.splitlines()) if "id" in r}
        assert json.loads(results[2]["content"][0]["text"])["requests"] == 2
        assert "ekg_post_enqueue" not in {tool["name"] for tool in results[3]["tools"]}
        setup = json.loads(results[4]["content"][0]["text"])
        assert setup["steps"]["trace"]["verified"] and setup["steps"]["trace"]["span_count"] == 1
        assert setup["steps"]["trace"]["transport"] == "http/json"
        assert not setup["next_step"]["available_here"] and setup["next_step"]["tool"] == ""

        due = str(int(time.time() * 1000) + 2500)
        post = ["--targets", "news", "--text", "The shop is open", "--due-ms", due]
        review = json.loads(run("post", "preview", *post))["items"][0]
        assert not json.loads(run("posts"))["items"]
        send = ["post", "enqueue", *post, "--review-token", review["review_token"],
                "--idempotency-key", "shop-opening", "--confirm"]
        first = json.loads(run(*send))["items"][0]
        assert json.loads(run(*send))["items"][0]["id"] == first["id"]
        site.handle_request()
        assert [item["text"] for item in site.received] == ["The shop is open"]
        deadline = time.monotonic() + 5
        while True:
            receipt, = json.loads(run("posts"))["items"]
            if receipt["state"] == "sent" or time.monotonic() >= deadline:
                break
            time.sleep(0.1)
        assert receipt["remote_id"] == "receipt-1" and receipt["attempts"] == 1
        assert receipt["sent_ms"] >= int(due)
        print("OTLP trace, read-only MCP diagnosis and scheduled delivery verified")
    finally:
        subprocess.run([binary, "down", "--json"], env=env, timeout=20,
                       stdout=subprocess.DEVNULL, check=sys.exc_info()[0] is None)
