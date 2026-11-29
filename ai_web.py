import json
import os
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, HTTPServer

PORT = 8080

def load_env():
    env = dict(os.environ)
    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    if os.path.exists(env_path):
        for line in open(env_path, encoding="utf-8", errors="ignore"):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip("\"'")
                if k and not env.get(k):
                    env[k] = v
    return env

ENV = load_env()
KEYS = {
    "gemini": ENV.get("GEMINI_API_KEY") or ENV.get("GOOGLE_API_KEY") or "",
    "openrouter": ENV.get("OPENROUTER_API_KEY") or "",
    "groq": ENV.get("GROQ_API_KEY") or "",
}

AUTO_CHAIN = [
    ("gemini", "gemini-3.5-flash-lite"),
    ("gemini", "gemini-3.8-flash"),
    ("openrouter", "openrouter/free"),
    ("groq", "llama-3.3-70b-versatile"),
]

def to_openai_messages(contents):
    msgs = []
    for item in contents:
        role = "assistant" if item.get("role") == "model" else "user"
        text = "".join(p.get("text", "") for p in item.get("parts", []))
        msgs.append({"role": role, "content": text})
    return msgs

def call_provider(provider, model, contents):
    key = KEYS.get(provider, "").strip()
    if not key:
        raise RuntimeError(f"API key {provider} belum diisi")

    if provider == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        payload = {"contents": contents}
        headers = {"Content-Type": "application/json"}
    elif provider == "openrouter":
        url = "https://openrouter.ai/api/v1/chat/completions"
        payload = {"model": model, "messages": to_openai_messages(contents)}
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
            "HTTP-Referer": "http://localhost:8080",
            "X-Title": "Termux Gemini WebUI",
        }
    elif provider == "groq":
        url = "https://api.groq.com/openai/v1/chat/completions"
        payload = {"model": model, "messages": to_openai_messages(contents)}
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
            "User-Agent": "Termux-Gemini-WebUI/2.0",
        }
    else:
        raise RuntimeError(f"Provider tidak dikenal: {provider}")

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        result = json.loads(resp.read().decode("utf-8"))
        if provider == "gemini":
            return result["candidates"][0]["content"]["parts"][0]["text"]
        return result["choices"][0]["message"]["content"]

