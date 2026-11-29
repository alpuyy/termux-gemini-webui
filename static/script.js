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
      if (line.startsWith('<h') || line.startsWith('@@CODEBLOCK_')) {
        html += line;
      } else {
        html += '<p>' + line + '</p>';
      }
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
  chat.innerHTML = '<div class="msg bot"><p>Obrolan dibersihkan. Ada yang bisa dibantu?</p></div>';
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
  const loading = addMsg('Mengetik...', 'bot');

  try {
    const res = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: modelSelect.value, contents: history })
    });
    const data = await res.json();
    if (data.error) {
      loading.textContent = 'Error: ' + data.error;
      loading.classList.add('err');
      history.pop();
    } else {
      loading.innerHTML = renderMarkdown(data.reply);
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
