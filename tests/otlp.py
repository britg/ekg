"""Exercise OTLP HTTP/gRPC endpoints, trailing slashes, bounded compression and compatibility errors."""
import gzip
import http.client
import json
import os
import shutil
import signal
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.parse
import zlib


def pb_varint(n):
    out = bytearray()
    while n >= 0x80:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    out.append(n)
    return bytes(out)


def pb_len(field, data):
    return pb_varint((field << 3) | 2) + pb_varint(len(data)) + data


def pb_fixed64(field, val):
    return pb_varint((field << 3) | 1) + struct.pack("<Q", val)


def pb_trace(trace_hex, span_hex, name, now_ns):
    span = (pb_len(1, bytes.fromhex(trace_hex)) + pb_len(2, bytes.fromhex(span_hex))
            + pb_len(5, name.encode()) + pb_varint((6 << 3) | 0) + pb_varint(2)
            + pb_fixed64(7, now_ns - 5_000_000) + pb_fixed64(8, now_ns))
    return pb_len(1, pb_len(2, pb_len(2, span)))


def pb_log(body, now_ns):
    rec = pb_fixed64(1, now_ns) + pb_varint((2 << 3) | 0) + pb_varint(9) + pb_len(5, pb_len(1, body.encode()))
    return pb_len(1, pb_len(2, pb_len(2, rec)))


def zstd_raw(data):
    out = bytearray(b"\x28\xb5\x2f\xfd\xa0" + struct.pack("<I", len(data)))
    pos = 0
    while True:
        chunk = data[pos:pos + 131072]
        pos += len(chunk)
        last = 1 if pos >= len(data) else 0
        out += ((len(chunk) << 3) | last).to_bytes(3, "little") + chunk
        if last:
            return bytes(out)


def zstd_bomb(blocks=33):
    out = bytearray(b"\x28\xb5\x2f\xfd\x00\x38")
    for i in range(blocks):
        last = 1 if i + 1 == blocks else 0
        out += ((131072 << 3) | (1 << 1) | last).to_bytes(3, "little") + b"A"
    return bytes(out)


def hpack_int(buf, i, prefix):
    mask = (1 << prefix) - 1
    val = buf[i] & mask
    i += 1
    if val < mask:
        return val, i
    shift = 0
    while True:
        b = buf[i]
        i += 1
        val += (b & 0x7F) << shift
        if not (b & 0x80):
            return val, i
        shift += 7


def hpack_str(buf, i):
    assert not (buf[i] & 0x80), "expected literal non-Huffman header string"
    n, i = hpack_int(buf, i, 7)
    return buf[i:i + n].decode("latin1"), i + n


def hpack_decode(buf):
    static = {8: (":status", "200"), 31: ("content-type", "")}
    out, i = {}, 0
    while i < len(buf):
        b = buf[i]
        if b & 0x80:
            idx, i = hpack_int(buf, i, 7)
            if idx in static:
                out[static[idx][0]] = static[idx][1]
        elif (b & 0xE0) == 0x20:
            _, i = hpack_int(buf, i, 5)
        else:
            prefix = 6 if (b & 0xC0) == 0x40 else 4
            idx, i = hpack_int(buf, i, prefix)
            name = static[idx][0] if idx else None
            if name is None:
                name, i = hpack_str(buf, i)
            val, i = hpack_str(buf, i)
            out[name] = val
    return out


def hpack_encode(headers):
    out = bytearray()
    for k, v in headers:
        kb, vb = k.encode(), v.encode()
        out.append(0x00)
        out += pb_varint(len(kb)) + kb + pb_varint(len(vb)) + vb
    return bytes(out)


class H2Client:
    def __init__(self, port):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        self.sock.sendall(b"PRI * HTTP/2.0\r\n\r\nSM\r\n\r\n" + self._frame(4, 0, 0, struct.pack("!HI", 1, 0)))

    def close(self):
        self.sock.close()

    @staticmethod
    def _frame(ftype, flags, sid, payload):
        return struct.pack("!I", len(payload))[1:] + bytes([ftype, flags]) + struct.pack("!I", sid) + payload

    def _recv_exact(self, n):
        buf = bytearray()
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise EOFError("unexpected EOF on HTTP/2 connection")
            buf += chunk
        return bytes(buf)

    def unary(self, sid, path, token, project, body, encoding=None, flag=0, content_type="application/grpc+proto"):
        hdrs = [(":method", "POST"), (":scheme", "http"), (":path", path), (":authority", "127.0.0.1"),
                ("te", "trailers"), ("content-type", content_type), ("authorization", f"Bearer {token}"),
                ("x-ekg-project", project)]
        if encoding is not None:
            hdrs.append(("grpc-encoding", encoding))
        framed = bytes([flag]) + struct.pack("!I", len(body)) + body
        self.sock.sendall(self._frame(1, 0x4, sid, hpack_encode(hdrs)) + self._frame(0, 0x1, sid, framed))
        reply = {}
        while True:
            head = self._recv_exact(9)
            flen = int.from_bytes(head[:3], "big")
            ftype, flags, rsid = head[3], head[4], struct.unpack("!I", head[5:9])[0] & 0x7FFFFFFF
            payload = self._recv_exact(flen) if flen else b""
            if ftype == 4 and not (flags & 0x1):
                self.sock.sendall(self._frame(4, 0x1, 0, b""))
            elif ftype == 6 and not (flags & 0x1):
                self.sock.sendall(self._frame(6, 0x1, 0, payload))
            elif rsid == sid:
                if ftype == 1:
                    reply.update(hpack_decode(payload))
                    if flags & 0x1:
                        return reply
                elif ftype == 3:
                    return reply


