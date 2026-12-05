#!/usr/bin/env python3
"""upload_server.py — minimal HTTP server on the laptop that accepts POST
uploads and saves the body to logs/upload-<n>.bin. Port 8080."""
import http.server
import time

COUNT = [0]

class H(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n)
        COUNT[0] += 1
        path = f"/home/mojo/samdroid/logs/upload-{COUNT[0]}.bin"
        open(path, "wb").write(body)
        with open("/home/mojo/samdroid/logs/upload-status.txt", "a") as st:
            st.write(f"{time.strftime('%H:%M:%S')} POST {n} bytes -> {path}\n")
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"OK")

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, *a):
        pass

http.server.HTTPServer(("0.0.0.0", 8080), H).serve_forever()
