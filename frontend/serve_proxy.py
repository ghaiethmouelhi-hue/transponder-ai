#!/usr/bin/env python3
"""Serve the built frontend and proxy /api to the FastAPI backend."""
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.request
import os

DIST = os.path.join(os.path.dirname(__file__), "dist")
API = "http://localhost:8000"

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send_file(self, path):
        full = os.path.join(DIST, path)
        if not os.path.isfile(full):
            full = os.path.join(DIST, "index.html")
        try:
            data = open(full, "rb").read()
        except OSError:
            self.send_error(404); return
        self.send_response(200)
        self.send_header("Content-Type", "text/html" if full.endswith(".html") else "application/octet-stream")
        self.end_headers(); self.wfile.write(data)
    def do_GET(self):
        if self.path.startswith("/api/"):
            try:
                req = urllib.request.Request(API + self.path)
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = r.read()
                self.send_response(r.status)
                for k, v in r.headers.items():
                    if k.lower() not in ("content-length", "transfer-encoding", "connection"):
                        self.send_header(k, v)
                self.end_headers(); self.wfile.write(data)
            except Exception as e:
                self.send_error(502, str(e))
        else:
            self._send_file(self.path.lstrip("/"))

HTTPServer(("127.0.0.1", 4173), H).serve_forever()
