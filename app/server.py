"""Server HTTP Multi Agent Account Manager (stdlib saja)."""
from __future__ import annotations

import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .db import Manager

DASHBOARD = Path(__file__).with_name("dashboard.html")


def make_handler(manager: Manager):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):  # senyap
            pass

        # ---------- util ----------
        def _send(self, code: int, body, content_type="application/json"):
            if isinstance(body, (dict, list)):
                raw = json.dumps(body, ensure_ascii=False).encode()
            else:
                raw = body.encode() if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _body(self) -> dict:
            length = int(self.headers.get("Content-Length") or 0)
            if not length:
                return {}
            return json.loads(self.rfile.read(length) or b"{}")

        def _route(self, method: str):
            path = self.path.split("?")[0].rstrip("/") or "/"
            try:
                if method == "GET" and path == "/":
                    return self._send(200, DASHBOARD.read_text(encoding="utf-8"),
                                      "text/html")
                if method == "GET" and path == "/api/summary":
                    return self._send(200, manager.summary())
                if path == "/api/agents":
                    if method == "GET":
                        return self._send(200, manager.list_agents())
                    if method == "POST":
                        return self._send(201, manager.create_agent(self._body()))
                if method == "GET" and path == "/api/analytics":
                    return self._send(200, manager.analytics())
                if path == "/api/metrics":
                    if method == "GET":
                        return self._send(200, manager.list_metrics())
                    if method == "POST":
                        return self._send(201, manager.add_metric(self._body()))
                if path == "/api/tasks":
                    if method == "GET":
                        return self._send(200, manager.list_tasks())
                    if method == "POST":
                        return self._send(201, manager.create_task(self._body()))
                m = re.fullmatch(r"/api/(agents|tasks)/(\d+)", path)
                if m:
                    kind, item_id = m.group(1), int(m.group(2))
                    get = manager.get_agent if kind == "agents" else manager.get_task
                    update = (manager.update_agent if kind == "agents"
                              else manager.update_task)
                    delete = (manager.delete_agent if kind == "agents"
                              else manager.delete_task)
                    if method == "GET":
                        item = get(item_id)
                        return self._send(200 if item else 404,
                                          item or {"error": "tidak ditemukan"})
                    if method == "PUT":
                        item = update(item_id, self._body())
                        return self._send(200 if item else 404,
                                          item or {"error": "tidak ditemukan"})
                    if method == "DELETE":
                        ok = delete(item_id)
                        return self._send(200 if ok else 404,
                                          {"deleted": ok})
                return self._send(404, {"error": "jalur tidak ditemukan"})
            except (ValueError, json.JSONDecodeError) as exc:
                return self._send(400, {"error": str(exc)})

        def do_GET(self):
            self._route("GET")

        def do_POST(self):
            self._route("POST")

        def do_PUT(self):
            self._route("PUT")

        def do_DELETE(self):
            self._route("DELETE")

    return Handler


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--db", default="manager.db")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port),
                                 make_handler(Manager(args.db)))
    print(f"Multi Agent Account Manager: http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
