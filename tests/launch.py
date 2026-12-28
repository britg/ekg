"""Send a real trace, ask a reader agent about it, then deliver a reviewed post locally."""
import base64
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
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener


PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+ip1sAAAAASUVORK5CYII="
)


class Destination(BaseHTTPRequestHandler):
    def do_POST(self):
        self.server.received.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"id":"receipt-1"}')


def interrupted(signum, frame):
    raise SystemExit(128 + signum)


def api_post(url, token, body):
    req = Request(
        url,
        json.dumps(body).encode(),
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    opener = build_opener(ProxyHandler({}))
    try:
        with opener.open(req, timeout=5) as res:
            return res.status, json.loads(res.read().decode())
    except HTTPError as err:
        return err.code, json.loads(err.read().decode())


def verify_calendar_import(binary, env, home, site):
    def run(*args, stdin=None):
        return subprocess.check_output([binary, *args], env=env, input=stdin, text=True, timeout=20).strip()

    def run_fail(*args):
        proc = subprocess.run([binary, *args], env=env, text=True, capture_output=True, timeout=20)
        assert proc.returncode != 0, f"Expected failure for {args}, got 0: {proc.stdout}"
        return json.loads(proc.stdout)

    png_path = os.path.join(home, "pixel.png")
    with open(png_path, "wb") as f:
        f.write(PNG_1X1)
    asset = json.loads(run("media", "add", png_path, "--project", "cal"))["reference"]
    assert asset.startswith("asset:")

    bad_csv = os.path.join(home, "calendar.csv")
    with open(bad_csv, "w", encoding="utf-8") as f:
        f.write(
            "row_id,targets,local_time,timezone,campaign,text,media\n"
            f"before-dst,\"news,updates\",2026-03-07 09:00,America/Chicago,spring,Before DST,{asset}\n"
            "dst-gap,news,2026-03-08 02:30,America/Chicago,spring,Skipped hour,\n"
            "after-dst,news,2026-03-09 09:00,America/Chicago,spring,After DST,\n"
            "bad-row,ghost,2026-03-10 09:00,America/Nowhere,spring,Broken row,asset:0000000000000000000000000000000000000000000000000000000000000000\n"
            "dst-ambig,news,2026-11-01 01:30,America/Chicago,autumn,Repeated hour,\n"
            "tz-collision,news,2026-03-09 10:00,America/New_York,spring,Collides across zones,\n"
            "bad-media,updates,2026-03-10 10:00,UTC,spring,Missing asset,asset:0000000000000000000000000000000000000000000000000000000000000000\n"
        )

    preview = json.loads(run("calendar", "import-preview", "--project", "cal", "--file", bad_csv))
    assert preview["format"] == "csv"
    assert preview["valid_rows"] == 1 and preview["invalid_rows"] == 6
    assert not preview["can_import"] and preview["can_import_valid_only"]
    by_row = {r["row"]: r for r in preview["rows"]}
    assert by_row[1]["status"] == "valid" and by_row[1]["utc_offset"] == "-06:00"
    assert by_row[1]["scheduled_at"] == "2026-03-07T15:00:00Z"
    assert any(e["code"] == "dst_nonexistent" for e in by_row[2]["errors"])
    assert any(e["code"] == "file_collision" for e in by_row[3]["errors"])
    assert by_row[3]["utc_offset"] == "-05:00" and by_row[3]["scheduled_at"] == "2026-03-09T14:00:00Z"
    row4_codes = {e["code"] for e in by_row[4]["errors"]}
    assert "invalid_timezone" in row4_codes and "invalid_destination" in row4_codes
    assert any(e["code"] == "dst_ambiguous" for e in by_row[5]["errors"])
    assert any(e["code"] == "file_collision" for e in by_row[6]["errors"])
    assert any(e["code"] == "invalid_media" for e in by_row[7]["errors"])
    assert json.loads(run("posts", "--project", "cal"))["count"] == 0

    # Without --skip-invalid, invalid rows block import.
    run_fail("calendar", "import", "--project", "cal", "--file", bad_csv,
             "--review-token", preview["review_token"], "--confirm")
    assert json.loads(run("posts", "--project", "cal"))["count"] == 0

    # With --skip-invalid, only valid row 1 is imported as private drafts.
    partial = json.loads(run("calendar", "import", "--project", "cal", "--file", bad_csv,
                             "--review-token", preview["review_token"], "--skip-invalid", "--confirm"))
    assert partial["created_count"] == 2 and partial["skipped_invalid_rows"] == 6 and partial["queued_count"] == 0

    # Fix all invalid rows and retry import; row 1 replays idempotently without colliding with itself.
    fixed_csv = os.path.join(home, "calendar_fixed.csv")
    with open(fixed_csv, "w", encoding="utf-8") as f:
        f.write(
            "row_id,targets,local_time,timezone,campaign,text,media\n"
            f"before-dst,\"news,updates\",2026-03-07 09:00,America/Chicago,spring,Before DST,{asset}\n"
            "dst-gap,news,2026-03-08 09:00,America/Chicago,spring,Fixed DST morning,\n"
            "after-dst,news,2026-03-09 09:00,America/Chicago,spring,After DST,\n"
            f"bad-row,updates,2026-03-10 09:00,UTC,spring,Fixed row,{asset}\n"
            "dst-ambig,news,2026-11-01T01:30:00-05:00,America/Chicago,autumn,Disambiguated CDT,\n"
            "tz-collision,news,2026-03-09 11:00,America/New_York,spring,Moved past collision,\n"
        )
    fixed_preview = json.loads(run("calendar", "import-preview", "--project", "cal", "--file", fixed_csv))
    assert fixed_preview["valid_rows"] == 6 and fixed_preview["invalid_rows"] == 0
    assert fixed_preview["drafts_already_imported"] == 2 and fixed_preview["drafts_to_create"] == 5
    assert fixed_preview["rows"][0]["status"] == "already_imported"
    assert fixed_preview["rows"][1]["utc_offset"] == "-05:00" and fixed_preview["rows"][1]["scheduled_at"] == "2026-03-08T14:00:00Z"
    assert fixed_preview["rows"][4]["scheduled_at"] == "2026-11-01T06:30:00Z"

    # Stale preview token must be rejected.
    run_fail("calendar", "import", "--project", "cal", "--file", fixed_csv,
             "--review-token", preview["review_token"], "--confirm")

    imported = json.loads(run("calendar", "import", "--project", "cal", "--file", fixed_csv,
                              "--review-token", fixed_preview["review_token"], "--confirm"))
    assert imported["created_count"] == 5 and imported["already_existing_count"] == 2
    assert not imported["idempotent_replay"] and imported["queued_count"] == 0

    replay = json.loads(run("calendar", "import", "--project", "cal", "--file", fixed_csv,
                            "--review-token", fixed_preview["review_token"], "--confirm"))
    assert replay["created_count"] == 0 and replay["already_existing_count"] == 7
    assert replay["idempotent_replay"] and replay["queued_count"] == 0

    drafts = json.loads(run("posts", "--project", "cal", "--state", "draft"))["items"]
    assert len(drafts) == 7
    assert all(p["state"] == "draft" for p in drafts)
    assert any(asset in p["media"] for p in drafts)
    assert json.loads(run("posts", "--project", "cal", "--state", "queued"))["count"] == 0

    # Changing an already-imported row_id must report dedupe_conflict rather than duplicating.
    conflict_json = json.dumps([
        {"row_id": "before-dst", "targets": ["news"], "local_time": "2026-03-07T09:00",
         "timezone": "America/Chicago", "campaign": "spring", "text": "Edited body"}
    ])
    conflict_prev = json.loads(run("calendar", "import-preview", "--project", "cal", "--content", conflict_json))
    assert conflict_prev["invalid_rows"] == 1
    assert any(e["code"] == "dedupe_conflict" for e in conflict_prev["rows"][0]["errors"])

    # MCP drafts profile: read-only lists preview only; writable checks existing collision & imports JSON.
    ro_msgs = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18",
         "capabilities": {}, "clientInfo": {"name": "cal", "version": "1"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list"},
    ]
    ro_replies = run("mcp", "--profile", "drafts", "--read-only",
                     stdin="".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in ro_msgs))
    ro_tools = {t["name"] for t in json.loads(ro_replies.splitlines()[-1])["result"]["tools"]}
    assert "ekg_calendar_import_preview" in ro_tools and "ekg_calendar_import" not in ro_tools

    collide_json = json.dumps({
        "version": 1, "timezone": "America/Chicago", "campaign": "spring",
        "rows": [{"row_id": "mcp-1", "targets": ["news"], "local_time": "2026-03-09T09:00", "text": "Same slot"}],
    })
    free_json = json.dumps({
        "version": 1, "timezone": "America/Chicago", "campaign": "spring",
        "rows": [{"row_id": "mcp-1", "targets": ["news"], "local_time": "2026-03-11T09:00", "text": "MCP draft"}],
    })
    mcp_msgs = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18",
         "capabilities": {}, "clientInfo": {"name": "cal", "version": "1"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/call", "params": {"name": "ekg_calendar_import_preview",
         "arguments": {"project": "cal", "content": collide_json}}},
        {"id": 3, "method": "tools/call", "params": {"name": "ekg_calendar_import_preview",
         "arguments": {"project": "cal", "content": free_json}}},
    ]
    mcp_out = run("mcp", "--profile", "drafts",
                  stdin="".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in mcp_msgs))
    mcp_res = {r["id"]: json.loads(r["result"]["content"][0]["text"])
               for r in map(json.loads, mcp_out.splitlines()) if "id" in r and r["id"] > 1}
    assert any(c["kind"] == "existing_post_collision" for c in mcp_res[2]["rows"][0]["collisions"])
    assert mcp_res[3]["can_import"]
    mcp_import_msgs = [
        {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18",
         "capabilities": {}, "clientInfo": {"name": "cal", "version": "1"}}},
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/call", "params": {"name": "ekg_calendar_import",
         "arguments": {"project": "cal", "content": free_json,
                       "review_token": mcp_res[3]["review_token"], "confirm": True}}},
    ]
    mcp_imp = json.loads(json.loads(run(
        "mcp", "--profile", "drafts",
        stdin="".join(json.dumps({"jsonrpc": "2.0", **m}) + "\n" for m in mcp_import_msgs),
    ).splitlines()[-1])["result"]["content"][0]["text"])
    assert mcp_imp["created_count"] == 1 and mcp_imp["queued_count"] == 0

    # HTTP /api/tools journey: reader previews, owner imports with strong token binding.
    base = f"http://127.0.0.1:{env['EKG_PORT']}/api/tools"
    reader = run("key", "reader")
    owner = run("key", "owner")
    http_cal = json.dumps([
        {"row_id": "http-1", "targets": ["updates"], "local_time": "2026-03-12T09:00",
         "timezone": "America/Chicago", "campaign": "spring", "text": "HTTP draft"}
    ])
    st, hp = api_post(f"{base}/ekg_calendar_import_preview", reader, {"project": "cal", "content": http_cal})
    assert st == 200 and hp["can_import"]
    st, _ = api_post(f"{base}/ekg_calendar_import", reader, {
        "project": "cal", "content": http_cal, "review_token": hp["review_token"], "confirm": True
    })
    assert st == 400
    st, _ = api_post(f"{base}/ekg_calendar_import", owner, {
        "project": "cal", "content": http_cal.replace("HTTP draft", "Tampered"),
        "review_token": hp["review_token"], "confirm": True
    })
    assert st == 400
    st, hi = api_post(f"{base}/ekg_calendar_import", owner, {
        "project": "cal", "content": http_cal, "review_token": hp["review_token"], "confirm": True
    })
    assert st == 200 and hi["created_count"] == 1 and hi["queued_count"] == 0
    assert json.loads(run("posts", "--project", "cal", "--state", "draft"))["count"] == 9
    assert json.loads(run("posts", "--project", "cal", "--state", "queued"))["count"] == 0
    assert site.received == []
    print("Calendar import DST, collision, replay and CLI/MCP/HTTP draft isolation verified")


