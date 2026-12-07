"""Serve an Offline-Ark checkout over the local network, plus /device/status.json and /device/ask."""
import functools, json, os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from . import ask


def make_handler(ark_dir, state_path, index):
    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=ark_dir, **kw)

        def _json(self, obj, code=200):
            body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            u = urlparse(self.path)
            if u.path == "/device/status.json":
                try:
                    with open(state_path, encoding="utf-8") as f:
                        return self._json(json.load(f))
                except (OSError, ValueError):
                    return self._json({"mode": "unknown"})
            if u.path == "/device/ask":
                q = (parse_qs(u.query).get("q") or [""])[0][:200]
                return self._json({"query": q, "results": index.search(q, 3) if q else []})
            return super().do_GET()

        def log_message(self, *a):
            pass

    return H


def serve(ark_dir, state_path, content_dir, host="0.0.0.0", port=8080):
    index = ask.Index(ask.load_sections(content_dir))
    httpd = ThreadingHTTPServer((host, port), make_handler(ark_dir, state_path, index))
    print("Offline-Ark on http://%s:%d" % (host, port))
    httpd.serve_forever()
