"""Review one comment against loopback YouTube, including a lost response and stale imports."""
import json
import os
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

channel = "UC" + "x" * 22
video = "example1234"
parent, reply, child, later, fresh = "parent", "parent.public", "parent.held", "later", "fresh"
held = {child}
incomplete = False
writes, unexpected = [], []
sending, release = threading.Event(), threading.Event()
published_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 60))


def comment(key, stale=False):
    snippet = dict(channelId=channel, videoId=video, textDisplay="Body of " + key, publishedAt=published_at)
    if key in (later, fresh):
        snippet.update(authorChannelId=dict(value="UC" + key[0] * 22), publishedAt=recent)
    if "." in key:
        snippet["parentId"] = parent
    if key in held and not stale:
        snippet["moderationStatus"] = "heldForReview"
    return dict(id=key, snippet=snippet)


class YouTube(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        if url.path == "/youtube/v3/channels":
            items = [dict(id=channel)]
        elif url.path == "/youtube/v3/comments":
            key, = query["id"]
            # Owners need the held-threads endpoint for other authors' held comments.
            items = [] if key in held else [comment(key)]
            if items:
                snippet = items[0]["snippet"]
                del snippet["videoId"]
                if key == "wrong":
                    snippet["channelId"] = "UC" + "z" * 22
        elif url.path == "/youtube/v3/commentThreads":
            stale = query.get("moderationStatus") != ["heldForReview"]
            replies = [] if incomplete and not stale else [comment(reply, stale)]
            if not stale:
                replies.append(comment(child))
            items = [dict(id="thread", snippet=dict(channelId=channel, videoId=video,
                          topLevelComment=comment(parent, stale), totalReplyCount=len(replies)),
                          replies=dict(comments=replies))]
            if stale and later in held:
                for key in (later, fresh):
                    items.append(dict(id=key, snippet=dict(channelId=channel, videoId=video,
                                      topLevelComment=comment(key, stale), totalReplyCount=0)))
        else:
            unexpected.append(self.path)
            return self.send_error(404)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(dict(items=items)).encode())

    def do_POST(self):
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        if (url.path != "/youtube/v3/comments/setModerationStatus" or set(query) != {"id", "moderationStatus"}
                or int(self.headers.get("Content-Length", 0)) or "Transfer-Encoding" in self.headers):
            unexpected.append(self.path)
            return self.send_error(400)
        key, = query["id"]
        status, = query["moderationStatus"]
        writes.append((key, status))
        if key == parent:
            return self.send_error(503)  # No change.
        if status == "heldForReview":
            held.add(key)
            if key == reply:
                sending.set()
                release.wait(15)
                self.close_connection = True  # Hold took effect, but the response never arrived.
                return
        else:
            held.remove(key)
        self.send_response(204)
        self.end_headers()


