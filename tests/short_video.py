"""Follow one private clip through the social MCP profile and four local providers."""
import json
import os
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import ProxyHandler, Request, build_opener

# Four seconds of silent 720×1280 H.264, generated with ffmpeg's color source.
clip = (Path(__file__).parent / "fixtures/portrait.mp4").read_bytes()
channel = "UC" + "x" * 22
destinations = {"studio": ("youtube", channel), "reels": ("instagram", "12345"),
                "direct": ("tiktok", "creator"), "news": ("x", "56789")}
posted = {"studio": "shortabc123", "reels": "10001", "direct": "7350123456789123456", "news": "10003"}
client = build_opener(ProxyHandler({}))
writes, unexpected = [], []
creator = dict(creator_username="creator", creator_nickname="Clip Maker", max_video_post_duration_sec=60,
               privacy_level_options=["SELF_ONLY", "PUBLIC_TO_EVERYONE"], comment_disabled=False, duet_disabled=True)
reads = {
    "/youtube/v3/channels": dict(items=[dict(id=channel, statistics=dict(subscriberCount="321"))]),
    "/v27.0/12345": dict(followers_count=432),
    "/v27.0/12345/content_publishing_limit": dict(data=[dict(quota_usage=2, config=dict(quota_total=100))]),
    "/v2/user/info/": dict(data=dict(user=dict(follower_count=543)), error=dict(code="ok")),
    "/2/users/me": dict(data=dict(id="56789", username="tester", public_metrics=dict(followers_count=654))),
    "/v27.0/20001": dict(status_code="FINISHED"),
    "/v27.0/10001": dict(id="10001", media_type="VIDEO", like_count=3),
    "/v27.0/10001/insights": dict(data=[dict(name="views", values=[dict(value=82)])]),
    "/2/tweets/10003": dict(data=dict(id="10003", author_id="56789", public_metrics=dict(impression_count=84))),
}
posts = {
    "/v27.0/12345/media": dict(id="20001"),
    "/v27.0/12345/media_publish": dict(id=posted["reels"]),
    "/2/media/upload/initialize": dict(data=dict(id="40001")),
    "/2/media/upload/40001/append": {},
    "/2/media/upload/40001/finalize": dict(data=dict(id="40001", processing_info=dict(state="pending", check_after_secs=5))),
}


