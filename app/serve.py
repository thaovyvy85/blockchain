"""
Serve the dashboard in app/ together with the result files it reads.

Only three folders are exposed: app/, results/final/ and e0/*.csv. Nothing else in
the repository (.env, keystores, raw output) is reachable through this server.

Usage (from the repository root, any Python 3.8+, no packages needed):
    python app/serve.py            # http://127.0.0.1:8355/
    python app/serve.py --port 9000
"""
import argparse
import http.server
import mimetypes
import posixpath
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {
    "app": {".html", ".css", ".js", ".svg", ".ico"},
    "results/final": {".csv", ".json", ".png"},
    "e0": {".csv"},
}


def resolve(url_path: str):
    path = posixpath.normpath(urllib.parse.unquote(url_path.split("?", 1)[0].split("#", 1)[0]))
    parts = [p for p in path.split("/") if p]
    if ".." in parts or not parts:
        return None
    rel = "/".join(parts)
    for folder, suffixes in ALLOWED.items():
        if rel.startswith(folder + "/") and Path(rel).suffix.lower() in suffixes:
            target = (ROOT / rel).resolve()
            if ROOT in target.parents and target.is_file():
                return target
    return None


class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "dashboard"

    def do_GET(self):
        if self.path in ("/", ""):
            self.send_response(302)
            self.send_header("Location", "/app/index.html")
            self.end_headers()
            return
        target = resolve(self.path)
        if target is None:
            self.send_error(404, "Not found")
            return
        data = target.read_bytes()
        ctype = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
        if ctype.startswith("text/") or ctype in ("application/json", "application/javascript"):
            ctype += "; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, fmt, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8355)
    args = ap.parse_args()
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"Dashboard: http://127.0.0.1:{args.port}/   (Ctrl+C to stop)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
