"""Follow OTLP workloads through the disposable collector started by reports.sh."""
import json
import os
import re
import subprocess
import time
from html import unescape
from urllib.error import HTTPError
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener


def cli(*args):
    return subprocess.check_output([os.getenv("EKG_TEST_BINARY", "./ekg"), *args], text=True, timeout=20).strip()


base = "http://127.0.0.1:" + os.environ["EKG_PORT"]
project = os.environ["EKG_PROJECT"]
reader, ingest = cli("key", "reader"), cli("key", "ingest")
owner = build_opener(ProxyHandler({}), HTTPCookieProcessor())
agent = build_opener(ProxyHandler({}))


def fetch(path, data=None, key=None, status=200):
    headers = {}
    if key:
        headers = {"Authorization": "Bearer " + key, "Content-Type": "application/json", "Mcp-Protocol-Version": "2025-06-18"}
        if data is not None:
            data = json.dumps(data).encode()
    try:
        response = (agent if key else owner).open(Request(base + path, data, headers), timeout=10)
    except HTTPError as error:
        response = error
    body = response.read().decode()
    assert response.code == status, (path, response.code, body[:200])
    return json.loads(body) if key and status == 200 else body


def mcp(tool, **args):
    message = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
               "params": {"name": "ekg_" + tool, "arguments": {"project": project, **args}}}
    reply = fetch("/mcp", message, reader)["result"]
    assert not reply.get("isError"), reply
    return json.loads(reply["content"][0]["text"])


def attributes(labels):
    return [{"key": k, "value": {"stringValue": v}} for k, v in labels.items()]


pod = "k8s.pod.cpu_limit_utilization"
container = "k8s.container.cpu_limit_utilization"
host = "system.cpu.utilization"
process = "process.cpu.utilization"
east = {"k8s.cluster.name": "east", "k8s.namespace.name": "alpha", "k8s.pod.name": "checkout-0"}
app = {**east, "k8s.container.name": "app"}
ids = ["a" * 63 + suffix for suffix in "12"]
opaque = "f" * 64
production = {"deployment.environment.name": "  ", "deployment.environment": "production"}
when = time.time_ns() - 60_000_000_000
metrics, spans, logs = [], [], []


def gauge(peak, name, labels, service="orders", at=when):
    resource = {"attributes": attributes({"service.name": service, **labels})}
    point = {"asDouble": peak / 100, "timeUnixNano": str(at)}
    metric = {"name": name, "unit": "1", "gauge": {"dataPoints": [point]}}
    metrics.append({"resource": resource, "scopeMetrics": [{"metrics": [metric]}]})
    trace = {"traceId": f"{peak:032x}", "spanId": f"{peak:016x}"}
    span = {**trace, "kind": 2, "name": f"trace-{peak}", "startTimeUnixNano": str(at), "endTimeUnixNano": str(at + 1_000_000)}
    spans.append({"resource": resource, "scopeSpans": [{"spans": [span]}]})
    log = {**trace, "timeUnixNano": str(at), "body": {"stringValue": f"log-{peak}"}}
    logs.append({"resource": resource, "scopeLogs": [{"logRecords": [log]}]})


gauge(55, pod, east)
gauge(78, pod, {**east, "k8s.namespace.name": "beta"})
gauge(91, pod, {**east, "k8s.cluster.name": "west"})
gauge(21, pod, {"k8s.pod.uid": "p1"}, at=when - 120_000_000_000)
gauge(19, pod, {"k8s.pod.uid": "p1", "k8s.pod.name": "checkout-0"})
gauge(44, container, app)
gauge(82, container, {**app, "container.id": "short"})
gauge(31, container, {**app, "container.id": ids[0], "build.id": opaque})
gauge(32, container, {**app, "container.id": ids[1]})
gauge(33, container, {**app, "container.id": ids[0], **production})
gauge(34, container, {**app, "container.id": ids[0], "k8s.namespace.name": "beta"})
gauge(35, container, {**app, "container.id": ids[0], "k8s.pod.uid": "p2"})
gauge(36, container, {**east, "k8s.container.name": "sidecar"})
gauge(39, container, {})
gauge(40, container, {}, "other")
gauge(57, host, {"host.name": "shared", "k8s.cluster.name": "  "})
gauge(58, host, {"host.name": "shared", "k8s.cluster.name": "west"})
gauge(59, host, {"host.name": "shared", "k8s.cluster.name": "west", "k8s.cluster.uid": "c2"})
gauge(9, host, {"host.name": "node", "container.id": ids[0]})
gauge(89, host, {"host.name": "node", "container.id": ids[1]})
gauge(61, process, {"service.instance.id": "i1"})
gauge(62, process, {"service.instance.id": "i1", **production})
gauge(63, process, {"service.instance.id": "i1"}, "other")
gauge(64, process, {"service.instance.id": "i1", "k8s.pod.name": "worker"})

# Joining CPU states across a display-name change must still respect node UIDs.
for uid, busy in [("node1", 46), ("node2", 67)]:
    for i in (0, 1):
        labels = {"service.name": "orders", "host.name": "shared", "k8s.node.uid": uid}
        if i:
            labels["k8s.node.name"] = "renamed"
        else:
            labels["k8s.pod.uid"] = "  "
        states = [{"timeUnixNano": str(when - (1 - i) * 100_000_000_000), "asDouble": 100 + i * value,
                   "attributes": attributes({"cpu.mode": mode})} for mode, value in [("idle", 100 - busy), ("user", busy)]]
        metric = {"name": "system.cpu.time", "unit": "s", "sum": {"aggregationTemporality": 2, "isMonotonic": True,
                                                                  "dataPoints": states}}
        metrics.append({"resource": {"attributes": attributes(labels)}, "scopeMetrics": [{"metrics": [metric]}]})