with tempfile.TemporaryDirectory() as home, ThreadingHTTPServer(("127.0.0.1", 0), YouTube) as provider:
    threading.Thread(target=provider.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{provider.server_port}"
    accounts = [dict(id="studio", network="youtube", base=base, actor=channel, token="fixture"),
                dict(id="local", network="webhook", base=base)]
    env = dict(PATH=os.environ["PATH"], HOME=home, EKG_HOME=home, EKG_PROJECT="shop", EKG_PAUSE_JOBS="1",
               EKG_LISTEN="127.0.0.1", EKG_PORT=os.environ["EKG_TEST_PORT"],
               EKG_ACCOUNTS=json.dumps(accounts), https_proxy=base)

    def run(*args, refused=False):
        result = subprocess.run([os.getenv("EKG_TEST_BINARY", "./ekg"), *args], env=env,
                                capture_output=True, text=True, timeout=25)
        assert result.returncode == (2 if refused else 0), (args, result)
        data = json.loads(result.stdout)
        if refused:
            assert data["code"] in ("tool_unavailable", "invalid_arguments"), data
        return data

    def youtube(command, *args, **kwargs):
        return run("youtube", command, "--account", "studio", *args, **kwargs)

    def preview(key, status="held_for_review"):
        return youtube("comment-moderate-preview", "--comment-id", key, "--status", status)

    def apply(review, refused=False):
        return youtube("comment-moderate", "--comment-id", review["comment_id"], "--status", review["requested_status"],
                       "--review-token", review["review_token"], "--confirm", refused=refused)

    def visible(*keys):
        assert {row["remote_id"] for row in run("inbox", "--state", "all")["items"]} == set(keys)
        assert run("inbox", "feeds", "--read-only")["public_activity"]["total"] == len(keys)
        signals = run("search", "--kind", "conversation", "--read-only")
        assert signals["count"] == len(keys)
        assert {json.loads(row["attrs"])["inbox_id"] for row in signals["items"]} == {ids[k] for k in keys}

    run("alerts", "add", "--account", "local", "--topics", "inbox", "--confirm")
    track = run("post", "track", "--account", "studio", "--remote-id", video)
    youtube("channel-access", "--action", "enable", "--confirm")
    youtube("channel-sync")
    ids = {row["comment_id"]: row["id"] for row in youtube("channel-comments")["items"]}
    assert set(ids) == {parent, child, reply}
    visible(parent, reply)
    noop = preview(parent, "published")
    assert noop["observed_status"] == "published" and not noop["review_token"]
    assert "wrong_channel" in preview("wrong")["blockers"]
    youtube("comment-moderations", "--read-only", refused=True)
    stale = preview(child, "published")
    assert stale["observed_status"] == "held_for_review"
    held.remove(child)
    apply(stale, refused=True)
    visible(parent, reply, child)
    held.add(child)
    youtube("channel-sync", "--mode", "held_for_review")
    assert not writes

    def draft(key, refused=False):
        run("inbox", "draft", "--id", str(ids[key]), "--text", "Reply to " + key,
            "--idempotency-key", "answer-" + key, refused=refused)

    draft(reply)
    review = preview(reply)
    assert review["observed_status"] == "published" and review["parent_id"] == parent
    with ThreadPoolExecutor(1) as worker:
        request = worker.submit(apply, review)
        try:
            assert sending.wait(5), request.result()
            assert youtube("comment-moderations", "--state", "sending")["items"][0]["comment_id"] == reply
            visible(parent)
            assert not run("posts", "--state", "draft")["items"]
        finally:
            release.set()
        lost = request.result()
    assert lost["uncertain"] and "Body of" not in json.dumps(lost)
    apply(review, refused=True)
    assert not preview(reply)["review_token"]
    run("up", "--json")
    try:
        youtube("channel-sync", "--mode", "published")
        assert run("inbox", "sync", "--track-id", str(track["id"]))["received"] == 1
        visible(parent)
        draft(reply, refused=True)
        run("inbox", "context", "--id", str(ids[reply]), refused=True)
        draft(parent)
        assert [p["body"] for p in run("posts", "--state", "draft")["items"]] == ["Reply to " + parent]
        stats = run("storage", "stats", "--read-only")
        assert stats["queue"]["project"]["draft_posts"] == 1
        inbox, = [c for c in stats["retention_preview"]["categories"] if c["category"] == "inbox_items"]
        assert inbox["project"]["to_keep"] == 1
        notice, = run("alerts", "history", "--topic", "inbox")["items"]
        assert (notice["state"], notice["total"], notice["inbox_id"]) == ("pending", 1, ids[parent])
        receipt = str(lost["receipt"]["id"])
        incomplete = True
        assert youtube("comment-moderate-check", "--id", receipt)["still_uncertain"]
        assert not preview(reply)["review_token"]
        incomplete = False
        checked = youtube("comment-moderate-check", "--id", receipt)
        assert checked["receipt"]["state"] == "reconciled_applied"
        youtube("channel-sync", "--mode", "published")
        run("inbox", "sync", "--track-id", str(track["id"]))
        visible(parent)
        assert run("diagnose", "--read-only")["conversations"] == 1
    finally:
        run("down", "--json")

    publish = preview(reply, "published")
    assert apply(publish)["applied"]
    apply(publish, refused=True)
    visible(parent, reply)
    unchanged = apply(preview(parent))
    assert unchanged["uncertain"]
    visible(reply)
    assert not run("alerts", "history", "--topic", "inbox", "--read-only")["items"]
    checked = youtube("comment-moderate-check", "--id", str(unchanged["receipt"]["id"]))
    assert checked["receipt"]["state"] == "reconciled_unchanged"
    visible(parent, reply)
    assert {p["body"] for p in run("posts", "--state", "draft")["items"]} == {"Reply to " + k for k in [parent, reply]}
    # A hold can precede the first import. Only the unrelated new comment can stage a suggestion.
    rule = ["--track-id", str(track["id"]), "--keywords", "body", "--text", "Private suggestion"]
    token = run("inbox", "rule-preview", *rule)["review_token"]
    run("inbox", "rule-add", *rule, "--review-token", token, "--confirm")
    recent = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    assert apply(preview(later))["applied"]
    youtube("channel-sync", "--mode", "published")
    ids = {row["comment_id"]: row["id"] for row in youtube("channel-comments")["items"]}
    visible(parent, reply, fresh)
    suggestion, = run("inbox", "suggestions")["items"]
    assert suggestion["comment"]["id"] == ids[fresh]
    assert run("inbox", "suggestion-preview", "--id", str(suggestion["id"]))["can_approve"]
    private = youtube("channel-comments", "--moderation-state", "held_for_review")["items"]
    assert {c["comment_id"] for c in private} == {child, later}
    assert writes == [(reply, "heldForReview"), (reply, "published"),
                      (parent, "heldForReview"), (later, "heldForReview")]
    assert not unexpected and "Body of" not in json.dumps(youtube("comment-moderations"))
    provider.shutdown()
    print("YouTube exact comment review, lost response, restart, stale sync and reconciliation verified")
