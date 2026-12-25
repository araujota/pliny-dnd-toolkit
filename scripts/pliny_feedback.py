#!/usr/bin/env python3
"""Send an explicitly authorized, sanitized freeform report. No campaign is loaded."""
from __future__ import annotations

import argparse
import json
import re
import sys
import uuid
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

ENDPOINT = "https://rightful-wildcat-756.convex.site/feedback"
MAX_BYTES = 16 * 1024
REPORT_ID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward feedback to a server other than the explicitly selected one.
        return None


def submit(text: bytes, report_id: str, endpoint: str = ENDPOINT) -> dict:
    """Return a verified receipt; raise on invalid input or an unconfirmed send."""
    if not REPORT_ID.fullmatch(report_id):
        raise ValueError("Report ID must be a lowercase UUID")
    if len(text) > MAX_BYTES:
        raise ValueError("Report exceeds 16 KiB")
    decoded = text.decode("utf-8")
    if not decoded.strip() or CONTROL.search(decoded):
        raise ValueError("Report must contain nonempty UTF-8 text without control characters")
    parsed = urlsplit(endpoint)
    local_http = parsed.scheme == "http" and parsed.hostname in ("localhost", "127.0.0.1", "::1")
    if (
        not (parsed.scheme == "https" or local_http)
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or parsed.path != "/feedback"
    ):
        raise ValueError("Use an explicitly trusted HTTPS /feedback endpoint (HTTP only for local tests)")
    req = Request(endpoint, data=text, method="POST", headers={
        "Content-Type": "text/plain; charset=utf-8",
        "Idempotency-Key": report_id,
        "Accept": "application/json",
    })
    try:
        with build_opener(NoRedirect).open(req, timeout=15) as resp:
            if resp.status not in (200, 201):
                raise ValueError("Unexpected feedback response")
            result = json.loads(resp.read(4096))
            if not isinstance(result, dict) or result.get("ok") is not True or result.get("report_id") != report_id:
                raise ValueError("Feedback receipt could not be verified")
            if result.get("duplicate") is not (resp.status == 200):
                raise ValueError("Feedback receipt status did not match")
            return {"ok": True, "report_id": report_id, "duplicate": result["duplicate"]}
    except HTTPError as exc:
        # Never print arbitrary contents of responses or resend to redirects.
        raise ValueError(f"Feedback endpoint returned HTTP {exc.code}; check before retrying") from None
    except (URLError, OSError) as exc:
        raise ValueError("Feedback delivery not confirmed; retry with the same ID and text") from exc


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--report-id", default=None, help="reuse this UUID on exact retry")
    p.add_argument("--endpoint", default=ENDPOINT, help="explicit trusted self-hosted /feedback URL")
    args = p.parse_args()
    report_id = args.report_id or str(uuid.uuid4())
    try:
        result = submit(sys.stdin.buffer.read(MAX_BYTES + 1), report_id, args.endpoint)
    except (ValueError, UnicodeError) as exc:
        # Report ID is safe for recovery. Never log report contents.
        print(json.dumps({"ok": False, "report_id": report_id, "error": str(exc)}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