class Provider(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data, status=200, **headers):
        if self.path != "/transfer" and self.headers.get("Authorization") != "Bearer fixture":
            return self.reject()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        for k, v in headers.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def reject(self):
        unexpected.append((self.command, self.path))
        self.send_error(400)

    do_CONNECT = reject  # The collector's HTTPS proxy never forwards requests.

    def do_GET(self):
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        if url.path in reads:
            return self.reply(reads[url.path])
        if url.path == "/youtube/v3/videos" and query.get("id") == [posted["studio"]]:
            return self.reply(dict(items=[dict(id=posted["studio"], statistics=dict(viewCount="81"),
                                               status=dict(uploadStatus="processed", privacyStatus="unlisted"))]))
        if url.path == "/v2/reports" and query.get("filters") == ["video==" + posted["studio"]]:
            columns = ["elapsedVideoTimeRatio", "audienceWatchRatio", "relativeRetentionPerformance"]
            return self.reply(dict(columnHeaders=[dict(name=k) for k in columns], rows=[[0.4, 0.92, 0.85]]))
        if url.path == "/2/media/upload" and query.get("media_id") == ["40001"]:
            return self.reply(dict(data=dict(id="40001", processing_info=dict(state="succeeded"))))
        self.reject()

    def do_POST(self):
        url = urlsplit(self.path)
        path = url.path
        body = self.rfile.read(int(self.headers["Content-Length"]))
        if path == "/v2/post/publish/creator_info/query/":
            return self.reply(dict(error=dict(code="ok"), data=creator))
        if path == "/v2/post/publish/status/fetch/" and json.loads(body)["publish_id"] == "job":
            return self.reply(dict(error=dict(code="ok"), data=dict(status="PUBLISH_COMPLETE",
                                   publicaly_available_post_id=[int(posted["direct"])])))
        if path == "/v2/video/query/" and json.loads(body)["filters"]["video_ids"] == [posted["direct"]]:
            return self.reply(dict(error=dict(code="ok"), data=dict(videos=[dict(id=posted["direct"], view_count=83)])))

        writes.append((time.time(), path, body))
        if path == "/upload/youtube/v3/videos" and parse_qs(url.query).get("notifySubscribers") == ["false"]:
            return self.reply({}, Location=origin + "/upload/youtube/session")
        if path in posts:
            return self.reply(posts[path])
        if path == "/v2/post/publish/video/init/":
            return self.reply(dict(error=dict(code="ok"), data=dict(publish_id="job", upload_url=origin + "/transfer")))
        if path == "/2/tweets":
            if json.loads(body)["text"] == "Lost reply":
                self.close_connection = True
                return
            return self.reply(dict(data=dict(id=posted["news"])), 201)
        self.reject()

    def do_PUT(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        writes.append((time.time(), self.path, body))
        if body != clip or self.headers["Content-Range"] != f"bytes 0-{len(clip)-1}/{len(clip)}":
            return self.reject()
        if self.path == "/upload/youtube/session":
            return self.reply(dict(id=posted["studio"]), 201)
        if self.path == "/transfer" and "Authorization" not in self.headers:
            return self.reply({}, 201, **{"Content-Range": self.headers["Content-Range"]})
        self.reject()


with tempfile.TemporaryDirectory() as home, HTTPServer(("127.0.0.1", 0), Provider) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    port = os.environ["EKG_TEST_PORT"]
    base = f"http://127.0.0.1:{port}"
    accounts = [dict(id=name, network=net, actor=actor, base=origin, token="fixture",
                     channel={"studio": "analytics", "direct": "direct"}.get(name, "")) for name, (net, actor) in destinations.items()]
    env = dict(PATH=os.environ["PATH"], HOME=home, TMPDIR=home, EKG_HOME=home, EKG_PROJECT="clips", EKG_PORT=port,
               EKG_LISTEN="127.0.0.1", EKG_ORIGIN=f"https://127.0.0.1:{port}", EKG_ACCOUNTS=json.dumps(accounts), https_proxy=origin)

    def run(*args):
        return subprocess.check_output([os.getenv("EKG_TEST_BINARY", "./ekg"), *args], text=True, env=env, timeout=20).strip()

    def send(path, data, key, headers):
        request = Request(base + path, data, {"X-Ekg-Project": "clips", "Authorization": "Bearer " + key, **headers})
        with client.open(request, timeout=10) as response:
            return json.load(response)

    def mcp(name, *, denied=False, read=False, **args):
        message = dict(jsonrpc="2.0", id=1, method="tools/call", params=dict(name="ekg_" + name, arguments=dict(project="clips", **args)))
        result = send("/mcp/social", json.dumps(message).encode(), reader if read else owner,
                      {"Content-Type": "application/json", "Mcp-Protocol-Version": "2025-06-18"})["result"]
        assert result.get("isError", False) == denied, (name, result)
        if not denied:
            return result["structuredContent"]

    run("up", "--json")
    try:
        owner, reader = run("key", "owner"), run("key", "reader")
        assert {a["id"] for a in mcp("accounts_list")["items"] if a["can_publish"]} == set(destinations)
        for account in destinations:
            assert not mcp("account_sync", account=account)["error"]
        assert {r["source"]: r["latest"] for r in mcp("social_series", read=True)["items"]} == {
            "studio": 321, "reels": 432, "direct": 543, "news": 654}
        assert mcp("creator_options", account="reels")["remaining"] == 98

        first = send("/api/media", clip[:2048], owner, {"X-Ekg-Size": str(len(clip)), "X-Ekg-File": "clip.mp4"})
        path = "/api/media/" + first["id"]
        media = send(path + "/append", clip[2048:], owner, {"X-Ekg-Offset": str(first["stored_bytes"])})
        try:
            client.open(base + path, timeout=5)
            raise AssertionError("Private video was public")
        except HTTPError as error:
            assert error.code == 401
        stored, = mcp("media_list")["items"]
        assert stored["reference"] == media["reference"] and stored["stored_bytes"] == len(clip)
        asset = stored["reference"]
        assert mcp("media_info", asset=asset)["duration_ms"] == 4000

        youtube = dict(self_declared_made_for_kids=False, contains_synthetic_media=True,
                       has_paid_product_placement=False, notify_subscribers=False)
        choices = dict(studio=dict(title="Behind the scenes", visibility="unlisted", youtube=youtube),
                       reels=dict(media_type="reel", instagram=dict(share_to_feed=False)),
                       news=dict(link="https://example.invalid/clip"))
        shared = dict(text="New clip", media=[asset])
        drafts = dict(targets=list(destinations), overrides=choices, **shared)
        previews = mcp("post_preview", **drafts)["items"]
        assert {p["target"] for p in previews if p["media_ready"] and p["attachments"]["urls"] == [asset]} == set(destinations)
        ids = {p["target"]: p["id"] for p in mcp("post_draft", **drafts)["items"]}
        assert mcp("posts_list", state="draft")["count"] == 4 and not writes

        review = mcp("post_tiktok_review", id=ids["direct"])
        assert review["creator"]["creator_username"] == "creator" and not review["needs_duration"]
        due = int(time.time()) + 5
        when = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(due))
        generic, = mcp("post_preview", targets=["direct"], scheduled_at=when, **shared)["items"]
        mcp("post_reschedule", id=ids["direct"], scheduled_at=when, review_token=generic["review_token"], confirm=True, denied=True)
        submit = dict(id=ids["direct"], review_token=review["review_token"], visibility="PUBLIC_TO_EVERYONE",
                      scheduled_at=when, comments=True, duet=False, stitch=False, ai_generated=True, own_brand=True,
                      commercial=True, paid_partnership=False, confirm=True, music_confirmed=True)
        for change in [dict(confirm=False), dict(music_confirmed=False), dict(visibility="FOLLOWER_OF_CREATOR"),
                       dict(duet=True), dict(duration_ms=2000), dict(paid_partnership=True, brand_confirmed=False),
                       dict(paid_partnership=True, brand_confirmed=True, visibility="SELF_ONLY")]:
            mcp("post_tiktok_submit", denied=True, **dict(submit, **change))
        mcp("post_edit", id=ids["direct"], text="Creator cut")
        mcp("post_tiktok_submit", denied=True, **submit)
        submit["review_token"] = mcp("post_tiktok_review", id=ids["direct"])["review_token"]
        mcp("post_tiktok_submit", **submit)
        for account, options in choices.items():
            preview, = mcp("post_preview", targets=[account], scheduled_at=when, **shared, **options)["items"]
            approve = dict(id=ids[account], scheduled_at=when, review_token=preview["review_token"])
            mcp("post_reschedule", **approve, denied=True)
            mcp("post_reschedule", **approve, confirm=True)

        # The second X post is accepted locally, but its HTTP reply is lost.
        lost = dict(targets=["news"], text="Lost reply", scheduled_at=when)
        preview, = mcp("post_preview", **lost)["items"]
        enqueue = dict(**lost, review_token=preview["review_token"], idempotency_key="second", confirm=True)
        mcp("post_enqueue", denied=True, **dict(enqueue, confirm=False))
        mcp("post_enqueue", denied=True, **dict(enqueue, text="Unapproved edit"))
        lost_post, = mcp("post_enqueue", **enqueue)["items"]
        queued = mcp("posts_list", state="queued")["items"]
        assert {p["id"] for p in queued} == set(ids.values()) | {lost_post["id"]}
        assert all(p["due_ms"] == due * 1000 for p in queued) and not writes

        # Wait for provider processing and the one-minute scheduling grace period to pass.
        while time.time() < due + 90:
            receipts = mcp("post_receipts")["items"]
            if unexpected or any(r["state"] == "failed" for r in receipts):
                break
            if len(receipts) >= len(queued) and time.time() > due + 60:
                break
            time.sleep(1)
        assert not unexpected, unexpected
        expected = {(ids[k], "sent", v) for k, v in posted.items()} | {(lost_post["id"], "uncertain", "")}
        assert len(receipts) == len(expected), receipts
        assert {(r["post_id"], r["state"], r["remote_id"]) for r in receipts} == expected, receipts
        mcp("post_retry", id=lost_post["id"], confirm=True, denied=True)
        mcp("post_enqueue", denied=True, **dict(enqueue, idempotency_key="different"))
        replay, = mcp("post_enqueue", **enqueue)["items"]
        assert replay["id"] == lost_post["id"] and replay["state"] == "uncertain"

        def payload(path):
            body, = [raw for _, endpoint, raw in writes if endpoint == path]
            return body

        assert all(t >= due for t, *_ in writes)
        video = json.loads(payload("/upload/youtube/v3/videos"))
        assert video["snippet"] == dict(title="Behind the scenes", description="New clip")
        assert video["status"] == dict(privacyStatus="unlisted", selfDeclaredMadeForKids=False, containsSyntheticMedia=True)
        assert video["paidProductPlacementDetails"] == dict(hasPaidProductPlacement=False)
        reel = parse_qs(payload("/v27.0/12345/media").decode())
        assert reel["media_type"] == ["REELS"] and reel["share_to_feed"] == ["false"] and reel["caption"] == ["New clip"]
        grant, = reel["video_url"]
        assert grant.startswith(env["EKG_ORIGIN"] + "/m/")
        assert client.open(base + urlsplit(grant).path, timeout=5).read() == clip
        assert parse_qs(payload("/v27.0/12345/media_publish")) == {b"creation_id": [b"20001"]}
        direct = json.loads(payload("/v2/post/publish/video/init/"))
        assert direct["source_info"] == dict(source="FILE_UPLOAD", video_size=len(clip), chunk_size=len(clip), total_chunk_count=1)
        assert direct["post_info"] == dict(title="Creator cut", privacy_level="PUBLIC_TO_EVERYONE", disable_comment=False,
                                           disable_duet=True, disable_stitch=True, is_aigc=True,
                                           brand_organic_toggle=True, brand_content_toggle=False)
        upload = json.loads(payload("/2/media/upload/initialize"))
        assert upload["media_category"] == "tweet_video" and upload["total_bytes"] == len(clip)
        assert clip in payload("/2/media/upload/40001/append")
        tweets = [json.loads(body) for _, path, body in writes if path == "/2/tweets"]
        assert len(tweets) == 2 and dict(text="Lost reply") in tweets
        assert dict(text="New clip\nhttps://example.invalid/clip", media=dict(media_ids=["40001"])) in tweets

        for row in mcp("post_stats")["items"]:
            mcp("post_sync", id=row["tracking"]["id"])
        assert {row["tracking"]["account"]: metric["total"] for row in mcp("post_stats", read=True)["items"]
                for metric in row["metrics"] if metric["name"] in ("views", "impressions")} == {
            "studio": 81, "reels": 82, "direct": 83, "news": 84}
        report = dict(account="studio", report="retention", video_id=posted["studio"])
        mcp("youtube_refresh", **report)
        assert mcp("youtube_analytics", read=True, **report)["rows"][0]["audienceWatchRatio"] == 0.92
        assert not unexpected, unexpected
    finally:
        run("down", "--json")
        server.shutdown()
    print("Private clip, creator approvals, scheduled delivery, receipts and analytics verified for YouTube, Instagram, TikTok and X")
