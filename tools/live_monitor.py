#!/usr/bin/env python3
"""Monitor live del link seriale Calgary <-> ESP32-S3 (rs485_probe).

Serve la pagina tools/live_monitor.html su http://127.0.0.1:8799/ e fa da
proxy verso l'ESP32 (http://192.168.1.146) per evitare problemi di CORS.

Uso:
    python tools/live_monitor.py [--esp http://192.168.1.146] [--port 8799] [--open]
"""
import argparse
import http.server
import os
import socketserver
import sys
import urllib.request
import webbrowser

HERE = os.path.dirname(os.path.abspath(__file__))
ESP = os.environ.get("CALDAIA_ESP", "http://192.168.1.146")
PORT = 8799


class Handler(http.server.BaseHTTPRequestHandler):
    def _send(self, code, ctype, data):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.startswith("/esp/"):
            url = ESP + self.path[4:]
            try:
                with urllib.request.urlopen(url, timeout=6) as r:
                    data = r.read()
                    ctype = r.headers.get("Content-Type", "application/json")
                self._send(200, ctype, data)
            except Exception as e:  # noqa: BLE001
                body = ('{"error":"%s"}' % str(e).replace('"', "'")).encode()
                self._send(502, "application/json", body)
            return
        if self.path in ("/", "/index.html"):
            with open(os.path.join(HERE, "live_monitor.html"), "rb") as f:
                self._send(200, "text/html; charset=utf-8", f.read())
            return
        self._send(404, "text/plain", b"not found")

    def log_message(self, *args):
        pass


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


def main():
    global ESP, PORT
    ap = argparse.ArgumentParser()
    ap.add_argument("--esp", default=ESP)
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--open", action="store_true", help="apre il browser")
    a = ap.parse_args()
    ESP = a.esp.rstrip("/")
    PORT = a.port
    url = f"http://127.0.0.1:{PORT}/"
    with Server(("127.0.0.1", PORT), Handler) as srv:
        print(f"Monitor su {url}  (ESP32: {ESP})", flush=True)
        if a.open:
            webbrowser.open(url)
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    sys.exit(main())