fetch("/v1/metrics", {"resourceMetrics": metrics}, ingest)
fetch("/v1/logs", {"resourceLogs": logs}, ingest)
fetch("/v1/traces", {"resourceSpans": spans}, ingest)
window = {"from_ms": when // 1_000_000 - 180_000, "to_ms": when // 1_000_000 + 1}
rows = {round(r["peak_pct"]): r for r in json.loads(cli("infra", "--range", "1h"))["items"]}
assert set(rows) == {21, 31, 32, 33, 34, 35, 36, 39, 40, 44, 46, 55, 57, 58, 59, 61, 62, 63, 64, 67, 78, 82, 89, 91}
assert rows[21]["samples"] == 2 and rows[21]["entity"] == "checkout-0"
assert rows[46]["entity"] == rows[67]["entity"] == "renamed"
assert rows[61]["environment"] == "(unspecified)" and rows[62]["environment"] == "production"
assert "Multiple resources" in fetch("/api/tools/ekg_infra_history", {"project": project, "source": "orders", "metric": pod}, reader, 400)


def dashboard(path):
    assert path.startswith("/") and len(path) <= 4096
    page = fetch(path)
    links = [unescape(href) for href in re.findall('href="([^"]+)"', page)]
    assert not any(value in unquote(link) for value in ids for link in [path, *links])
    return " ".join(unescape(re.sub("<[^>]*>", " ", page)).split()), links


selected, = mcp("infra", source="orders", metric=host, attr_key="container.id", attr_val=ids[0], **window)["items"]
path = selected["dashboard_path"]
login = fetch(path, key=reader, status=401)
assert path in unescape(login)
signed_in = fetch("/login", urlencode({"token": cli("key", "owner"), "next": path}).encode())
assert "9.0%" in signed_in and "89.0%" not in signed_in
_, targets = dashboard(path)
raw = [p for p in targets if p.startswith("/explore?") and "attribute_filters=" in p]
assert raw and all(re.search(r"Signals · 1\b", dashboard(p)[0]) for p in raw)
dashboard("/infra")
dashboard("/explore?kind=metric&facets=1")
paths = {}
for peak, row in rows.items():
    args = {k: row[k] for k in ("source", "entity", "environment", "attribute_filters")}
    # Readers can serialize the same selector with a different field order.
    args["attribute_filters"] = [dict(reversed(list(c.items()))) for c in row["attribute_filters"]]
    history = mcp("infra_history", metric=row["name"], **args, **window)
    assert sum(p["samples"] for p in history["points"]) == row["samples"]
    assert round(max(p["peak_pct"] for p in history["points"])) == peak
    paths[peak] = history["dashboard_path"]
    page, links = dashboard(paths[peak])
    assert f"Peak utilization {peak}.0%" in page
    if peak in (21, 46):
        previous = {**args, "entity": "p1" if peak == 21 else "node1"}
        saved = mcp("infra_history", metric=row["name"], **previous, **window)
        assert saved["points"] == history["points"] and saved["entity"] == row["entity"]
    if peak == 31:
        http = fetch("/api/tools/ekg_infra_history", {"project": project, "metric": container, **args, **window}, reader)
        local = json.loads(cli("infra", "history", "--source", "orders", "--metric", container,
                               "--environment", row["environment"], "--attribute-filters", json.dumps(row["attribute_filters"]),
                               "--from-ms", str(window["from_ms"]), "--to-ms", str(window["to_ms"])))
        assert local["points"] == http["points"] == history["points"]
        assert local["dashboard_path"] == http["dashboard_path"] == paths[peak]
    if peak in (31, 32, 39, 44, 55, 57, 61, 78, 82, 91):
        for route, marker in [("explore", row["name"]), ("logs", f"log-{peak}"), ("traces", f"trace-{peak}")]:
            targets = {p for p in links if p.startswith("/" + route + "?") and "attribute_filters=" in p}
            assert targets
            for target in targets:
                signals, _ = dashboard(target)
                assert re.search(r"Signals · 1\b", signals) and marker in signals, (peak, route)
    if peak in (31, 61):
        inspected = mcp("inspect_span", trace_id=f"{peak:032x}", span_id=f"{peak:016x}")
        step, = [call for call in inspected["next"] if call["tool"] == "ekg_infra"]
        match, = mcp("infra", **step["arguments"])["items"]
        assert round(match["peak_pct"]) == peak
        assert f"Peak utilization {peak}.0%" in dashboard(step["dashboard_path"])[0]
        _, pivots = dashboard(inspected["dashboard_path"])
        pivot, = [p for p in pivots if p.startswith("/infra") and "attribute_filters=" in p]
        assert f"{peak}.0%" in dashboard(pivot)[0]

assert paths[31] != paths[32]
assert not mcp("infra", attr_key="build.id", attr_val=opaque)["dashboard_path"]
url = urlsplit(paths[31])
params = dict(parse_qsl(url.query))
assert int(params["from"]) == window["from_ms"] and int(params["to"]) + 1 == window["to_ms"]
fetch(url.path, status=400)
fetch(paths[31] + "&container_ref=" + params["container_ref"], status=400)
for key, value in [("project", "other"), ("container_ref", "0" * 32), ("container_sample", "999999"),
                   ("metric", pod), ("environment", "production"), ("from", str(window["from_ms"] + 1))]:
    fetch(url.path + "?" + urlencode({**params, key: value}), status=400)
    fetch(url.path + "?" + urlencode({k: v for k, v in params.items() if k != key}), status=400)
print("Scoped Kubernetes histories, retained container links, raw samples, logs and traces verified")
