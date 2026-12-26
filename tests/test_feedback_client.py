"""Exercise the actual command-line feedback submission against an isolated HTTP sink."""
import json
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "pliny_feedback.py"
ID = "00000000-0000-4000-8000-000000000001"


@pytest.fixture
def sink():
    received = {}
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            body = self.rfile.read(int(self.headers["Content-Length"]))
            key = self.headers["Idempotency-Key"]
            assert self.headers["Content-Type"] == "text/plain; charset=utf-8"
            if body == b"redirect":
                self.send_response(307)
                self.send_header("Location", "/unexpected")
                self.end_headers()
                return
            if body == b"rate limited":
                self.send_response(429)
                self.end_headers()
                return
            if body == b"bad receipt":
                self.send_response(201)
                self.end_headers()
                self.wfile.write(b'{"ok":true,"report_id":"wrong","duplicate":false}')
                return
            duplicate = key in received
            if duplicate and received[key] != body:
                self.send_response(409)
                self.end_headers()
                return
            received[key] = body
            self.send_response(200 if duplicate else 201)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"ok": True, "report_id": key, "duplicate": duplicate}).encode())
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/feedback", received
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def call(endpoint, body, ident=ID):
    p = subprocess.run([sys.executable, str(SCRIPT), "--endpoint", endpoint, "--report-id", ident],
                       input=body, capture_output=True, timeout=20)
    return p.returncode, json.loads(p.stdout)


def test_cli_exact_retry_and_utf8(sink):
    url, received = sink
    body = "Bug — synthetic example\nλ was not listed.\n".encode()
    assert call(url, body) == (0, {"ok": True, "report_id": ID, "duplicate": False})
    assert call(url, body) == (0, {"ok": True, "report_id": ID, "duplicate": True})
    code, result = call(url, body+b"changed")
    assert code == 1 and result["report_id"] == ID and "409" in result["error"]
    assert received == {ID: body}


@pytest.mark.parametrize("body", [b" ", b"\xff", b"bad\x00body", b"x"*16385])
def test_invalid_reports_never_reach_sink(sink, body):
    url, received = sink
    code, result = call(url, body)
    assert code == 1 and result["ok"] is False
    assert not received


@pytest.mark.parametrize("body", [b"redirect", b"rate limited", b"bad receipt"])
def test_unconfirmed_receipts_and_redirects_are_failures(sink, body):
    url, received = sink
    code, result = call(url, body)
    assert code == 1 and result["report_id"] == ID and result["ok"] is False
    assert not received


def test_invalid_destination_or_report_id(sink):
    url, received = sink
    assert call(url, b"report", "not-a-uuid")[0] == 1
    assert call("http://example.com/feedback", b"report")[0] == 1
    assert call(url+"?other=1", b"report")[0] == 1
    assert not received


def test_logical_reports_exact_byte_limit_and_admin_boundary(sink):
    url,received=sink
    title="Synthetic inventory bug. Expected one spear. Saw two after reload.\n".encode()
    first=title+"λ".encode()*((16384-len(title))//2)
    first=first.ljust(16384,b" ")
    second="Synthetic travel bug. Expected one crossing. Saw two after reload. 舟".encode()
    assert call(url,first+second)[0]==1 and not received
    other="00000000-0000-4000-8000-000000000002"
    assert call(url,first)[0]==call(url,second,other)[0]==0
    assert call(url,first)[1]["duplicate"] and call(url,second,other)[1]["duplicate"]
    assert received=={ID:first,other:second}
    status=subprocess.run([sys.executable,str(SCRIPT),"--endpoint",url,"--status",ID],
                          input=b"",capture_output=True)
    assert status.returncode!=0 and b"unrecognized arguments" in status.stderr