signal.signal(signal.SIGTERM, interrupted)
signal.signal(signal.SIGHUP, interrupted)
binary = shutil.which(os.getenv("EKG_TEST_BINARY", "./ekg"))
if not binary:
    raise SystemExit("Build ekg or set EKG_TEST_BINARY first.")
with tempfile.TemporaryDirectory() as home, HTTPServer(("127.0.0.1", 0), Destination) as site:
    site.received = []
    site.timeout = 15
    destinations = [
        {"id": "news", "network": "webhook", "base": f"http://127.0.0.1:{site.server_port}"},
        {"id": "updates", "network": "webhook", "base": f"http://127.0.0.1:{site.server_port}"},
    ]
    env = dict(PATH=os.environ["PATH"], HOME=home, EKG_HOME=home, EKG_PROJECT="shop",
               EKG_LISTEN="127.0.0.1", EKG_PORT=os.getenv("EKG_TEST_PORT", "19675"),
               EKG_ACCOUNTS=json.dumps(destinations))

    def run(*args, stdin=None):
        return subprocess.check_output([binary, *args], env=env, input=stdin, text=True, timeout=20).strip()

    try:
        run("up", "--json")
        verify_calendar_import(binary, env, home, site)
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
        ]
        stdin = "".join(json.dumps({"jsonrpc": "2.0", **msg}) + "\n" for msg in messages)
        replies = run("mcp", "--profile", "pulse", "--read-only", stdin=stdin)
        results = {r["id"]: r["result"] for r in map(json.loads, replies.splitlines()) if "id" in r}
        assert json.loads(results[2]["content"][0]["text"])["requests"] == 1
        assert "ekg_post_enqueue" not in {tool["name"] for tool in results[3]["tools"]}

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
