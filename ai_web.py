import json
import os
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = 8080
DEFAULT_MODEL = "gemini-3.5-flash-lite"
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

def load_key():
    for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
        if os.environ.get(k, "").strip():
            return os.environ[k].strip()
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8", errors="ignore"):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                if k.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
                    return v.strip().strip("\"'")
    return ""

API_KEY = load_key()

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path
        if path == "/" or path == "":
            path = "/index.html"
        
        # Prevent path traversal
        safe_path = os.path.normpath(path.lstrip("/"))
        file_path = os.path.normpath(os.path.join(STATIC_DIR, safe_path))
        norm_static_dir = os.path.normpath(STATIC_DIR)
        
        if not file_path.startswith(norm_static_dir) or not os.path.exists(file_path) or os.path.isdir(file_path):
            self.send_error(404, "File not found")
            return

        # Determine content type
        content_type = "text/plain"
        if file_path.endswith(".html"):
            content_type = "text/html; charset=utf-8"
        elif file_path.endswith(".css"):
            content_type = "text/css; charset=utf-8"
        elif file_path.endswith(".js"):
            content_type = "application/javascript; charset=utf-8"

        try:
            with open(file_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, str(e))

    def do_POST(self):
        if self.path != "/api/chat":
            self.send_error(404)
            return
        if not API_KEY:
            self._json(500, {"error": "GEMINI_API_KEY belum diisi di file .env"})
            return

        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        model = body.get("model") or DEFAULT_MODEL

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={API_KEY}"
        req = urllib.request.Request(
            url,
            data=json.dumps({"contents": body.get("contents", [])}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                reply = result["candidates"][0]["content"]["parts"][0]["text"]
                self._json(200, {"reply": reply})
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            self._json(e.code, {"error": f"HTTP {e.code}: {err_body[:200]}"})
        except Exception as e:
            self._json(500, str(e))

    def _json(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    print(f"Web UI v2 aktif! Buka Chrome HP dan akses: http://localhost:{PORT}")
    print("Tekan CTRL + C untuk berhenti.")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
