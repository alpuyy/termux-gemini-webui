import json
import os
import time
import uuid
import urllib.request
import urllib.error
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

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

ROUTES = [
    {"id": "gemini:gemini-3.5-flash-lite", "provider": "gemini", "model": "gemini-3.5-flash-lite", "enabled": True, "ok": 0, "err": 0, "total_ms": 0},
    {"id": "gemini:gemini-3.8-flash", "provider": "gemini", "model": "gemini-3.8-flash", "enabled": True, "ok": 0, "err": 0, "total_ms": 0},
    {"id": "openrouter:openrouter/free", "provider": "openrouter", "model": "openrouter/free", "enabled": True, "ok": 0, "err": 0, "total_ms": 0},
    {"id": "groq:llama-3.3-70b-versatile", "provider": "groq", "model": "llama-3.3-70b-versatile", "enabled": True, "ok": 0, "err": 0, "total_ms": 0},
]

STATS = {
    "total_requests": 0,
    "total_fallbacks": 0,
    "total_errors": 0,
    "proxy_requests": 0,
}
LOGS = []

def add_log(source, route_label, ok, ms, detail=""):
    LOGS.insert(0, {
        "time": datetime.now().strftime("%H:%M:%S"),
        "source": source,
        "route": route_label,
        "ok": ok,
        "ms": ms,
        "detail": detail,
    })
    if len(LOGS) > 30:
        LOGS.pop()

def contents_to_openai(contents):
    msgs = []
    for item in contents:
        role = "assistant" if item.get("role") == "model" else "user"
        text = "".join(p.get("text", "") for p in item.get("parts", []))
        msgs.append({"role": role, "content": text})
    return msgs

def openai_to_gemini(messages):
    system_parts = []
    contents = []
    for m in messages:
        role = m.get("role", "user")
        content = m.get("content", "")
        if isinstance(content, list):
            content = "".join(c.get("text", "") for c in content if isinstance(c, dict))
        if role == "system":
            system_parts.append({"text": str(content)})
        else:
            g_role = "model" if role == "assistant" else "user"
            contents.append({"role": g_role, "parts": [{"text": str(content)}]})
    if not contents:
        contents = [{"role": "user", "parts": [{"text": "Halo"}]}]
    return contents, system_parts

def call_provider(provider, model, messages):
    key = KEYS.get(provider, "").strip()
    if not key:
        raise RuntimeError(f"API key {provider} belum diisi")

    if provider == "gemini":
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
        contents, system_parts = openai_to_gemini(messages)
        payload = {"contents": contents}
        if system_parts:
            payload["systemInstruction"] = {"parts": system_parts}
        headers = {"Content-Type": "application/json"}
    elif provider == "openrouter":
        url = "https://openrouter.ai/api/v1/chat/completions"
        payload = {"model": model, "messages": messages}
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
            "HTTP-Referer": f"http://localhost:{PORT}",
            "X-Title": "Termux AI Router",
        }
    elif provider == "groq":
        url = "https://api.groq.com/openai/v1/chat/completions"
        payload = {"model": model, "messages": messages}
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {key}",
            "User-Agent": "Termux-AI-Router/3.0",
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

def find_route_obj(provider, model):
    for r in ROUTES:
        if r["provider"] == provider and r["model"] == model:
            return r
    return None

def execute_route(route_choice, messages, source="WEB"):
    STATS["total_requests"] += 1
    if source == "PROXY":
        STATS["proxy_requests"] += 1

    if route_choice in ("auto", "", None):
        targets = [(r["provider"], r["model"]) for r in ROUTES if r["enabled"] and KEYS.get(r["provider"])]
    elif ":" in route_choice:
        p, m = route_choice.split(":", 1)
        targets = [(p, m)]
    elif "/" in route_choice and route_choice.split("/", 1)[0] in KEYS:
        p, m = route_choice.split("/", 1)
        targets = [(p, m)]
    else:
        targets = [(r["provider"], r["model"]) for r in ROUTES if r["enabled"] and KEYS.get(r["provider"])]

    if not targets:
        STATS["total_errors"] += 1
        add_log(source, "none", False, 0, "Tidak ada rute aktif / API key kosong")
        raise RuntimeError("Tidak ada rute aktif atau API key belum diisi di .env")

    errors = []
    for idx, (provider, model) in enumerate(targets):
        t0 = time.time()
        r_obj = find_route_obj(provider, model)
        label = f"{provider}/{model}"
        try:
            reply = call_provider(provider, model, messages)
            ms = int((time.time() - t0) * 1000)
            if r_obj:
                r_obj["ok"] += 1
                r_obj["total_ms"] += ms
            if idx > 0:
                STATS["total_fallbacks"] += 1
            add_log(source, label, True, ms, "Fallback" if idx > 0 else "OK")
            return reply, label, idx > 0, ms
        except urllib.error.HTTPError as e:
            ms = int((time.time() - t0) * 1000)
            if r_obj:
                r_obj["err"] += 1
            msg = f"HTTP {e.code}"
            errors.append(f"{label}: {msg}")
            add_log(source, label, False, ms, msg)
        except Exception as e:
            ms = int((time.time() - t0) * 1000)
            if r_obj:
                r_obj["err"] += 1
            msg = str(e)[:60]
            errors.append(f"{label}: {msg}")
            add_log(source, label, False, ms, msg)

    STATS["total_errors"] += 1
    raise RuntimeError("Semua rute gagal -> " + " | ".join(errors))

