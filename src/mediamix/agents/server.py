"""Stdlib HTTP server: static dashboard, JSON control endpoints and a Server-Sent Events stream."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json",
         ".css": "text/css", ".md": "text/plain; charset=utf-8"}


def make_server(session, web_dir: Path, host: str = "127.0.0.1", port: int = 8000) -> ThreadingHTTPServer:
    web_dir = Path(web_dir).resolve()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):  # quiet
            pass

        def _json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/api/status":
                return self._json({"available": True, "stage": session.stage, "events": len(session.bus.snapshot(0))})
            if u.path == "/api/log":
                since = int(parse_qs(u.query).get("since", ["0"])[0])
                return self._json(session.bus.snapshot(since))
            if u.path == "/api/events":
                return self._sse(int(parse_qs(u.query).get("since", ["0"])[0]))
            rel = "index.html" if u.path in ("", "/") else u.path.lstrip("/")
            target = (web_dir / rel).resolve()
            if web_dir not in target.parents and target != web_dir or not target.is_file():
                return self._json({"error": "not found"}, 404)
            body = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", TYPES.get(target.suffix, "application/octet-stream"))
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _sse(self, since: int):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            try:
                while True:
                    for ev in session.bus.snapshot(since):
                        self.wfile.write(f"data: {json.dumps(ev)}\n\n".encode())
                        since = ev["id"] + 1
                    self.wfile.flush()
                    if not session.bus.wait(since, 15):
                        self.wfile.write(b": keepalive\n\n")
                        self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                return

        def do_POST(self):
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except ValueError:
                return self._json({"ok": False, "error": "bad json"}, 400)
            path = urlparse(self.path).path
            if path == "/api/start":
                return self._json({"ok": session.start(str(body.get("brief", "")))})
            if path == "/api/approve":
                return self._json({"ok": session.approve()})
            if path == "/api/advance":
                return self._json({"ok": session.advance()})
            if path == "/api/reset":
                session.reset()
                return self._json({"ok": True})
            return self._json({"error": "not found"}, 404)

    srv = ThreadingHTTPServer((host, port), Handler)
    srv.daemon_threads = True
    return srv
