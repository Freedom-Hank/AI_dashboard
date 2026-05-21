from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse

from .config import load_settings
from .dashboard import build_dashboard_body
from .html import page
from .storage import init_db, load_records


def build_body(records):
    return page("Usage Dashboard", build_dashboard_body(records))


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        settings = load_settings()
        init_db(settings.db_path)
        records = load_records(settings.db_path)
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            html = build_body(records)
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html.encode("utf-8"))
            return
        if parsed.path == "/healthz":
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(b"ok")
            return
        self.send_response(404)
        self.end_headers()

    def log_message(self, format, *args):
        return


def main():
    settings = load_settings()
    init_db(settings.db_path)
    parser = argparse.ArgumentParser(description="Run the usage dashboard server.")
    parser.add_argument("--host", default=settings.host)
    parser.add_argument("--port", type=int, default=settings.port)
    args = parser.parse_args()
    httpd = HTTPServer((args.host, args.port), Handler)
    print(f"Usage dashboard running at http://{args.host}:{args.port}")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