HTML = r"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0">
<title>Termux AI Router</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; font-family: system-ui, -apple-system, sans-serif; }
  body { background: #0f172a; color: #e2e8f0; height: 100dvh; display: flex; flex-direction: column; }
  header { padding: 10px 12px; background: #1e293b; border-bottom: 1px solid #334155; display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
  .brand { display: flex; align-items: center; gap: 8px; }
  header h1 { font-size: 15px; font-weight: 700; color: #38bdf8; }
  .tabs { display: flex; background: #0f172a; border: 1px solid #334155; border-radius: 8px; padding: 2px; }
  .tab-btn { background: transparent; color: #94a3b8; border: none; padding: 5px 10px; font-size: 12px; font-weight: 600; border-radius: 6px; cursor: pointer; }
  .tab-btn.active { background: #38bdf8; color: #0f172a; }
  .controls { display: flex; align-items: center; gap: 6px; }
  select { background: #0f172a; color: #e2e8f0; border: 1px solid #475569; border-radius: 8px; padding: 5px 8px; font-size: 12px; outline: none; max-width: 150px; }
  .btn-sm { background: #334155; color: #f8fafc; border: none; border-radius: 7px; padding: 5px 9px; font-size: 12px; font-weight: 600; cursor: pointer; }
  .btn-sm:hover { background: #475569; }
  .view { flex: 1; display: none; flex-direction: column; overflow: hidden; }
  .view.active { display: flex; }

  /* Chat View */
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

  /* Dashboard View */
  #dashContent { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 14px; max-width: 820px; width: 100%; margin: 0 auto; }
  .grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
  @media (min-width: 600px) { .grid { grid-template-columns: repeat(4, 1fr); } }
  .card { background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 12px; }
  .stat-label { font-size: 11px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.5px; }
  .stat-val { font-size: 22px; font-weight: 700; color: #38bdf8; margin-top: 4px; }
  .sec-title { font-size: 13px; font-weight: 700; color: #cbd5e1; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; }
  .proxy-box { background: #020617; border: 1px solid #334155; border-radius: 8px; padding: 10px; font-family: monospace; font-size: 12px; color: #7dd3fc; line-height: 1.6; overflow-x: auto; }
  .route-item { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 10px; background: #0f172a; border: 1px solid #334155; border-radius: 10px; margin-bottom: 8px; flex-wrap: wrap; }
  .route-info { display: flex; flex-direction: column; gap: 3px; }
  .route-name { font-size: 13px; font-weight: 700; color: #f1f5f9; }
  .route-meta { font-size: 11px; color: #94a3b8; }
  .pill { display: inline-block; padding: 1px 6px; border-radius: 99px; font-size: 10px; font-weight: 700; margin-left: 5px; }
  .pill-ok { background: #064e3b; color: #6ee7b7; }
  .pill-no { background: #7f1d1d; color: #fca5a5; }
  .route-actions { display: flex; gap: 5px; align-items: center; }
  .log-item { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 7px 0; border-bottom: 1px solid #334155; font-size: 12px; }
  .log-item:last-child { border-bottom: none; }
  .log-ok { color: #34d399; font-weight: 600; }
  .log-err { color: #f87171; font-weight: 600; }
</style>
</head>
<body>
  <header>
    <div class="brand">
      <h1>AI Router</h1>
      <div class="tabs">
        <button class="tab-btn active" id="tabChat" type="button">Chat</button>
        <button class="tab-btn" id="tabDash" type="button">Dashboard</button>
      </div>
    </div>
    <div class="controls" id="chatControls">
      <select id="model">
        <option value="auto" selected>Auto-Route</option>
        <option value="gemini:gemini-3.5-flash-lite">Gemini 3.5 Lite</option>
        <option value="gemini:gemini-3.8-flash">Gemini 3.8 Flash</option>
        <option value="openrouter:openrouter/free">OpenRouter Free</option>
        <option value="groq:llama-3.3-70b-versatile">Groq Llama 3.3</option>
      </select>
      <button class="btn-sm" id="clearBtn" type="button">Clear</button>
    </div>
  </header>

  <div class="view active" id="chatView">
    <div id="chat">
      <div class="msg bot"><p>Halo! Mode <strong>Auto-Route</strong> &amp; <strong>API Proxy</strong> aktif. Buka tab <strong>Dashboard</strong> untuk memantau rute, tes ping, atau menyalin alamat API lokal.</p></div>
    </div>
    <form id="form">
      <textarea id="input" rows="1" placeholder="Ketik pesan..." required></textarea>
      <button id="btn" type="submit">Kirim</button>
    </form>
  </div>

  <div class="view" id="dashView">
    <div id="dashContent">
      <div class="grid">
        <div class="card"><div class="stat-label">Total Request</div><div class="stat-val" id="stTotal">0</div></div>
        <div class="card"><div class="stat-label">Auto-Fallback</div><div class="stat-val" id="stFallback">0</div></div>
        <div class="card"><div class="stat-label">API Proxy</div><div class="stat-val" id="stProxy">0</div></div>
        <div class="card"><div class="stat-label">Total Error</div><div class="stat-val" id="stErr" style="color:#f87171">0</div></div>
      </div>

      <div class="card">
        <div class="sec-title">
          <span>OpenAI-Compatible API Proxy</span>
          <button class="btn-sm" type="button" onclick="copyProxy()">Salin Base URL</button>
        </div>
        <div class="proxy-box">
          Base URL : http://127.0.0.1:8080/v1<br>
          Endpoint : POST /v1/chat/completions<br>
          Model    : auto (atau provider/model)<br>
          API Key  : termux-local (isi bebas)
        </div>
      </div>

      <div class="card">
        <div class="sec-title">
          <span>Urutan Auto-Fallback &amp; Status Provider</span>
          <button class="btn-sm" type="button" onclick="loadDash()">Refresh</button>
        </div>
        <div id="routeList">Memuat...</div>
      </div>

      <div class="card">
        <div class="sec-title"><span>Log Aktivitas Terbaru</span></div>
        <div id="logList" style="color:#94a3b8;font-size:12px;">Belum ada aktivitas.</div>
      </div>
    </div>
  </div>

<script>
  const chat = document.getElementById('chat');
  const form = document.getElementById('form');
  const input = document.getElementById('input');
  const btn = document.getElementById('btn');
  const modelSelect = document.getElementById('model');
  const clearBtn = document.getElementById('clearBtn');
  const tabChat = document.getElementById('tabChat');
  const tabDash = document.getElementById('tabDash');
  const chatView = document.getElementById('chatView');
  const dashView = document.getElementById('dashView');
  const chatControls = document.getElementById('chatControls');
  let history = [];

  tabChat.onclick = () => {
    tabChat.classList.add('active'); tabDash.classList.remove('active');
    chatView.classList.add('active'); dashView.classList.remove('active');
    chatControls.style.display = 'flex';
  };
  tabDash.onclick = () => {
    tabDash.classList.add('active'); tabChat.classList.remove('active');
    dashView.classList.add('active'); chatView.classList.remove('active');
    chatControls.style.display = 'none';
    loadDash();
  };

  function escapeHtml(str) {
    return String(str).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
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
    codeBlocks.forEach((block, i) => { html = html.replace(`@@CODEBLOCK_${i}@@`, block); });
    return html;
  }

  window.copyCode = (el) => {
    const code = el.closest('.code-wrap').querySelector('code').textContent;
    navigator.clipboard.writeText(code).then(() => {
      el.textContent = 'Disalin!';
      setTimeout(() => el.textContent = 'Salin', 1500);
    });
  };
  window.copyProxy = () => {
    navigator.clipboard.writeText('http://127.0.0.1:8080/v1');
    alert('Base URL disalin: http://127.0.0.1:8080/v1');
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
        const badge = `<div class="badge">${icon} ${escapeHtml(data.used_model)} • ${data.ms}ms</div>`;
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

  async function loadDash() {
    const res = await fetch('/api/stats');
    const data = await res.json();
    document.getElementById('stTotal').textContent = data.stats.total_requests;
    document.getElementById('stFallback').textContent = data.stats.total_fallbacks;
    document.getElementById('stProxy').textContent = data.stats.proxy_requests;
    document.getElementById('stErr').textContent = data.stats.total_errors;

    const rList = document.getElementById('routeList');
    rList.innerHTML = data.routes.map((r, i) => {
      const hasKey = data.keys[r.provider];
      const avg = r.ok ? Math.round(r.total_ms / r.ok) + 'ms' : '-';
      const keyBadge = hasKey ? '<span class="pill pill-ok">KEY OK</span>' : '<span class="pill pill-no">NO KEY</span>';
      return `<div class="route-item">
        <div class="route-info">
          <div class="route-name">#${i + 1} ${escapeHtml(r.provider)}/${escapeHtml(r.model)} ${keyBadge}</div>
          <div class="route-meta">Sukses: ${r.ok} | Gagal: ${r.err} | Rata-rata: ${avg}</div>
        </div>
        <div class="route-actions">
          <button class="btn-sm" onclick="routeAction('up', ${i})">▲</button>
          <button class="btn-sm" onclick="routeAction('down', ${i})">▼</button>
          <button class="btn-sm" style="background:${r.enabled ? '#0284c7' : '#475569'}" onclick="routeAction('toggle', ${i})">${r.enabled ? 'ON' : 'OFF'}</button>
          <button class="btn-sm" onclick="pingRoute('${r.id}', this)">Ping</button>
        </div>
      </div>`;
    }).join('');

    const lList = document.getElementById('logList');
    if (!data.logs.length) {
      lList.innerHTML = 'Belum ada aktivitas.';
    } else {
      lList.innerHTML = data.logs.map(l => `
        <div class="log-item">
          <span><strong>[${l.time}]</strong> [${l.source}] ${escapeHtml(l.route)}</span>
          <span class="${l.ok ? 'log-ok' : 'log-err'}">${l.ok ? l.ms + 'ms (' + escapeHtml(l.detail) + ')' : escapeHtml(l.detail)}</span>
        </div>
      `).join('');
    }
  }

  window.routeAction = async (action, index) => {
    await fetch('/api/routes', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action, index })
    });
    loadDash();
  };

  window.pingRoute = async (routeId, el) => {
    const old = el.textContent;
    el.textContent = '...';
    el.disabled = true;
    try {
      const res = await fetch('/api/ping', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ route: routeId })
      });
      const d = await res.json();
      alert(d.ok ? `SUKSES (${d.ms}ms): ${d.reply}` : `GAGAL: ${d.error}`);
    } finally {
      el.textContent = old;
      el.disabled = false;
      loadDash();
    }
  };
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")

    def _json(self, code, data):
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode("utf-8"))

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML.encode("utf-8"))
        elif self.path == "/api/stats":
            self._json(200, {
                "stats": STATS,
                "routes": ROUTES,
                "keys": {k: bool(v) for k, v in KEYS.items()},
                "logs": LOGS,
            })
        elif self.path == "/v1/models":
            models = [{"id": "auto", "object": "model", "owned_by": "termux-router"}]
            for r in ROUTES:
                models.append({"id": f"{r['provider']}/{r['model']}", "object": "model", "owned_by": r["provider"]})
            self._json(200, {"object": "list", "data": models})
        else:
            self.send_error(404)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}

        if self.path == "/api/chat":
            contents = body.get("contents", [])
            route = body.get("route", "auto")
            try:
                reply, used_model, fallback, ms = execute_route(route, contents_to_openai(contents), source="WEB")
                self._json(200, {"reply": reply, "used_model": used_model, "fallback": fallback, "ms": ms})
            except Exception as e:
                self._json(502, {"error": str(e)})

        elif self.path == "/v1/chat/completions":
            messages = body.get("messages", [])
            model = body.get("model", "auto")
            try:
                reply, used_model, fallback, ms = execute_route(model, messages, source="PROXY")
                self._json(200, {
                    "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": used_model,
                    "choices": [{
                        "index": 0,
                        "message": {"role": "assistant", "content": reply},
                        "finish_reason": "stop",
                    }],
                })
            except Exception as e:
                self._json(502, {"error": {"message": str(e), "type": "router_error"}})

        elif self.path == "/api/routes":
            action = body.get("action")
            idx = int(body.get("index", -1))
            if 0 <= idx < len(ROUTES):
                if action == "toggle":
                    ROUTES[idx]["enabled"] = not ROUTES[idx]["enabled"]
                elif action == "up" and idx > 0:
                    ROUTES[idx - 1], ROUTES[idx] = ROUTES[idx], ROUTES[idx - 1]
                elif action == "down" and idx < len(ROUTES) - 1:
                    ROUTES[idx + 1], ROUTES[idx] = ROUTES[idx], ROUTES[idx + 1]
            self._json(200, {"ok": True})

        elif self.path == "/api/ping":
            route = body.get("route", "auto")
            try:
                reply, used_model, _, ms = execute_route(route, [{"role": "user", "content": "Balas singkat: OK"}], source="PING")
                self._json(200, {"ok": True, "used_model": used_model, "ms": ms, "reply": reply[:80]})
            except Exception as e:
                self._json(200, {"ok": False, "error": str(e)})
        else:
            self.send_error(404)

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    active = [p for p, k in KEYS.items() if k]
    print(f"AI Router WebUI & Dashboard : http://localhost:{PORT}")
    print(f"OpenAI-Compatible API Proxy : http://127.0.0.1:{PORT}/v1/chat/completions")
    print(f"Provider aktif              : {', '.join(active) if active else 'TIDAK ADA (cek .env)'}")
    print("Tekan CTRL + C untuk berhenti.")
    ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
