#!/usr/bin/env python3
"""THE FETCHER: isolated SSRF/redirect/header-injection CTF lab."""
import json
import os
import socket
import threading
from pathlib import Path
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FLAG = os.environ.get("CTF_FLAG", "OXCODE{REDIRECT_TRUST_GAP_FORGED_HEADER_ACCESS}")
if not (FLAG.startswith("OXCODE{") and FLAG.endswith("}")):
    raise RuntimeError("CTF_FLAG must use OXCODE{...} format")

# Simulated DNS: no external DNS rebinding or real private-network access.
HOST_MAP = {
    "preview-source.test": "127.0.0.1",
    "admin.internal": "127.0.0.1",
}
BLOCKED = {"localhost", "127.0.0.1", "::1", "169.254.169.254"}

def json_reply(handler, status, payload):
    body = json.dumps(payload).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)

def raw_fetch(url):
    """Deliberately vulnerable lab fetcher: no redirect policy and unsafe header value."""
    parsed = urllib.parse.urlsplit(url)
    host = parsed.hostname or ""
    if parsed.scheme != "http":
        raise ValueError("Only HTTP is supported by this isolated lab")
    port = parsed.port or 80
    ip = HOST_MAP.get(host, host)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query

    # Intentional vulnerability: percent-decoded attacker data is copied to a raw header.
    tag = urllib.parse.parse_qs(parsed.query).get("tag", ["preview"])[0]
    request = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}\r\n"
        f"X-Preview-Tag: {tag}\r\n"
        "Connection: close\r\n\r\n"
    ).encode()

    with socket.create_connection((ip, port), timeout=3) as sock:
        sock.sendall(request)
        data = b""
        while len(data) < 65536:
            chunk = sock.recv(4096)
            if not chunk:
                break
            data += chunk

    head, _, body = data.partition(b"\r\n\r\n")
    lines = head.split(b"\r\n")
    try:
        status = int(lines[0].decode(errors="replace").split()[1])
    except Exception:
        status = 502
    headers = {}
    for line in lines[1:]:
        if b":" in line:
            key, value = line.split(b":", 1)
            headers[key.decode(errors="ignore").lower()] = value.strip().decode(errors="replace")
    return status, headers, body

class PreviewHandler(BaseHTTPRequestHandler):
    def serve_asset(self, filename, content_type):
        asset_path = Path(__file__).resolve().parent.parent / "web" / filename
        try:
            body = asset_path.read_bytes()
        except OSError:
            return json_reply(self, 500, {"error": "interface asset unavailable"})
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        request_url = urllib.parse.urlsplit(self.path)
        if request_url.path == "/":
            return self.serve_asset("index.html", "text/html; charset=utf-8")
        if request_url.path in ("/assets/style.css", "/assets/app.js"):
            asset = "style.css" if request_url.path.endswith(".css") else "app.js"
            content_type = "text/css; charset=utf-8" if asset.endswith(".css") else "application/javascript; charset=utf-8"
            return self.serve_asset(asset, content_type)
        if request_url.path != "/preview":
            return json_reply(self, 404, {"error": "not found"})

        target = urllib.parse.parse_qs(request_url.query).get("url", [""])[0]
        try:
            parsed = urllib.parse.urlsplit(target)
            host = (parsed.hostname or "").lower()

            # Intentional weakness: validates only the submitted URL's hostname.
            if parsed.scheme != "http" or host in BLOCKED or not host.endswith(".test"):
                return json_reply(self, 403, {"error": "destination rejected"})

            status, headers, body = raw_fetch(target)
            if status in (301, 302, 303, 307, 308) and "location" in headers:
                # Intentional weakness: redirect destination is not revalidated.
                redirected = urllib.parse.urljoin(target, headers["location"])
                status, headers, body = raw_fetch(redirected)

            return json_reply(self, 200, {
                "upstream_status": status,
                "content_type": headers.get("content-type", ""),
                "body": body.decode(errors="replace")
            })
        except Exception:
            return json_reply(self, 200, {
                "upstream_status": 0,
                "body": "upstream unavailable"
            })

    def log_message(self, *_args):
        pass

class PartnerHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/go"):
            location = (
                "http://admin.internal:9002/secure"
                "?tag=preview%0d%0aX-Internal-Role%3A%20admin"
            )
            self.send_response(302)
            self.send_header("Location", location)
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self.send_error(404)

    def log_message(self, *_args):
        pass

class InternalAdminHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith("/secure") and self.headers.get("X-Internal-Role") == "admin":
            body = FLAG.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            body = b"internal admin service: forbidden"
            self.send_response(403)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    def log_message(self, *_args):
        pass

def start_background(server):
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return thread

def main():
    # Internal services remain loopback-only. Only the preview API is public on Render.
    partner = ThreadingHTTPServer(("127.0.0.1", 9001), PartnerHandler)
    admin = ThreadingHTTPServer(("127.0.0.1", 9002), InternalAdminHandler)
    start_background(partner)
    start_background(admin)

    public_host = os.environ.get("BIND_HOST", "127.0.0.1")
    public_port = int(os.environ.get("PORT", "5000"))
    preview = ThreadingHTTPServer((public_host, public_port), PreviewHandler)
    print(f"THE FETCHER preview listening on {public_host}:{public_port}; partner/admin are loopback-only", flush=True)
    try:
        preview.serve_forever()
    finally:
        preview.server_close()
        partner.shutdown()
        admin.shutdown()

if __name__ == "__main__":
    main()
