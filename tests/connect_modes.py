"""Restore broker grants under a narrower policy. Only loopback can receive requests."""
import json
import os
import socket
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path


class Destination(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_CONNECT(self):
        attempts.append(self.path)
        self.send_error(503)  # Never forward HTTPS to a provider or broker.

    def do_POST(self):
        deliveries.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))["text"])
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"id":"local-receipt"}')


with tempfile.TemporaryDirectory() as home, HTTPServer(("127.0.0.1", 0), Destination) as site:
    attempts, deliveries = [], []
    threading.Thread(target=site.serve_forever, daemon=True).start()
    destination = f"http://127.0.0.1:{site.server_port}"
    source, backup, restored = (Path(home, name) for name in ("source", "backup", "restored"))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = os.getenv("EKG_TEST_PORT") or str(sock.getsockname()[1])
    env = dict(PATH=os.environ["PATH"], HOME=home, EKG_HOME=str(source), EKG_PROJECT="shop",
               EKG_PORT=port, EKG_CONNECT_MODES="none", https_proxy=destination)

    def run(*args, stdin=None, paused=False):
        result = subprocess.run(["./ekg", *args], env=env, input=stdin, text=True, capture_output=True, timeout=20)
        if paused:
            assert result.returncode and "paused by EKG_CONNECT_MODES" in result.stdout, (args, result)
        else:
            assert result.returncode == 0, (args, result)
            return json.loads(result.stdout)

    def accounts():
        return {a["id"]: a for a in run("accounts")["items"]}

    def queue(target, text, paused=False):
        post = ["--targets", target, "--text", text]
        token = run("post", "preview", *post)["items"][0]["review_token"]
        run("post", "enqueue", *post, "--review-token", token, "--idempotency-key", text, "--confirm", paused=paused)

    # A cold backup can come from a build with a different sign-in service.
    # Supply synthetic credential files as inputs, never a real token or a database fixture.
    def grant(name, network, actor, channel="", read_only=False, lifetime=3600000):
        run("accounts", "add", "--account", name, "--network", network, "--actor", actor,
            "--channel", channel, "--sync-minutes", "0" if network == "instagram" else "60")
        now = time.time_ns() // 1_000_000
        data = dict(network=network, managed=True, broker_origin="https://pair.invalid", read_only=read_only,
                    client_id="fixture", client_secret="", subject_id=actor, grant_id=name,
                    access_token="local-access", refresh_token="" if network == "instagram" else "local-refresh",
                    issued_ms=now - 50 * 86400000, expires_at_ms=now + lifetime, refresh_expires_at_ms=0)
        path = source / "secrets" / name.encode().hex()
        path.touch(mode=0o600)
        path.write_text("ekg-oauth-v1:" + json.dumps(data))

    run("accounts", "add", "--account", "direct", "--network", "x", "--actor", "900", "--sync-minutes", "0")
    run("secret", "set", "direct", "--kind", "oauth", "--stdin",
        stdin=json.dumps(dict(client_id="own", access_token="own-access", refresh_token="own-refresh", expires_in=3600)))
    run("accounts", "add", "--account", "control", "--network", "webhook", "--base", destination)
    grant("press", "x", "123")
    grant("studio", "youtube", "UC" + "a" * 22, "analytics", read_only=True, lifetime=1)
    grant("reels", "instagram", "456")  # Due for idle renewal even with sync off.
    grant("clips", "tiktok", "creator", "direct")
    assert accounts()["press"]["can_publish"]  # Default restricts only new sign-ins.
    approval = run("secret", "revoke", "studio")["review_token"]
    env["EKG_ENFORCE_CONNECT_MODES"] = "1"
    run("secret", "revoke", "studio", "--review-token", approval, "--confirm", paused=True)
    del env["EKG_ENFORCE_CONNECT_MODES"]
    run("accounts", "sync", "--account", "press")
    assert attempts == ["api.x.com:443"]
    attempts.clear()
    track = run("post", "track", "--account", "press", "--remote-id", "123456")
    run("inbox", "watch", "--account", "press", "--minutes", "5")
    queue("press", "held")
    queue("control", "allowed")
    run("backup", "create", "--to", str(backup), "--json")
    env.update(EKG_ENFORCE_CONNECT_MODES="1", EKG_CONNECT_MODES="x:read youtube:publish instagram:read")
    run("backup", "restore", "--from", str(backup), "--to", str(restored), "--port", port, "--json")
    env["EKG_HOME"] = str(restored)
    profiles = accounts()
    assert profiles["direct"]["can_publish"] and profiles["direct"]["renewable"]
    for name in ("press", "studio", "reels", "clips"):
        a = profiles[name]
        assert a["token_state"] == "paused" and not (a["can_publish"] or a["can_sync"] or a["renewable"])
        assert a["freshness"]["pause_reason"] == "connect_modes" and not a["freshness"]["manual_retry_allowed"]
    assert profiles["press"]["freshness"]["upcoming_sends"][0]["held"]
    assert run("status", "--json")["steps"]["social"]["failed_count"] == 0
    assert sum(f["code"] == "profile_paused" for f in run("audit")["findings"]) == 4

    run("backup", "cutover", "--confirm", "--json")
    try:
        run("up", "--json")
        for cmd in (["accounts", "sync", "--account", "press"], ["accounts", "sync", "--account", "studio"],
                    ["youtube", "playlists", "--account", "studio"],
                    ["creator-options", "--account", "reels"], ["creator-options", "--account", "clips"],
                    ["queue", "resume", "--account", "press", "--confirm"], ["post", "import", "--account", "press"],
                    ["post", "sync", "--id", str(track["id"])], ["inbox", "sync", "--account", "press"]):
            run(*cmd, paused=True)
        queue("press", "forbidden", paused=True)
        assert run("queue", "--account", "press")["items"][0]["paused"]
        deadline = time.monotonic() + 5
        while not deliveries and time.monotonic() < deadline:
            time.sleep(0.05)
        assert deliveries == ["allowed"]
        held, = run("posts", "--state", "queued")["items"]
        assert held["target"] == "press" and held["attempts"] == 0
    finally:
        run("down", "--json")

    run("secret", "revoke", "studio", paused=True)
    revoke = ["secret", "revoke", "studio", "--local-only"]
    review = run(*revoke)
    assert run(*revoke, "--review-token", review["review_token"], "--confirm")["credential_removed"]
    assert run("accounts", "remove", "--account", "reels", "--confirm")["disconnected"]
    assert run("secret", "remove", "reels")["removed"]
    assert not attempts, attempts
    run("accounts", "sync", "--account", "direct")
    assert attempts == ["api.x.com:443"]

    env["EKG_ACCOUNTS"] = json.dumps([dict(id="host", network="x", actor="800", token="host-access")])
    assert accounts()["host"]["can_publish"]
    env["EKG_CONNECT_MODES"] = "x:publish"
    configured = run("oauth", "--network", "x")["connect_url"].endswith("&pair=x")
    assert accounts()["press"]["can_publish"] == configured
    env["EKG_CONNECT_MODES"] = "x:publish x:typo"
    assert accounts()["press"]["token_state"] == "paused"
    env["EKG_ENFORCE_CONNECT_MODES"] = "0"
    assert accounts()["press"]["can_publish"]
    site.shutdown()
    print("Managed grant pause, restored queue, direct OAuth and local cleanup verified")