def interrupted(signum, frame):
    raise SystemExit(128 + signum)


signal.signal(signal.SIGTERM, interrupted)
signal.signal(signal.SIGHUP, interrupted)
binary = shutil.which(os.getenv("EKG_TEST_BINARY", "./ekg"))
if not binary:
    raise SystemExit("Build ekg or set EKG_TEST_BINARY first.")

with tempfile.TemporaryDirectory() as home:
    http_port = int(os.getenv("EKG_TEST_PORT", "19676"))
    grpc_port = int(os.getenv("EKG_TEST_GRPC_PORT", "19677"))
    env = dict(PATH=os.environ["PATH"], HOME=home, EKG_HOME=home, EKG_PROJECT="otlp-check",
               EKG_LISTEN="127.0.0.1", EKG_PORT=str(http_port), EKG_GRPC_PORT=str(grpc_port),
               EKG_PAUSE_JOBS="1")

    def run(*args):
        return subprocess.check_output([binary, *args], env=env, text=True, timeout=20).strip()

    def post(path, body, headers):
        conn = http.client.HTTPConnection("127.0.0.1", http_port, timeout=10)
        try:
            conn.request("POST", path, body=body, headers=headers)
            resp = conn.getresponse()
            return resp.status, dict(resp.getheaders()), resp.read()
        finally:
            conn.close()

    try:
        run("up", "--json")
        key = run("key", "ingest")
        now = time.time_ns()
        auth = {"Authorization": f"Bearer {key}", "X-Ekg-Project": "otlp-check"}

        # Trailing-slash OTLP/HTTP endpoints across gzip, deflate (zlib), and zstd (JSON + protobuf).
        span_json = json.dumps({"resourceSpans": [{"scopeSpans": [{"spans": [{
            "traceId": "11" * 16, "spanId": "22" * 8, "kind": 2, "name": "http-gzip-slash",
            "startTimeUnixNano": str(now - 2_000_000), "endTimeUnixNano": str(now),
        }]}]}]}).encode()
        st, _, _ = post("/v1/traces/", gzip.compress(span_json), {**auth, "Content-Type": "application/json", "Content-Encoding": "gzip"})
        assert st == 200

        log_json = json.dumps({"resourceLogs": [{"scopeLogs": [{"logRecords": [{
            "timeUnixNano": str(now), "severityNumber": 9, "body": {"stringValue": "http-deflate-slash"},
        }]}]}]}).encode()
        st, _, _ = post("/v1/logs/", zlib.compress(log_json), {**auth, "Content-Type": "application/json", "Content-Encoding": "deflate"})
        assert st == 200

        metric_json = json.dumps({"resourceMetrics": [{"scopeMetrics": [{"metrics": [{
            "name": "http.zstd.slash", "gauge": {"dataPoints": [{"timeUnixNano": str(now), "asInt": "7"}]},
        }]}]}]}).encode()
        st, _, _ = post("/v1/metrics/", zstd_raw(metric_json), {**auth, "Content-Type": "application/json", "Content-Encoding": "zstd"})
        assert st == 200

        pb_body = pb_trace("33" * 16, "44" * 8, "http-zstd-proto", now)
        st, _, _ = post("/v1/traces", zstd_raw(pb_body), {**auth, "Content-Type": "application/x-protobuf", "Content-Encoding": "zstd"})
        assert st == 200

        # Auth stays enforced on trailing-slash paths before decoding.
        st, _, _ = post("/v1/traces/", b"not-gzip", {"Content-Type": "application/json", "Content-Encoding": "gzip"})
        assert st == 401

        # Malformed, unsupported, stacked, and oversized compressed inputs return actionable non-retryable codes.
        st, _, body = post("/v1/traces/", b"not-gzip", {**auth, "Content-Type": "application/json", "Content-Encoding": "gzip"})
        assert st == 400 and b"Malformed gzip" in body
        raw_c = zlib.compressobj(wbits=-15)
        raw_deflate = raw_c.compress(span_json) + raw_c.flush()
        st, _, body = post("/v1/traces", raw_deflate, {**auth, "Content-Type": "application/json", "Content-Encoding": "deflate"})
        assert st == 400 and b"zlib-wrapped" in body
        st, _, body = post("/v1/traces", b"not-zstd", {**auth, "Content-Type": "application/json", "Content-Encoding": "zstd"})
        assert st == 400 and b"Malformed zstd" in body

        st, _, body = post("/v1/traces", gzip.compress(b"A" * (4_194_304 + 1024)), {**auth, "Content-Type": "application/json", "Content-Encoding": "gzip"})
        assert st == 413 and b"4 MiB" in body
        st, _, body = post("/v1/traces", zstd_bomb(), {**auth, "Content-Type": "application/json", "Content-Encoding": "zstd"})
        assert st == 413 and b"4 MiB" in body

        st, hdrs, body = post("/v1/traces", span_json, {**auth, "Content-Type": "application/json", "Content-Encoding": "br"})
        assert st == 415 and "zstd" in hdrs.get("Accept-Encoding", "") and b"identity, gzip, deflate or zstd" in body
        st, _, _ = post("/v1/traces", gzip.compress(span_json), {**auth, "Content-Type": "application/json", "Content-Encoding": "gzip, deflate"})
        assert st == 415
        conn = http.client.HTTPConnection("127.0.0.1", http_port, timeout=10)
        try:
            conn.putrequest("POST", "/v1/traces")
            for k, v in {**auth, "Content-Type": "application/json"}.items():
                conn.putheader(k, v)
            conn.putheader("Content-Encoding", "identity")
            conn.putheader("Content-Encoding", "gzip")
            conn.putheader("Content-Length", str(len(span_json)))
            conn.endheaders(span_json)
            assert conn.getresponse().status == 415
        finally:
            conn.close()
        st, _, body = post("/v1/traces", span_json, {**auth, "Content-Type": "text/plain"})
        assert st == 415 and b"application/x-protobuf or application/json" in body

        # OTLP/gRPC: valid gzip, unsupported zstd, corrupt gzip, oversized gzip, then valid identity on same connection.
        h2 = H2Client(grpc_port)
        try:
            r = h2.unary(1, "/opentelemetry.proto.collector.trace.v1.TraceService/Export", key, "otlp-check",
                         gzip.compress(pb_trace("55" * 16, "66" * 8, "grpc-gzip-span", now)), encoding="gzip", flag=1)
            assert r.get("grpc-status") == "0"

            r = h2.unary(3, "/opentelemetry.proto.collector.trace.v1.TraceService/Export", key, "otlp-check",
                         zstd_raw(pb_body), encoding="zstd", flag=1)
            assert r.get("grpc-status") == "12"
            assert r.get("grpc-accept-encoding") == "identity,gzip"
            assert "OTLP/HTTP" in urllib.parse.unquote(r.get("grpc-message", ""))

            r = h2.unary(5, "/opentelemetry.proto.collector.trace.v1.TraceService/Export", key, "otlp-check",
                         b"corrupt-gzip-bytes", encoding="gzip", flag=1)
            assert r.get("grpc-status") == "13"

            r = h2.unary(7, "/opentelemetry.proto.collector.trace.v1.TraceService/Export", key, "otlp-check",
                         gzip.compress(b"B" * (4_194_304 + 1024)), encoding="gzip", flag=1)
            assert r.get("grpc-status") == "8"

            r = h2.unary(9, "/opentelemetry.proto.collector.logs.v1.LogsService/Export", key, "otlp-check",
                         pb_log("grpc-healthy-after-errors", now), flag=0)
            assert r.get("grpc-status") == "0"
        finally:
            h2.close()

        # Verify health and every stored record through public CLI/HTTP endpoints.
        conn = http.client.HTTPConnection("127.0.0.1", http_port, timeout=5)
        conn.request("GET", "/healthz")
        assert conn.getresponse().status == 200
        conn.close()

        spans = json.loads(run("search", "--kind", "span"))["items"]
        assert {s["name"] for s in spans} == {"http-gzip-slash", "http-zstd-proto", "grpc-gzip-span"}
        logs = json.loads(run("search", "--kind", "log"))["items"]
        assert {l["name"] for l in logs} == {"http-deflate-slash", "grpc-healthy-after-errors"}
        metrics = json.loads(run("search", "--kind", "metric"))["items"]
        assert {m["name"] for m in metrics} == {"http.zstd.slash"}
        print("OTLP trailing slashes, bounded compression, gRPC compatibility and health verified")
    finally:
        subprocess.run([binary, "down", "--json"], env=env, timeout=20,
                       stdout=subprocess.DEVNULL, check=sys.exc_info()[0] is None)
