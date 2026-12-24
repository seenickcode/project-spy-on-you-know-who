"""Santa Cam: serves the page and saves clips to ./clips. Local to this Mac only."""
import json, os, re, subprocess, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
CLIPS = os.environ.get("SANTA_CLIPS", os.path.join(HERE, "clips"))
PORT = int(os.environ.get("SANTA_PORT", "8225"))
NAME = re.compile(r"[0-9_-]+\.(mp4|webm)")
HOSTS = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *args):
        pass

    def reply(self, code, body=b"", ctype="application/json", headers=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") not in HOSTS:
            return self.reply(403)
        path = urlparse(self.path).path
        if path == "/":
            with open(os.path.join(HERE, "index.html"), "rb") as f:
                return self.reply(200, f.read(), "text/html; charset=utf-8")
        if path == "/api/clips":
            names = sorted((n for n in os.listdir(CLIPS) if NAME.fullmatch(n)), reverse=True)
            clips = [{"name": n, "size": os.path.getsize(os.path.join(CLIPS, n))} for n in names]
            return self.reply(200, json.dumps(clips).encode())
        if path.startswith("/clips/"):
            return self.send_clip(path[len("/clips/"):])
        self.reply(404)

    def send_clip(self, name):
        full = os.path.join(CLIPS, name)
        if not NAME.fullmatch(name) or not os.path.isfile(full):
            return self.reply(404)
        size = os.path.getsize(full)
        start, end, code = 0, size - 1, 200
        m = re.fullmatch(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        if m:
            start, code = int(m[1]), 206
            end = min(int(m[2]) if m[2] else end, end)
            if start > end:
                return self.reply(416, headers={"Content-Range": f"bytes */{size}"})
        self.send_response(code)
        self.send_header("Content-Type", "video/webm" if name.endswith("webm") else "video/mp4")
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        left = end - start + 1
        try:
            with open(full, "rb") as f:
                f.seek(start)
                while left > 0 and (data := f.read(min(1 << 16, left))):
                    self.wfile.write(data)
                    left -= len(data)
        except (BrokenPipeError, ConnectionResetError):
            pass
        if left:
            self.close_connection = True

    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        # The custom header stops other websites from posting here.
        if self.headers.get("Host") not in HOSTS or self.headers.get("X-Santa-Cam") != "1":
            return self.reply(403)
        url = urlparse(self.path)
        if url.path == "/api/reveal":
            subprocess.run(["open", CLIPS])
            return self.reply(200, b"{}")
        name = url.path.removeprefix("/api/clips/")
        if not NAME.fullmatch(name):
            return self.reply(404)
        # Written at an explicit offset, so a retried piece can't be saved twice.
        offset = int(parse_qs(url.query)["offset"][0])
        full = os.path.join(CLIPS, name)
        try:
            with open(full, "r+b" if os.path.exists(full) else "w+b") as f:
                f.seek(offset)
                f.write(body)
        except OSError as e:
            print("Could not save clip:", e, flush=True)
            return self.reply(507)
        self.reply(200, b"{}")


if __name__ == "__main__":
    os.makedirs(CLIPS, exist_ok=True)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    except OSError as e:
        sys.exit(f"Can't start on port {PORT} ({e}). Is Santa Cam already running?")
    url = f"http://localhost:{PORT}"
    print(f"Santa Cam: {url}\nClips: {CLIPS}\nLeave this window open. Ctrl-C to quit.", flush=True)
    if "--no-open" not in sys.argv:
        if subprocess.run(["open", "-a", "Google Chrome", url], stderr=subprocess.DEVNULL).returncode:
            subprocess.run(["open", url])
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
