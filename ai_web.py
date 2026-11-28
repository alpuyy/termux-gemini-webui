import json
import os
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = 8080
MODEL = "gemini-3.5-flash-lite"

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
                    return v.strip().strip("\"\x27")
    return ""

API_KEY = load_key()


HTML = """<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>AI-Router-Lab Chat</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }
  body { background: #0f172a; color: #e2e8f0; height: 100dvh; display: flex; flex-direction: column; }
  header { padding: 14px 16px; background: #1e293b; border-bottom: 1px solid #334155; display: flex; align-items: center; justify-content: space-between; }
  header h1 { font-size: 16px; font-weight: 600; color: #38bdf8; }
  header span { font-size: 12px; color: #94a3b8; background: #0f172a; padding: 4px 8px; border-radius: 99px; }
  #chat { flex: 1; overflow-y: auto; padding: 16px; display: flex; flex-direction: column; gap: 12px; }
  .msg { max-width: 85%; padding: 10px 14px; border-radius: 16px; line-height: 1.5; font-size: 15px; white-space: pre-wrap; word-wrap: break-word; }
  .user { align-self: flex-end; background: #2563eb; color: #fff; border-bottom-right-radius: 4px; }
  .bot { align-self: flex-start; background: #1e293b; color: #f1f5f9; border: 1px solid #334155; border-bottom-left-radius: 4px; }
  .err { background: #7f1d1d; border-color: #ef4444; color: #fecaca; }
  form { display: flex; gap: 8px; padding: 12px; background: #1e293b; border-top: 1px solid #334155; }
  input { flex: 1; padding: 12px 14px; border-radius: 99px; border: 1px solid #475569; background: #0f172a; color: #fff; font-size: 15px; outline: none; }
  input:focus { border-color: #38bdf8; }
  button { padding: 0 18px; border: none; border-radius: 99px; background: #38bdf8; color: #0f172a; font-weight: 700; font-size: 14px; cursor: pointer; }
  button:disabled { opacity: 0.5; }
</style>
</head>
<body>
  <header>
    <h1>AI-Router-Lab</h1>
    <span>Gemini Web UI</span>
  </header>
  <div id="chat">
    <div class="msg bot">Halo! Gemini Web UI sudah aktif. Ketik pertanyaan atau perintah kodingmu di bawah.</div>
  </div>
  <form id="form">
    <input id="input" type="text" placeholder="Ketik pesan..." autocomplete="off" required />
    <button id="btn" type="submit">Kirim</button>
  </form>
<script>
  const chat = document.getElementById('chat');
  const form = document.getElementById('form');
  const input = document.getElementById('input');
  const btn = document.getElementById('btn');
  const history = [];

  function addMsg(text, cls) {
    const div = document.createElement('div');
    div.className = 'msg ' + cls;
    div.textContent = text;
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
    return div;
  }

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    addMsg(text, 'user');
    history.push({ role: 'user', parts: [{ text }] });
    input.value = '';
    btn.disabled = true;
    const loading = addMsg('Mengetik...', 'bot');

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ contents: history })
      });
      const data = await res.json();
      if (data.error) {
        loading.textContent = 'Error: ' + data.error;
        loading.classList.add('err');
      } else {
        loading.textContent = data.reply;
        history.push({ role: 'model', parts: [{ text: data.reply }] });
      }
    } catch (err) {
      loading.textContent = 'Gagal terhubung ke server Termux.';
      loading.classList.add('err');
    } finally {
      btn.disabled = false;
      input.focus();
    }
  });
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML.encode("utf-8"))

    def do_POST(self):
        if self.path != "/api/chat":
            self.send_error(404)
            return
        if not API_KEY:
            self._json(500, {"error": "GEMINI_API_KEY belum diisi di file .env"})
            return

        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent?key={API_KEY}"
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
            self._json(500, {"error": str(e)})

    def _json(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    print(f"Web UI aktif! Buka Chrome HP dan akses: http://localhost:{PORT}")
    print("Tekan CTRL + C untuk berhenti.")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
