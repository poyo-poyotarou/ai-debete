from __future__ import annotations

import threading
import time
from pathlib import Path

from flask import Flask, jsonify, render_template_string, request
from playwright.sync_api import BrowserContext, Page, TimeoutError as PlaywrightTimeoutError, sync_playwright

app = Flask(__name__)
BASE = Path(__file__).resolve().parent
PROFILE = BASE / "browser-profile"
_lock = threading.RLock()
_pw = None
_context: BrowserContext | None = None
_pages: dict[str, Page] = {}
_status = {"ready": False, "message": "ブラウザ未起動"}
_answers = {"chatgpt": "", "qwen": ""}

HTML = """
<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AI Debate</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#10141d;color:#edf2fa;font:15px system-ui,sans-serif}
main{max-width:1100px;margin:32px auto;padding:0 18px}h1{font-size:28px}
.panel{background:#1b2331;border:1px solid #303b4e;border-radius:14px;padding:18px;margin:16px 0}
button{background:#6d8cff;color:white;border:0;border-radius:9px;padding:11px 16px;font-weight:650;cursor:pointer;margin:4px}
button:disabled{opacity:.5}textarea{width:100%;min-height:110px;background:#0f1520;color:white;border:1px solid #3b4960;border-radius:9px;padding:12px;font:inherit}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}.answer{white-space:pre-wrap;overflow-wrap:anywhere;background:#0f1520;border-radius:9px;padding:14px;min-height:180px;max-height:480px;overflow:auto}
small{color:#aab7ca}.status{color:#a8c0ff}@media(max-width:700px){.grid{grid-template-columns:1fr}}
</style></head>
<body><main>
<h1>AI Debate <small>Qwen × ChatGPT</small></h1>
<section class="panel">
<p class="status" id="status">ブラウザ未起動</p>
<button onclick="openBrowser()">ブラウザを開く</button>
<button onclick="refreshAnswers()">回答を再取得</button>
<p><small>最初にブラウザ画面で各サービスへ手動ログインしてください。</small></p>
</section>
<section class="panel">
<label for="topic">議題・質問</label>
<textarea id="topic" placeholder="例：ローカルAIとクラウドAI、今後主流になるのはどちら？"></textarea>
<p><button id="send" onclick="sendBoth()">両方に送信</button></p>
<p id="notice" class="status"></p>
</section>
<div class="grid">
<section class="panel"><h2>ChatGPT</h2><div id="chatgpt" class="answer">まだ回答はありません。</div></section>
<section class="panel"><h2>Qwen</h2><div id="qwen" class="answer">まだ回答はありません。</div></section>
</div>
</main>
<script>
async function api(path, body) {
 const r = await fetch(path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});
 const j = await r.json(); if(!r.ok) throw new Error(j.error||'エラー'); return j;
}
async function openBrowser(){try{const j=await api('/api/open',{});document.querySelector('#status').textContent=j.message;}catch(e){alert(e.message)}}
async function sendBoth(){
 const topic=document.querySelector('#topic').value.trim();if(!topic)return alert('議題を入力してください');
 const b=document.querySelector('#send');b.disabled=true;document.querySelector('#notice').textContent='送信中…';
 try{const j=await api('/api/send',{topic});document.querySelector('#notice').textContent=j.message;await refreshAnswers();}
 catch(e){document.querySelector('#notice').textContent=e.message;}
 finally{b.disabled=false;}
}
async function refreshAnswers(){try{const j=await api('/api/answers');for(const k of ['chatgpt','qwen'])document.querySelector('#'+k).textContent=j.answers[k]||'回答をまだ取得できません。ブラウザで確認してください。';document.querySelector('#status').textContent=j.status;}catch(e){document.querySelector('#status').textContent=e.message}}
refreshAnswers();setInterval(refreshAnswers,5000);
</script></body></html>
"""

def _start_browser():
    global _pw, _context
    if _context:
        return
    PROFILE.mkdir(exist_ok=True)
    _pw = sync_playwright().start()
    _context = _pw.chromium.launch_persistent_context(
        user_data_dir=str(PROFILE),
        headless=False,
        executable_path="/usr/bin/chromium",
        args=["--no-sandbox", "--disable-dev-shm-usage"],
        viewport={"width": 1360, "height": 900},
    )
    _status.update(ready=True, message="ブラウザ起動済み。noVNC画面でログインしてください。")

def _get_page(key: str) -> Page | None:
    return _pages.get(key)

def _open_pages():
    assert _context
    urls = {"chatgpt": "https://chatgpt.com/", "qwen": "https://chat.qwen.ai/"}
    for key, url in urls.items():
        page = _pages.get(key)
        if page is None or page.is_closed():
            page = _context.new_page()
            _pages[key] = page
        page.goto(url, wait_until="domcontentloaded", timeout=60000)

def _composer(page: Page):
    # UI selectors may change; prefer visible editable controls.
    candidates = page.locator('textarea, [contenteditable="true"], [role="textbox"]')
    for i in range(min(candidates.count(), 12)):
        item = candidates.nth(i)
        try:
            if item.is_visible() and item.is_enabled():
                return item
        except Exception:
            pass
    return None

def _send_one(page: Page, topic: str):
    box = _composer(page)
    if box is None:
        raise RuntimeError("入力欄が見つかりません。ログイン状態と画面を確認してください。")
    box.click()
    box.fill(topic)
    box.press("Enter")
    
def _read_answer(page: Page) -> str:
    # Common selectors, best-effort only. The UI can change at any time.
    selectors = [
        '[data-message-author-role="assistant"]',
        '[data-testid*="conversation-turn"]',
        '.markdown',
        '[class*="prose"]',
    ]
    for selector in selectors:
        nodes = page.locator(selector)
        try:
            count = nodes.count()
            for i in range(count - 1, max(-1, count - 4), -1):
                txt = nodes.nth(i).inner_text(timeout=1500).strip()
                if len(txt) > 30:
                    return txt[-12000:]
        except Exception:
            continue
    return ""

@app.get("/")
def index():
    return render_template_string(HTML)

@app.post("/api/open")
def open_browser():
    try:
        with _lock:
            _start_browser()
            _open_pages()
        return jsonify(message="ChatGPTとQwenを開きました。noVNC画面で手動ログインしてください。")
    except Exception as exc:
        _status["message"] = f"起動エラー: {exc}"
        return jsonify(error=_status["message"]), 500

@app.post("/api/send")
def send():
    data = request.get_json(silent=True) or {}
    topic = str(data.get("topic", "")).strip()
    if not topic:
        return jsonify(error="議題が空です。"), 400
    if len(topic) > 8000:
        return jsonify(error="議題は8000文字以内にしてください。"), 400
    try:
        with _lock:
            if not _context:
                _start_browser()
                _open_pages()
            for key in ("chatgpt", "qwen"):
                page = _get_page(key)
                if page is None or page.is_closed():
                    raise RuntimeError(f"{key}のタブがありません。「ブラウザを開く」を押してください。")
                _send_one(page, topic)
        return jsonify(message="両方に送信しました。回答を待っています。")
    except Exception as exc:
        return jsonify(error=str(exc)), 500

@app.get("/api/answers")
def answers():
    with _lock:
        for key, page in list(_pages.items()):
            try:
                if page and not page.is_closed():
                    found = _read_answer(page)
                    if found:
                        _answers[key] = found
            except Exception:
                pass
    return jsonify(answers=_answers, status=_status["message"])

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=False)
