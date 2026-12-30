"""Prove that opting in to one Instagram conversation cannot expose another participant."""
import json
import os
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

account = dict(id="17840000100011122", username="shop")
peer = dict(id="203114333444555", username="customer")
stranger = dict(id="103115556223377", username="customer")
stamp = time.strftime("%Y-%m-%dT%H:%M:%S+0000", time.gmtime(time.time() - 60))
reads = []


class Instagram(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        reads.append(path)
        if path.endswith("/me"):
            result = dict(account, user_id=account["id"], account_type="BUSINESS")
        elif path.endswith("/conversations"):
            result = dict(data=[
                dict(id="direct", updated_time=stamp, participants=dict(data=[account, peer])),
                dict(id="partial", updated_time=stamp,
                     participants=dict(data=[account, peer], paging=dict(previous="earlier"))),
            ])
        elif path.endswith("/direct/messages"):
            result = dict(data=[
                {"id": key, "message": text, "from": sender, "to": dict(data=[account]), "created_time": stamp}
                for key, sender, text in [("a", peer, "order-709"), ("b", stranger, "order-412")]
            ])
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(result).encode())


def private(operation, *, denied=False, reader=False, **args):
    payload = json.dumps(dict(project="shop", account="store", **args))
    cmd = ["./ekg", "call", "ekg_inbox_private_" + operation, payload]
    run = subprocess.run(cmd + (["--read-only"] if reader else []), capture_output=True, text=True, timeout=12)
    if denied:
        assert run.returncode and "order-" not in run.stdout + run.stderr
    else:
        assert run.returncode == 0, run.stderr
        return json.loads(run.stdout)


with ThreadingHTTPServer(("127.0.0.1", 0), Instagram) as provider:
    threading.Thread(target=provider.serve_forever, daemon=True).start()
    os.environ.update(EKG_PROJECT="shop", EKG_PORT=os.environ["EKG_TEST_PORT"],
                      EKG_ACCOUNTS=json.dumps([dict(id="store", network="instagram", actor=account["id"],
                                                    base=f"http://127.0.0.1:{provider.server_port}", token="fixture")]))
    subprocess.run(["./ekg", "init", "--json"], check=True, stdout=subprocess.DEVNULL)
    private("sync", denied=True)
    assert not reads
    private("access", action="enable", confirm=True)
    private("sync")
    messages = str(private("messages", convo_id="direct"))
    assert "order-709" in messages and "order-412" not in messages
    assert not any(path.endswith("/partial/messages") for path in reads), reads
    private("messages", convo_id="direct", reader=True, denied=True)
    private("access", action="disable", confirm=True)
    reads.clear()
    private("sync", denied=True)
    assert not reads
    private("purge", review_token=private("purge_preview")["review_token"], confirm=True)
    assert private("convos")["items"] == []
    provider.shutdown()
    print("Instagram consent, participant checks, reader denial and erasure verified")
