from __future__ import annotations
import hmac, os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(os.environ["PETLYA_RELEASE_OUT"]).resolve()
TOKEN = os.environ["PETLYA_ACCESS_TOKEN"].encode()
ALLOWED_SUFFIX = {".json", ".jsonl", ".gz", ".npz", ".csv", ".txt"}

class Handler(BaseHTTPRequestHandler):
    def _unauth(self):
        self.send_response(401)
        self.send_header("WWW-Authenticate", "Bearer")
        self.end_headers()

    def _forbidden(self):
        self.send_response(403); self.end_headers()

    def _check_auth(self) -> bool:
        hdr = self.headers.get("Authorization", "")
        if not hdr.startswith("Bearer "):
            return False
        provided = hdr[len("Bearer "):].strip().encode()
        return hmac.compare_digest(provided, TOKEN)

    def do_GET(self):
        if not self._check_auth():
            return self._unauth()
        rel = self.path.lstrip("/").split("?", 1)[0]
        try:
            target = (ROOT / rel).resolve()
            target.relative_to(ROOT) 
        except (ValueError, OSError):
            return self._forbidden()
        if not target.exists() or not target.is_file():
            self.send_response(404); self.end_headers(); return
        if target.suffix.lower() not in ALLOWED_SUFFIX and target.name != "MANIFEST.json":
            return self._forbidden()
        size = target.stat().st_size
        self.send_response(200)
        self.send_header("Content-Length", str(size))
        self.send_header("Content-Type", "application/octet-stream")
        self.end_headers()
        with target.open("rb") as f:
            while True:
                chunk = f.read(1 << 20)
                if not chunk: break
                self.wfile.write(chunk)

    def log_message(self, fmt, *args):
        print(self.address_string(), fmt % args)

def main():
    bind = os.environ.get("PETLYA_BIND", "0.0.0.0")
    port = int(os.environ.get("PETLYA_PORT", "8443"))
    srv = ThreadingHTTPServer((bind, port), Handler)
    print(f"Release server at http://{bind}:{port}, root={ROOT}")
    srv.serve_forever()

if __name__ == "__main__":
    main()
