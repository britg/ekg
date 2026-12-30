"""Send a real trace, follow a published launch through browser events to a failed trace, and check reader limits."""
import gzip
import json
import os
import re
import select
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
from html import unescape
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener


class Destination(BaseHTTPRequestHandler):
    def do_CONNECT(self):
        self.server.proxy_request = self.path
        self.send_error(503)

    def do_POST(self):
        self.server.received.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"id": f"receipt-{len(self.server.received)}"}).encode())


def interrupted(signum, frame):
    raise SystemExit(128 + signum)


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


signal.signal(signal.SIGTERM, interrupted)
signal.signal(signal.SIGHUP, interrupted)
binary = shutil.which(os.getenv("EKG_TEST_BINARY", "./ekg"))
if not binary:
    raise SystemExit("Build ekg or set EKG_TEST_BINARY first.")
with tempfile.TemporaryDirectory() as home, HTTPServer(("127.0.0.1", 0), Destination) as site:
    site.received = []
    site.timeout = 15
    destination = {"id": "news", "network": "webhook", "base": f"http://127.0.0.1:{site.server_port}"}
    env = dict(PATH=os.environ["PATH"], HOME=home, EKG_HOME=os.path.join(home, "source"), EKG_PROJECT="shop",
               EKG_LISTEN="127.0.0.1", EKG_PORT=os.getenv("EKG_TEST_PORT") or free_port(),
               EKG_ACCOUNTS=json.dumps([destination]), https_proxy=destination["base"],
               EKG_CONNECT_MODES="youtube:read youtube:publish x:read")
    base = f"http://127.0.0.1:{env['EKG_PORT']}"
    opener = build_opener(ProxyHandler({}))

    def run(*args, stdin=None):
        return subprocess.check_output([binary, *args], env=env, input=stdin, text=True, timeout=20).strip()

    def http_status(path, data=None, headers=None, client=opener):
        try:
            with client.open(Request(f"{base}{path}", data, headers or {}), timeout=5) as response:
                return response.status, response.read().decode()
        except HTTPError as err:
            return err.code, err.read().decode()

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
        assert not json.loads(run("posts", "--project", "cal", "--read-only"))["items"]
        assert json.loads(run("posts", "--project", "cal", "--state", "queued"))["count"] == 0 and not site.received

        now = time.time_ns()
        span = {"traceId": "abc12345" * 4, "spanId": "def67890" * 2, "kind": 2, "name": "GET /shop",
                "startTimeUnixNano": str(now - 10_000_000), "endTimeUnixNano": str(now)}
        payload = {"resourceSpans": [{"scopeSpans": [{"spans": [span]}]}]}
        ingest_headers = {"Authorization": "Bearer " + run("key", "ingest"),
                          "Content-Type": "application/json", "Content-Encoding": "gzip"}
        batch = gzip.compress(json.dumps(payload).encode())
        code, error = http_status("/v1/traces/?project=cal", batch, {**ingest_headers, "X-Ekg-Project": "shop"})
        assert code == 400 and json.loads(error)["code"] == 3
        assert http_status("/v1/traces/", batch, ingest_headers)[0] == 200

        messages = [
            {"id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18",
             "capabilities": {}, "clientInfo": {"name": "shop", "version": "1"}}},
            {"method": "notifications/initialized"},
            {"id": 2, "method": "tools/call", "params": {"name": "ekg_diagnose", "arguments": {"project": "shop"}}},
            {"id": 3, "method": "tools/list"},
            {"id": 4, "method": "tools/call", "params": {"name": "ekg_setup_status", "arguments": {"project": "shop"}}},
            {"id": 5, "method": "resources/read", "params": {"uri": "ekg://guides"}},
            {"id": 6, "method": "resources/read", "params": {"uri": "ekg://guides/incidents"}},
            {"id": 7, "method": "resources/read", "params": {"uri": "ekg://guides/publishing"}},
        ]
        stdin = "".join(json.dumps({"jsonrpc": "2.0", **msg}) + "\n" for msg in messages)
        replies = run("mcp", "--profile", "pulse", "--read-only", stdin=stdin)
        responses = {r["id"]: r for r in map(json.loads, replies.splitlines()) if "id" in r}
        assert responses.pop(7)["error"]["code"] == -32002
        results = {key: reply["result"] for key, reply in responses.items()}
        assert json.loads(results[2]["content"][0]["text"])["requests"] == 2
        assert "ekg_post_enqueue" not in {tool["name"] for tool in results[3]["tools"]}
        index = json.loads(results[5]["contents"][0]["text"])
        topics = {item["topic"] for item in index["items"]}
        assert index["read_only"] and "incidents" in topics and "publishing" not in topics
        incident = results[6]["contents"][0]["text"].strip()
        assert "ekg_incident_report" in incident and incident == run("skill", "incidents", "--profile", "pulse")
        setup = json.loads(results[4]["content"][0]["text"])
        assert setup["steps"]["trace"]["verified"] and setup["steps"]["trace"]["span_count"] == 1
        assert setup["steps"]["trace"]["transport"] == "http/json"
        assert not setup["next_step"]["available_here"] and setup["next_step"]["tool"] == ""

        due = str(int(time.time() * 1000) + 2500)
        post = ["--targets", "news", "--text", "The shop is open", "--due-ms", due]
        review = json.loads(run("post", "preview", *post))["items"][0]
        assert not json.loads(run("posts"))["items"]
        assert not json.loads(run("post", "preview", *post, "--read-only"))["items"][0].get("review_token")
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

        run("browser", "add", "--code", "storefront", "--origin", "https://shop.example")
        tracing = json.loads(run("browser", "tracing", "--code", "storefront", "--mode", "trace",
                                 "--revision", "0", "--trace-paths", "/api", "--confirm"))
        launch = json.loads(run("launch", "draft", "--targets", "news", "--campaign", "spring-launch",
                                "--destination-url", "https://shop.example/launch", "--text", "Try spring checkout"))
        code = launch["items"][0]["code"]
        activity, = json.loads(run("posts", "--read-only"))["items"]
        assert activity["id"] == receipt["id"] and activity["state"] == "sent"
        assert {"body", "media", "note", "url"}.isdisjoint(activity)
        assert code not in run("call", "ekg_links_list", '{"project":"shop"}', "--read-only")
        planned = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() + 3600))
        later = json.loads(run("launch", "get", "--id", str(launch["id"]), "--delivery", "time", "--scheduled-at", planned))
        assert later["items"][0]["preview"]["scheduled_at"] == planned
        assert subprocess.run([binary, "launch", "schedule", "--id", str(launch["id"]), "--delivery", "now",
                               "--review-token", later["review_token"], "--confirm"], env=env, capture_output=True, timeout=20).returncode != 0
        run("launch", "schedule", "--id", str(launch["id"]), "--delivery", "now",
            "--review-token", launch["review_token"], "--confirm")
        site.handle_request()
        assert len(site.received) == 2 and "Try spring checkout" in site.received[1]["text"] and code in site.received[1]["text"]
        deadline = time.monotonic() + 5
        while True:
            delivered = json.loads(run("launch", "get", "--id", str(launch["id"])))["items"][0]
            if delivered["state"] == "sent" and delivered["sent_ms"] > 0 or time.monotonic() >= deadline:
                break
            time.sleep(0.1)
        assert delivered["state"] == "sent" and delivered["receipt"]["remote_id"] == "receipt-2"
        time.sleep(0.02)

        fail_trace, browser_span, backend_span = "fe012345" * 4, "ba987654" * 2, "ce112233" * 2
        ctrl_trace, ctrl_span = "99887766" * 4, "1122aabb" * 2
        tags = {"campaign": "spring-launch", "ekg_link": code, "utm_source": "news", "utm_medium": "social"}
        browser_batch = {"events": [
            {"kind": "pageview", "session": "11111111" * 4, "path": "/launch", **tags},
            {"kind": "event", "session": "11111111" * 4, "name": "signup", "path": "/launch", **tags},
            {"kind": "pageview", "session": "22222222" * 4, "path": "/launch", **tags},
            {"kind": "request", "session": "22222222" * 4, "path": "/launch", "method": "POST",
             "target": "/api/checkout", "transport": "fetch", "outcome": "http_error", "status": 500,
             "duration_ms": 42, "trace_id": fail_trace, "span_id": browser_span, "propagated": True,
             "network_revision": tracing["revision"], **tags},
            {"kind": "pageview", "session": "33333333" * 4, "path": "/about", "campaign": "other-campaign"},
            {"kind": "event", "session": "33333333" * 4, "name": "signup", "path": "/about", "campaign": "other-campaign"},
        ]}
        assert http_status("/b/storefront/events", json.dumps(browser_batch).encode(),
                           {"Origin": "https://shop.example", "Content-Type": "text/plain"})[0] == 204

        now_ns = time.time_ns()
        start_ns = max(now_ns - 10_000_000, (delivered["sent_ms"] + 1) * 1_000_000)
        end_ns = max(now_ns, start_ns + 5_000_000)

        def failed_resource_span(service, trace_id, span_id, name, message, parent_id=""):
            span_body = {"traceId": trace_id, "spanId": span_id, "kind": 2, "name": name,
                         "startTimeUnixNano": str(start_ns), "endTimeUnixNano": str(end_ns),
                         "status": {"code": 2, "message": message},
                         "attributes": [{"key": "http.response.status_code", "value": {"intValue": "500"}}]}
            if parent_id:
                span_body["parentSpanId"] = parent_id
            return {"resource": {"attributes": [{"key": "service.name", "value": {"stringValue": service}}]},
                    "scopeSpans": [{"spans": [span_body]}]}

        otlp_failures = {"resourceSpans": [
            failed_resource_span("checkout-api", fail_trace, backend_span, "POST /api/checkout",
                                 "payment gateway timeout", browser_span),
            failed_resource_span("billing-control", ctrl_trace, ctrl_span, "POST /api/unrelated",
                                 "unrelated control failure"),
        ]}
        assert http_status("/v1/traces/", gzip.compress(json.dumps(otlp_failures).encode()), ingest_headers)[0] == 200

        reader_key = run("key", "reader")
        owner_key = run("key", "owner")
        mcp_headers = {"Authorization": f"Bearer {reader_key}", "Content-Type": "application/json",
                       "Mcp-Protocol-Version": "2025-06-18"}
        owner_headers = dict(mcp_headers, Authorization=f"Bearer {owner_key}")

        def mcp_call(method, params=None, path="/mcp"):
            msg = {"jsonrpc": "2.0", "id": 1, "method": method}
            if params is not None:
                msg["params"] = params
            status, body = http_status(path, json.dumps(msg).encode(), mcp_headers)
            assert status == 200
            return json.loads(body)

        def mcp_tool(name, arguments, path="/mcp"):
            reply = mcp_call("tools/call", {"name": name, "arguments": arguments}, path)
            return json.loads(reply["result"]["content"][0]["text"])

        assert http_status("/mcp", b'{"jsonrpc":"2.0","id":1,"method":"tools/list"}',
                           {"Content-Type": "application/json"})[0] == 401
        listed = {t["name"] for t in mcp_call("tools/list")["result"]["tools"]}
        assert {"ekg_link_outcomes", "ekg_inspect_span", "ekg_trace"} <= listed
        assert not ({"ekg_post_enqueue", "ekg_launch_schedule", "ekg_post_drafts_schedule_preview", "ekg_record_signal"} & listed)
        denied = mcp_call("tools/call", {"name": "ekg_post_enqueue",
                                         "arguments": {"project": "shop", "targets": ["news"], "text": "nope"}})
        assert "error" in denied and "result" not in denied
        assert http_status("/api/posts", b'{"targets":["news"],"text":"nope"}',
                           {"Authorization": f"Bearer {reader_key}", "Content-Type": "application/json"})[0] == 401

        assert {"ekg_inbox", "ekg_inbox_suggestions", "ekg_inbox_suggestion_preview"}.isdisjoint(listed)
        resources = {r["uri"] for r in mcp_call("resources/list")["result"]["resources"]}
        assert {"ekg://setup", "ekg://guides", "ekg://guides/incidents", "ekg://guides/publishing"} <= resources
        for uri in ("ekg://setup", "ekg://guides/incidents", "ekg://guides/publishing", "ekg://guides/inbox"):
            doc = mcp_call("resources/read", {"uri": uri})["result"]["contents"][0]["text"]
            mentioned = set(re.findall(r"\bekg_\w+", doc))
            assert reader_key not in doc and mentioned and mentioned <= listed
        index = json.loads(run("skill", "--collector", base, "--list", "--json"))
        publishing = next(item for item in index["topics"] if item["topic"] == "publishing")
        assert publishing["url"] == base + "/references/publishing.md"
        assert run("skill", "publishing", "--collector", base) == run("skill", "publishing")
        for role in ("reader", "owner"):
            remote = dict(env, EKG_COLLECTOR=base, EKG_TOKEN=run("key", role), EKG_HOME=os.path.join(home, "remote"))
            guide = subprocess.check_output([binary, "skill", "publishing", "--profile", "drafts"],
                                            env=remote, text=True, timeout=20)
            mentioned = set(re.findall(r"\bekg_\w+", guide))
            assert "ekg_post_preview" in mentioned and "ekg_post_enqueue" not in mentioned
            assert ("ekg_post_draft" in mentioned) == (role == "owner")
            assert remote["EKG_TOKEN"] not in guide and not os.path.exists(remote["EKG_HOME"])

        # Upload across the 4 MiB boundary to a project other than the collector default.
        clip = os.path.join(home, "release clip.mp4")
        video = b"\x00\x00\x00\x10ftypisom\x00\x00\x00\x00" + b"\x00\x00\x00\x00mdat" + bytes(range(256)) * 16384
        with open(clip, "wb") as handle:
            handle.write(video)
        upload = [binary, "media", "upload", clip, "--project", "clips"]
        remote = dict(env, EKG_COLLECTOR=base, EKG_HOME=os.path.join(home, "workstation"), EKG_READ_TOKEN=reader_key)
        for access, denial in ((remote, "tool_unavailable"),
                               (dict(remote, EKG_READ_TOKEN="", EKG_TOKEN=reader_key), "unauthorized")):
            denied = subprocess.run(upload, env=access, text=True, capture_output=True, timeout=20)
            assert denied.returncode == 2 and json.loads(denied.stdout)["code"] == denial
            assert reader_key not in denied.stdout + denied.stderr and home not in denied.stdout + denied.stderr
        with tempfile.NamedTemporaryFile(mode="w", dir=home) as key:
            key.write(owner_key)
            key.flush()
            output = subprocess.check_output([*upload, "--token-file", key.name], env=remote, text=True, timeout=20)
        assert home not in output and owner_key not in output and not os.path.exists(remote["EKG_HOME"])
        ref = json.loads(output)["reference"]
        assert re.fullmatch(r"asset:[0-9a-f]{64}", ref)
        media = mcp_tool("ekg_media_info", {"project": "clips", "asset": ref}, "/mcp/social")
        assert media["reference"] == ref and media["mime"] == "video/mp4" and media["name"] == os.path.basename(clip)
        assert media["stored_bytes"] == media["total_bytes"] == len(video)
        download = f"/api/media/{ref[6:]}?project=clips"
        assert http_status(download, headers=mcp_headers)[0] == 401
        with opener.open(Request(base + download, headers=owner_headers), timeout=5) as result:
            assert result.read() == video
        print("Owner-only remote upload, private byte-for-byte download and social MCP lookup verified")

        prompts = {p["name"]: p for p in mcp_call("prompts/list")["result"]["prompts"]}
        for name in ("status", "announce", "digest"):
            prompt = mcp_call("prompts/get", {"name": name, "arguments": {"project": "shop"}})["result"]
            assert prompt["description"] == prompts[name]["description"]
            tools = set(re.findall(r"\bekg_\w+", prompt["messages"][0]["content"]["text"]))
            assert tools and tools <= listed
        assert not mcp_tool("ekg_status_get", {"project": "shop"})["visible"]
        activity = mcp_tool("ekg_inbox_feeds", {"project": "shop"})["public_activity"]
        assert activity["total"] == 0 and not activity["private_direct_messages_included"]

        outcomes = mcp_tool("ekg_link_outcomes", {"project": "shop", "campaign": "spring-launch", "goal": "signup"})
        assert outcomes["coverage"]["browser_sessions"] == 3 and outcomes["coverage"]["browser_goal_events"] == 2
        outcome, = outcomes["items"]
        assert outcome["code"] == code and outcome["post_id"] == delivered["post_id"] and outcome["launch_id"] == launch["id"]
        assert outcome["site"] == "storefront" and outcome["sessions"] == 2 and outcome["pageviews"] == 2
        assert outcome["goal_events"] == 1 and outcome["goal_sessions"] == 1
        assert outcome["conversion_supported"] and outcome["conversion_pct"] == 50.0
        assert outcome["requests"] == 1 and outcome["request_errors"] == 1
        assert outcome["linked_requests"] == 1 and outcome["linked_failures"] == 1
        assert outcome["affected_sessions"] == 1 and outcome["affected_without_goal"] == 1
        assert outcome["error_trace"]["trace_id"] == fail_trace and outcome["error_trace"]["span_id"] == backend_span
        assert outcome["error_trace"]["source"] == "checkout-api"
        ranked = mcp_tool("ekg_post_outcomes", {"project": "shop", "rank_by": "affected_sessions"})
        linked, untagged = ranked["items"]
        assert linked["post_id"] == delivered["post_id"] and linked["goal_sessions"] == linked["affected_sessions"] == 1
        assert linked["error_trace"]["trace_id"] == fail_trace and untagged["sessions"] is None
        assert all(token not in json.dumps(outcome) for token in (ctrl_trace, "billing-control", "other-campaign"))

        followup = next(step for step in outcomes["next"] if step["tool"] == "ekg_inspect_span")
        inspected = mcp_tool(followup["tool"], followup["arguments"])
        assert inspected["trace_id"] == fail_trace and inspected["span_id"] == backend_span
        assert inspected["parent_id"] == browser_span and inspected["source"] == "checkout-api"
        assert inspected["name"] == "POST /api/checkout" and inspected["otel_status"] == "error"
        assert inspected["status_message"] == "payment gateway timeout"
        dash_path = inspected["dashboard_path"].split("#", 1)[0]
        assert dash_path.startswith("/trace?") and fail_trace in dash_path and backend_span in dash_path

        control = mcp_tool("ekg_trace", {"project": "shop", "trace_id": ctrl_trace})
        assert control["count"] == 1 and control["items"][0]["source"] == "billing-control"

        campaigns_path = "/campaigns?project=shop&campaign=spring-launch&goal=signup"
        for private_path in (campaigns_path, dash_path):
            assert http_status(private_path)[0] == 401
            assert http_status(private_path, headers={"Authorization": f"Bearer {reader_key}"})[0] == 401
        assert http_status("/login", urlencode({"token": reader_key}).encode(),
                           {"Content-Type": "application/x-www-form-urlencoded"})[0] == 401
        owner_client = build_opener(ProxyHandler({}), HTTPCookieProcessor())
        login = urlencode({"token": run("key", "owner")}).encode()
        assert http_status("/login", login, {"Content-Type": "application/x-www-form-urlencoded"}, owner_client)[0] == 200
        status, setup = http_status("/setup", client=owner_client)
        assert status == 200 and "OTEL_EXPORTER_OTLP_ENDPOINT" in setup and "ekg key reader" not in setup
        status, setup = http_status("/agent-access", client=owner_client)
        assert status == 200 and "Local setup" in setup and "ekg key reader" in setup
        assert "OTEL_EXPORTER_OTLP_ENDPOINT" not in setup and "/cloud/account" not in setup
        assert "MCP keys" not in setup and reader_key not in setup
        extra = {"X-Ekg-Project-Page": "support|Help & support"}
        assert http_status("/cloud/support", headers=extra, client=owner_client)[0] == 404
        # A managed handoff stays local until the owner explicitly starts pairing.
        params = {"name": "ekg_oauth_setup", "arguments": {"project": "shop", "network": "youtube"}}
        request = {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": params}
        result = json.loads(http_status("/mcp", json.dumps(request).encode(), owner_headers)[1])
        guide = json.loads(result["result"]["content"][0]["text"])
        assert guide["can_open"] and guide["connect_url"].startswith(base + "/accounts?project=shop&")
        page = http_status(guide["connect_url"][len(base):], client=owner_client)[1]
        assert all(label in page for label in ("YouTube Shorts", "Instagram Reels", "TikTok", "Advanced", "Upload-Post"))
        managed = guide["connect_url"].endswith("&pair=youtube")
        if managed:
            assert "pair=x" in page and 'name="mode" value="read" checked' in page and 'value="publish"' in page
            service = urlsplit(re.search(r"Sign in through <b>(https://[^<]+)</b>", page)[1])
        else:
            assert guide["connect_url"].endswith("&network=youtube") and "network=x" in page
            assert "Managed sign-in is unavailable" in page and 'id="advanced" open' in page
            assert 'value="youtube" selected' in page and 'name="pair" value="start"' not in page
        csrf = re.search(r'name="csrf" value="([^"]+)"', page)[1]
        form = dict(pair="start", network="youtube", mode="read", csrf=csrf)

        def begin(fields):
            return http_status("/oauth/begin?project=shop", urlencode(fields).encode(), {"Origin": base}, owner_client)

        assert begin(form)[0] == 400
        form["data_terms"] = "accepted"
        assert begin(dict(form, csrf="invalid"))[0] == 403
        assert not select.select([site], [], [], 0)[0]
        # Route HTTPS to a local rejecting proxy. Never contact a real provider.
        def through_proxy(fields):
            site.proxy_request = None
            proxy = threading.Thread(target=site.handle_request, daemon=True)
            proxy.start()
            response = begin(fields)
            proxy.join(timeout=2)
            assert site.proxy_request == f"{service.hostname}:{service.port or 443}"
            return response

        if managed:
            status, page = through_proxy(form)
        else:
            status, page = begin(form)
            assert not select.select([site], [], [], 0)[0]
        assert status == 503 and "sign-in unavailable" in page and "Use your own app" in page
        assert json.loads(run("accounts"))["count"] == 1
        # A headless runner can prove tracing without generating HTTP traffic or a player.
        game = {"project": "game"}
        snippet = mcp_tool("ekg_otel_snippet", dict(game, stack="rust-native", source="client"))
        assert snippet["traceparent"] in snippet["request_example"] and "EKG_TRACEPARENT" in snippet["request_example"]
        proof = snippet["verify_call"]["arguments"]
        resource = {"attributes": [{"key": "service.name", "value": {"stringValue": "client"}}]}
        ids = {"traceId": proof["trace_id"], "spanId": "abcd1234" * 2}
        log = dict(ids, timeUnixNano=str(time.time_ns()), body={"stringValue": "opening market"})
        game_headers = {"Content-Type": "application/json", "X-Ekg-Project": "game",
                        "Authorization": ingest_headers["Authorization"]}

        def send_game(path, body):
            response = http_status(path, json.dumps(body).encode(), game_headers)
            assert 200 <= response[0] < 300, response

        send_game("/v1/logs", {"resourceLogs": [{"resource": resource, "scopeLogs": [{"logRecords": [log]}]}]})
        pending = mcp_tool("ekg_verify_trace", proof)
        assert not pending["verified"] and pending["matching_logs"] == 1 and "observe profile" in pending["notes"][0]
        action = dict(ids, name="exchange.open", kind=1, parentSpanId=snippet["traceparent"].split("-")[2],
                      startTimeUnixNano=log["timeUnixNano"], endTimeUnixNano=str(time.time_ns()))
        send_game("/v1/traces", {"resourceSpans": [{"resource": resource, "scopeSpans": [{"spans": [action]}]}]})
        assert mcp_tool("ekg_verify_trace", proof)["verified"]
        event = json.loads(snippet["event_example"])
        send_game("/api/events", event)
        reading = mcp_tool("ekg_diagnose", game)
        assert reading["requests"] == reading["sessions"] == reading["events"] == 0 and reading["activity"] == "quiet"
        assert reading["spans"] == reading["automated_actions"] == 1
        page = http_status("/?project=game", client=owner_client)[1]
        assert "1 automated action" in page and "1 span" in page
        assert "/dashboards?project=game&range=24h" in unescape(page) and 'name="project" value="game"' in page
        send_game("/api/events", dict(event, attrs={}, session_id="player"))
        reading = mcp_tool("ekg_diagnose", game)
        assert reading["sessions"] == reading["events"] == 1 and reading["activity"] == "observed"

        status, campaigns_html = http_status(campaigns_path, client=owner_client)
        outcomes_section, other_campaigns = campaigns_html.split("All campaigns in this project", 1)
        assert status == 200 and all(s in outcomes_section for s in (
            code, "1 of 2 reached signup", "50%", "1 failed", "1 linked", "checkout-api", fail_trace, backend_span))
        assert all(s not in outcomes_section for s in (ctrl_trace, "billing-control", "other-campaign"))
        assert "other-campaign" in other_campaigns and ctrl_trace not in campaigns_html
        status, trace_html = http_status(dash_path, client=owner_client)
        assert status == 200 and all(s in trace_html for s in (
            "POST /api/checkout", "checkout-api", "payment gateway timeout", backend_span))
        assert all(s not in trace_html for s in (ctrl_trace, "billing-control"))
        assert json.loads(run("posts"))["count"] == 2
        print("OTLP trace, launch campaign, reader HTTP MCP, private dashboard and scheduled delivery verified")

        run("down", "--json")

        # The key manager and MCP server can live on different hosts.
        origin, portal = "https://collector.example.com", "https://portal.example.com/keys/mcp"
        invalid = subprocess.run([binary, "status"], capture_output=True, timeout=20,
                                 env=dict(env, EKG_ORIGIN=origin, EKG_KEY_PORTAL=portal + "?token=private"))
        assert invalid.returncode != 0 and b"EKG_KEY_PORTAL" in invalid.stderr and b"private" not in invalid.stderr
        env.update(EKG_ORIGIN=origin, EKG_KEY_PORTAL=portal)
        run("up", "--json")
        status, public = http_status("/setup")
        assert status == 401 and portal not in public
        status, overview = http_status("/", headers=owner_headers)
        assert status == 200 and '/agent-access?project=' in overview
        status, setup = http_status("/agent-access?project=shop", headers=owner_headers)
        assert status == 200
        main = setup.split("<main", 1)[1]
        assert f'href="{portal}"' in main and "Create a read-only MCP key" in main
        assert all(text in main for text in (f"{origin}/mcp", f"{origin}/SKILL.md", "project shop",
                                             "Streamable HTTP", "raw reader key", "Authorization: Bearer"))
        assert all(text not in setup for text in ("127.0.0.1", "localhost", "Local setup", "ekg key", "ekg mcp",
                                                  reader_key, run("key", "owner"), run("key", "ingest")))
        run("down", "--json")

        # Public agent references and the signed-in key manager share a host.
        env["EKG_KEY_PORTAL"] = "embedded"
        run("up", "--json")
        connect = mcp_tool("ekg_oauth_setup", {"project": "shop", "network": "youtube"}, "/mcp/social")
        assert connect["connect_url"] == origin + ("/accounts?pair=youtube" if managed else "/accounts?network=youtube")
        bookmark = urlencode(dict(range="6h", project="shop", q="?project=shop&range=7d"))
        status, signin = http_status("/explore?" + bookmark)
        assert status == 401
        target = unescape(re.search(r'name="next" value="([^"]+)"', signin)[1])
        assert urlsplit(target).path == "/explore"
        assert parse_qs(urlsplit(target).query) == {"range": ["6h"], "q": ["?project=shop&range=7d"]}
        status, setup = http_status("/setup?project=shop&live=1", headers=owner_headers)
        assert status == 200 and f"{origin}/v1/traces" in setup and 'http-equiv="refresh"' not in setup
        assert 'id="mcp-server"' not in setup and 'id="create-reader"' not in setup
        status, setup = http_status("/agent-access?project=shop&live=1", headers=owner_headers)
        assert status == 200 and f"{origin}/mcp" in setup and 'http-equiv="refresh"' not in setup
        assert f"{origin}/v1/traces" not in setup and 'id="create-reader"' in setup
        assert 'src="/setup-keys.js"' in setup and http_status("/setup-keys.js")[0] == 401
        with opener.open(Request(f"{base}/setup-keys.js", headers=owner_headers), timeout=5) as script:
            assert script.headers.get_content_type() == "text/javascript" and script.read()
        status, catalog = http_status("/guides.json")
        assert status == 200 and json.loads(catalog)["default_guide"] == f"{origin}/SKILL.md"
        assert http_status("/cloud/support", headers=extra)[0] == 401
        assert http_status("/cloud/support", headers=owner_headers)[0] == 404
        assert http_status("/cloud/other", headers=extra, client=owner_client)[0] == 404
        extra = {"X-Ekg-Project-Page": "people|People|people,support|Help & support",
                 "X-Ekg-Viewer": urlencode(dict(name="Rémy <Guest>", initials="RG", role="Editor"))}
        status, hosted = http_status("/cloud/support?project=shop", headers=extra, client=owner_client)
        assert "Rémy &lt;Guest&gt;" in hosted and 'href="/cloud/people"' in hosted
        assert 'href="/cloud/support" aria-current="page"' in hosted
        assert status == 200 and "<h1>Help &amp; support</h1>" in hosted
        assert hosted.count("<!--ekg:project-page-->") == 1 and "setup-keys.js" not in hosted
        status, setup = http_status("/setup", headers=extra, client=owner_client)
        assert status == 200 and 'href="/cloud/support"' in setup
        invalid = {"X-Ekg-Project-Page": "../support|<b>unsafe</b>"}
        assert "unsafe" not in http_status("/setup", headers=invalid, client=owner_client)[1]

        def hosted_links(page):
            paths = [unescape(p) for p in re.findall(r'(?:href|action)="(/[^"]*)"', page) if not p.startswith("/api/")]
            assert all("project" not in parse_qs(urlsplit(p).query, keep_blank_values=True) for p in paths)
            assert 'name="project"' not in page
            return paths

        # Follow the actual navigation, save a board and reopen it using its default range.
        boards = next(p for p in hosted_links(hosted) if p.startswith("/dashboards?"))
        status, index = http_status(boards, client=owner_client)
        assert status == 200
        create = next(p for p in hosted_links(index) if p.startswith("/do?"))
        assert create == "/do?range=24h"
        title = "Release ?project=shop&range=7d"
        board = dict(csrf=re.search(r'name="csrf" value="([^"]+)"', index)[1], op="dashboard_create",
                     slug="release", title=title, template="blank", default_range="6h")
        with owner_client.open(base + create, urlencode(board).encode(), timeout=5) as saved:
            assert saved.url == base + "/dashboards/release?done=saved&edit=1"
            page = saved.read().decode()
            assert title in unescape(page) and "/dashboards/release?range=6h" in hosted_links(page)
        paths = hosted_links(http_status(boards, client=owner_client)[1])
        assert "/dashboards/release" in paths and "/dashboards/release?edit=1" in paths
        report = mcp_tool("ekg_dashboard_get", {"project": "shop", "slug": "release"})
        assert report["dashboard"]["path"] == "/dashboards/release?project=shop"

        # A bookmarked report still opens. Follow its scoped link into the original failing span.
        status, posts = http_status("/campaigns?project=shop&range=6h&view=posts", client=owner_client)
        assert status == 200
        trace = next(p for p in hosted_links(posts) if p.startswith("/trace?") and fail_trace in p)
        assert backend_span in trace and trace.endswith("#inspect-span")
        status, detail = http_status(trace, client=owner_client)
        assert status == 200 and "payment gateway timeout" in detail
        hosted_links(detail)
        window = f"range=6h&from={start_ns // 1_000_000}&to={end_ns // 1_000_000}"
        status, signals = http_status(f"/explore?{window}&source=checkout-api", client=owner_client)
        assert status == 200 and f"/trace?{window}&trace_id={fail_trace}" in hosted_links(signals)
        assert 'name="source" value="checkout-api"' in signals and "billing-control" not in signals

        run("record", "--kind", "metric", "--source", "checkout-api", "--name", "k8s.container.cpu_limit_utilization",
            "--unit", "1", "--value", "0.21", "--attrs", json.dumps({"container.id": "a" * 64, "k8s.pod.name": "web"}))
        infra = hosted_links(http_status("/infra", client=owner_client)[1])
        history = next(p for p in infra if p.startswith("/infra/history?"))
        status, samples = http_status(history, client=owner_client)
        assert status == 200 and "21.0%" in samples
        assert http_status(history + "&project=", client=owner_client)[0] == 400
        assert http_status(history + "&project=game", client=owner_client)[0] == 400
        assert http_status("/dashboards?project=game", client=owner_client)[0] == 400
        assert http_status("/api/events", headers={"X-Ekg-Project": "game"}, client=owner_client)[0] == 400
        assert http_status("/api/events?project=game", headers=owner_headers)[0] == 200
        print("Embedded dashboard navigation, saved ranges, trace handoff and project selection verified")
        run("down", "--json")
        del env["EKG_ORIGIN"], env["EKG_KEY_PORTAL"]

        # Rehearse operator policy with a separate collector and the same rejecting proxy.
        original = env
        env = dict(env, EKG_HOME=os.path.join(home, "restricted"), EKG_PAUSE_JOBS="1")
        run("accounts", "add", "--network", "youtube", "--account", "studio",
            "--actor", "UC" + "a" * 22, "--channel", "analytics", "--sync-minutes", "0")
        restricted = "youtube:read instagram:read instagram:publish x:publish"

        def dashboard(path):
            status, body = http_status(path, client=owner_client)
            assert status == 200
            return body

        for modes in ([restricted, "none", "youtube:read x:typo", ""] if managed else [restricted]):
            env["EKG_CONNECT_MODES"] = modes
            run("up", "--json")
            login = urlencode({"token": run("key", "owner")}).encode()
            assert http_status("/login", login, client=owner_client)[0] == 200

            page = dashboard("/accounts?project=shop&pair=youtube")
            mcp_headers["Authorization"] = "Bearer " + run("key", "reader")
            guide = mcp_tool("ekg_oauth_setup", {"project": "shop", "account": "studio"}, "/mcp/social")
            assert guide["connect_url"] == base + "/connect?project=shop&account=studio"
            reconnect = dashboard(guide["connect_url"][len(base):])
            csrf = re.search(r'name="csrf" value="([^"]+)"', page)[1]
            enabled = managed and modes == restricted
            if enabled:
                assert guide["can_open"] and guide["read_scopes"] and not guide["scopes"]
                assert not (guide["local_command"] or guide["client_schema"] or guide["redirect_uri"])
                for screen in (page, reconnect):
                    assert 'name="mode" value="read" checked' in screen and 'name="mode" value="publish"' not in screen
                    assert "app approval or tester access" in screen
                assert "network=tiktok#advanced" in page and "Managed sign-in unavailable" in page
                publish = dashboard("/accounts?project=shop&pair=x")
                assert 'name="mode" value="publish" checked' in publish and 'name="mode" value="read"' not in publish
                both = dashboard("/accounts?project=shop&pair=instagram")
                assert 'name="mode" value="read" checked' in both and 'name="mode" value="publish"' in both
            else:
                assert not guide["can_open"] and guide["local_command"] and guide["redirect_uri"]
                assert 'name="pair" value="start"' not in page + reconnect
                assert "pair=youtube" not in page
            assert "Use your own app" in page and "Store app settings first" in reconnect
            for account in ("", "studio"):
                denied = dict(form, account=account, csrf=csrf, mode="publish" if enabled else "read")
                assert begin(denied)[0] == 503
            assert not select.select([site], [], [], 0)[0]
            if enabled:
                assert through_proxy(dict(form, csrf=csrf))[0] == 503
            run("down", "--json")
        env = original

        # Create a due post that only the restored worker may deliver.
        post = ["--targets", "news", "--text", "Restored announcement"]
        token = json.loads(run("post", "preview", *post))["items"][0]["review_token"]
        queued = json.loads(run("post", "enqueue", *post, "--review-token", token,
                                "--idempotency-key", "restore-check", "--confirm"))["items"][0]
        assert queued["state"] == "queued"
        backup, restored, accounts = (os.path.join(home, name) for name in ("backup", "restored", "accounts.json"))
        with open(accounts, "w", encoding="utf-8") as handle:
            json.dump([destination], handle)
        saved = json.loads(run("backup", "create", "--to", backup, "--accounts-file", accounts, "--json"))
        assert saved["summary"]["pending_posts"] == 1
        assert json.loads(run("backup", "preflight", "--from", backup, "--json"))["ready"]
        port = free_port()
        while port == env["EKG_PORT"]:
            port = free_port()
        report = json.loads(run("backup", "restore", "--from", backup, "--to", restored, "--port", port, "--json"))
        assert report["restore_hold"] and report["jobs_paused"]
        del env["EKG_ACCOUNTS"]
        env.update(EKG_HOME=restored, EKG_PORT=port, EKG_ACCOUNTS_FILE=os.path.join(restored, "restored-config", "accounts.json"))
        assert subprocess.run([binary, "up", "--json"], env=dict(env, EKG_PAUSE_JOBS="0"),
                              capture_output=True, timeout=20).returncode != 0
        assert json.loads(run("up", "--json"))["jobs_paused"]
        preview = json.loads(run("backup", "cutover", "--json"))
        assert preview["hold_active"] and preview["pending_posts"] == 1
        pending, = json.loads(run("posts", "--state", "queued"))["items"]
        assert pending["id"] == queued["id"] and pending["attempts"] == 0
        assert subprocess.run([binary, "backup", "cutover", "--confirm", "--json"], env=env,
                              capture_output=True, timeout=20).returncode != 0
        run("down", "--json")
        assert not select.select([site], [], [], 0)[0]
        assert json.loads(run("backup", "cutover", "--confirm", "--json"))["cutover_ready"]
        env["EKG_PAUSE_JOBS"] = "0"
        assert not json.loads(run("up", "--json"))["jobs_paused"]
        site.handle_request()
        assert len(site.received) == 3 and site.received[-1]["text"] == "Restored announcement"
        deadline = time.monotonic() + 5
        while True:
            receipts = json.loads(run("post", "receipts", "--id", str(queued["id"])))["items"]
            if receipts or time.monotonic() >= deadline:
                break
            time.sleep(0.1)
        receipt, = receipts
        assert receipt["remote_id"] == "receipt-3"
        sent = next(p for p in json.loads(run("posts"))["items"] if p["id"] == queued["id"])
        assert sent["state"] == "sent" and sent["attempts"] == 1
        run("down", "--json")
        assert not select.select([site], [], [], 0)[0]
        print("Cold restore, paused rehearsal and one confirmed delivery verified")
    finally:
        subprocess.run([binary, "down", "--json"], env=env, timeout=20,
                       stdout=subprocess.DEVNULL, check=sys.exc_info()[0] is None)