HTML = r"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>Termux AI Router WebUI</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }
  body { background: #0f172a; color: #e2e8f0; height: 100dvh; display: flex; flex-direction: column; }
  header { padding: 10px 14px; background: #1e293b; border-bottom: 1px solid #334155; display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  header h1 { font-size: 15px; font-weight: 700; color: #38bdf8; white-space: nowrap; }
  .controls { display: flex; align-items: center; gap: 6px; }
  select { background: #0f172a; color: #e2e8f0; border: 1px solid #475569; border-radius: 8px; padding: 5px 8px; font-size: 12px; outline: none; max-width: 165px; }
  .btn-clear { background: #334155; color: #f8fafc; border: none; border-radius: 8px; padding: 6px 10px; font-size: 12px; font-weight: 600; cursor: pointer; }
  #chat { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 12px; }
  .msg { max-width: 88%; padding: 10px 14px; border-radius: 16px; line-height: 1.55; font-size: 14.5px; word-wrap: break-word; }
  .user { align-self: flex-end; background: #2563eb; color: #fff; border-bottom-right-radius: 4px; white-space: pre-wrap; }
  .bot { align-self: flex-start; background: #1e293b; color: #f1f5f9; border: 1px solid #334155; border-bottom-left-radius: 4px; }
  .err { background: #7f1d1d; border-color: #ef4444; color: #fecaca; }
  .badge { display: inline-block; font-size: 11px; color: #94a3b8; background: #0f172a; border: 1px solid #334155; padding: 2px 8px; border-radius: 99px; margin-bottom: 6px; }
  .bot p { margin-bottom: 8px; }
  .bot p:last-child { margin-bottom: 0; }
  .bot ul { margin: 6px 0 8px 18px; }
  .bot li { margin-bottom: 4px; }
  .bot h3, .bot h4 { margin: 10px 0 6px; color: #38bdf8; font-size: 15px; }
  .bot code { background: #0f172a; color: #7dd3fc; padding: 2px 5px; border-radius: 5px; font-family: monospace; font-size: 13px; }
  .code-wrap { margin: 8px 0; background: #020617; border: 1px solid #334155; border-radius: 10px; overflow: hidden; }
  .code-head { display: flex; justify-content: space-between; align-items: center; padding: 5px 10px; background: #0f172a; border-bottom: 1px solid #1e293b; font-size: 11px; color: #94a3b8; }
  .copy-btn { background: #1e293b; color: #38bdf8; border: 1px solid #334155; border-radius: 6px; padding: 2px 8px; font-size: 11px; cursor: pointer; }
  .code-wrap pre { padding: 10px; overflow-x: auto; font-family: monospace; font-size: 13px; line-height: 1.45; color: #e2e8f0; }
  .code-wrap pre code { background: none; color: inherit; padding: 0; }
  form { display: flex; gap: 8px; padding: 10px 12px; background: #1e293b; border-top: 1px solid #334155; align-items: flex-end; }
  textarea { flex: 1; padding: 10px 14px; border-radius: 20px; border: 1px solid #475569; background: #0f172a; color: #fff; font-size: 15px; outline: none; resize: none; max-height: 120px; line-height: 1.4; }
  textarea:focus { border-color: #38bdf8; }
  button[type="submit"] { padding: 10px 16px; border: none; border-radius: 99px; background: #38bdf8; color: #0f172a; font-weight: 700; font-size: 14px; cursor: pointer; }
  button:disabled { opacity: 0.5; }
</style>
</head>
<body>
  <header>
    <h1>AI Router UI</h1>
    <div class="controls">
      <select id="model">
        <option value="auto" selected>Auto-Route (Fallback)</option>
        <option value="gemini:gemini-3.5-flash-lite">Gemini 3.5 Lite</option>
        <option value="gemini:gemini-3.8-flash">Gemini 3.8 Flash</option>
        <option value="openrouter:openrouter/free">OpenRouter Free</option>
        <option value="groq:llama-3.3-70b-versatile">Groq Llama 3.3</option>
      </select>
      <button class="btn-clear" id="clearBtn" type="button">Clear</button>
    </div>
  </header>
  <div id="chat">
    <div class="msg bot"><p>Halo! Mode <strong>Auto-Route</strong> aktif. Jika Gemini limit atau antre, pesan otomatis dialihkan ke provider cadangan.</p></div>
  </div>
  <form id="form">
    <textarea id="input" rows="1" placeholder="Ketik pesan..." required></textarea>
    <button id="btn" type="submit">Kirim</button>
  </form>
<script>
  const chat = document.getElementById('chat');
  const form = document.getElementById('form');
  const input = document.getElementById('input');
  const btn = document.getElementById('btn');
  const modelSelect = document.getElementById('model');
  const clearBtn = document.getElementById('clearBtn');
  let history = [];

  function escapeHtml(str) {
    return str.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function renderMarkdown(text) {
    const codeBlocks = [];
    let md = escapeHtml(text).replace(/```(\w*)\n([\s\S]*?)```/g, (_, lang, code) => {
      const idx = codeBlocks.length;
      const label = lang || 'code';
      codeBlocks.push(
        `<div class="code-wrap"><div class="code-head"><span>${label}</span><button type="button" class="copy-btn" onclick="copyCode(this)">Salin</button></div><pre><code>${code.trimEnd()}</code></pre></div>`
      );
      return `@@CODEBLOCK_${idx}@@`;
    });

    md = md.replace(/`([^`]+)`/g, '<code>$1</code>');
    md = md.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    md = md.replace(/\*(.+?)\*/g, '<em>$1</em>');
    md = md.replace(/^### (.+)$/gm, '<h4>$1</h4>');
    md = md.replace(/^## (.+)$/gm, '<h3>$1</h3>');
    md = md.replace(/^# (.+)$/gm, '<h3>$1</h3>');

    const lines = md.split('\n');
    let html = '', inList = false;
    for (const line of lines) {
      if (/^[\*-] (.+)/.test(line)) {
        if (!inList) { html += '<ul>'; inList = true; }
        html += '<li>' + line.replace(/^[\*-] /, '') + '</li>';
      } else {
        if (inList) { html += '</ul>'; inList = false; }
        if (line.trim() === '') continue;
        if (line.startsWith('<h') || line.startsWith('@@CODEBLOCK_')) html += line;
        else html += '<p>' + line + '</p>';
      }
    }
    if (inList) html += '</ul>';

    codeBlocks.forEach((block, i) => {
      html = html.replace(`@@CODEBLOCK_${i}@@`, block);
    });
    return html;
  }

  window.copyCode = function(el) {
    const code = el.closest('.code-wrap').querySelector('code').textContent;
    navigator.clipboard.writeText(code).then(() => {
      el.textContent = 'Disalin!';
      setTimeout(() => el.textContent = 'Salin', 1500);
    });
  };

  function addMsg(content, cls, isHtml = false) {
    const div = document.createElement('div');
    div.className = 'msg ' + cls;
    if (isHtml) div.innerHTML = content;
    else div.textContent = content;
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
    return div;
  }

  input.addEventListener('input', () => {
    input.style.height = 'auto';
    input.style.height = Math.min(input.scrollHeight, 120) + 'px';
  });

  clearBtn.addEventListener('click', () => {
    history = [];
    chat.innerHTML = '<div class="msg bot"><p>Obrolan dibersihkan.</p></div>';
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    addMsg(text, 'user');
    history.push({ role: 'user', parts: [{ text }] });
    input.value = '';
    input.style.height = 'auto';
    btn.disabled = true;
    const loading = addMsg('Merouting...', 'bot');

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ route: modelSelect.value, contents: history })
      });
      const data = await res.json();
      if (data.error) {
        loading.textContent = 'Error: ' + data.error;
        loading.classList.add('err');
        history.pop();
      } else {
        const icon = data.fallback ? '🔀' : '⚡';
        const badge = `<div class="badge">${icon} ${escapeHtml(data.used_model)}</div>`;
        loading.innerHTML = badge + renderMarkdown(data.reply);
        history.push({ role: 'model', parts: [{ text: data.reply }] });
      }
    } catch (err) {
      loading.textContent = 'Gagal terhubung ke server Termux.';
      loading.classList.add('err');
      history.pop();
    } finally {
      btn.disabled = false;
      chat.scrollTop = chat.scrollHeight;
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

        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        contents = body.get("contents", [])
        route = body.get("route", "auto")

        if route == "auto":
            targets = [(p, m) for p, m in AUTO_CHAIN if KEYS.get(p)]
        else:
            p, m = route.split(":", 1)
            targets = [(p, m)]

        if not targets:
            self._json(500, {"error": "Belum ada API key yang diisi di .env"})
            return

        errors = []
        for idx, (provider, model) in enumerate(targets):
            try:
                reply = call_provider(provider, model, contents)
                self._json(200, {
                    "reply": reply,
                    "used_model": f"{provider}/{model}",
                    "fallback": idx > 0,
                })
                return
            except urllib.error.HTTPError as e:
                errors.append(f"{provider}/{model}: HTTP {e.code}")
            except Exception as e:
                errors.append(f"{provider}/{model}: {str(e)[:80]}")

        self._json(502, {"error": "Semua rute gagal -> " + " | ".join(errors)})

    def _json(self, code, data):
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    active = [p for p, k in KEYS.items() if k]
    print(f"AI Router WebUI aktif di http://localhost:{PORT}")
    print(f"Provider aktif: {', '.join(active) if active else 'TIDAK ADA (cek .env)'}")
    print("Tekan CTRL + C untuk berhenti.")
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
