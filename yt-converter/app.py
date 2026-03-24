#!/usr/bin/env python3
"""
YouTube Link Converter — just run this file!

  pip install requests   (one-time setup)
  python youtube_converter.py

Your browser opens automatically.
"""

import re, sys, json, threading, webbrowser, os
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

try:
    import requests
except ImportError:
    print("\n❌  Run this first:  pip install requests\n")
    sys.exit(1)

CONFIG_FILE = Path.home() / ".yt_converter_key"

def save_key(key):
    CONFIG_FILE.write_text(key)

def load_key():
    try: return CONFIG_FILE.read_text().strip()
    except: return ""

def extract_id(url):
    url = url.strip()
    for p in [
        r"(?:youtube\.com/watch\?(?:.*&)?v=)([a-zA-Z0-9_-]{11})",
        r"(?:youtu\.be/)([a-zA-Z0-9_-]{11})",
        r"(?:youtube\.com/(?:embed|shorts)/)([a-zA-Z0-9_-]{11})",
    ]:
        m = re.search(p, url)
        if m: return m.group(1)
    return None

def fmt_duration(iso):
    if not iso: return "—"
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso)
    if not m: return "—"
    h, mn, s = int(m.group(1) or 0), int(m.group(2) or 0), int(m.group(3) or 0)
    return f"{h}:{mn:02d}:{s:02d}" if h else f"{mn}:{s:02d}"

def fmt_views(n):
    try: v = int(n)
    except: return "—"
    if v >= 1_000_000_000: return f"{v/1e9:.1f}B"
    if v >= 1_000_000: return f"{v/1e6:.1f}M"
    if v >= 1_000: return f"{v/1e3:.1f}K"
    return f"{v:,}"

def fetch_videos(video_ids, api_key):
    results = []
    for i in range(0, len(video_ids), 50):
        chunk = video_ids[i:i+50]
        resp = requests.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={"part": "snippet,contentDetails,statistics", "id": ",".join(chunk), "key": api_key},
            timeout=15,
        )
        data = resp.json()
        if not resp.ok:
            raise Exception(data.get("error", {}).get("message", f"API error {resp.status_code}"))
        for item in data.get("items", []):
            vid_id = item["id"]
            sn = item.get("snippet", {})
            st = item.get("statistics", {})
            cd = item.get("contentDetails", {})
            thumbs = sn.get("thumbnails", {})
            thumb = (thumbs.get("maxres") or thumbs.get("standard") or
                     thumbs.get("high") or thumbs.get("medium") or thumbs.get("default") or {}).get("url", "")
            if not thumb:
                thumb = f"https://i.ytimg.com/vi/{vid_id}/maxresdefault.jpg"
            views_raw = st.get("viewCount", "")
            results.append({
                "id": vid_id,
                "title": sn.get("title", "Unknown"),
                "link": f"https://www.youtube.com/watch?v={vid_id}",
                "channel": sn.get("channelTitle", "—"),
                "views_raw": views_raw,
                "views": fmt_views(views_raw),
                "thumbnail": thumb,
                "duration": fmt_duration(cd.get("duration")),
            })
    found = {r["id"] for r in results}
    for vid_id in video_ids:
        if vid_id not in found:
            results.append({"id": vid_id, "title": "Private or deleted video",
                "link": f"https://www.youtube.com/watch?v={vid_id}",
                "channel": "—", "views_raw": "", "views": "—",
                "thumbnail": f"https://i.ytimg.com/vi/{vid_id}/mqdefault.jpg", "duration": "—"})
    return results

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>YouTube Converter</title>
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');
*{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:#0f0f0f;--surface:#1a1a1a;--surface2:#222;--border:#2e2e2e;--border2:#3a3a3a;
  --text:#f1f1f1;--muted:#888;--hint:#555;
  --red:#ff0000;--red2:#cc0000;--red-dim:rgba(255,0,0,.12);
  --green:#22c55e;--green-dim:rgba(34,197,94,.12);
  --radius:10px;--radius-sm:7px;
}
body{font-family:'Inter',sans-serif;background:var(--bg);color:var(--text);min-height:100vh;padding:0}
/* Layout */
.layout{display:grid;grid-template-columns:340px 1fr;min-height:100vh}
.sidebar{background:var(--surface);border-right:1px solid var(--border);padding:1.5rem;display:flex;flex-direction:column;gap:1.25rem;position:sticky;top:0;height:100vh;overflow-y:auto}
.main{padding:1.5rem;overflow-y:auto}
/* Header */
.logo{display:flex;align-items:center;gap:10px}
.logo-icon{background:var(--red);width:32px;height:32px;border-radius:8px;display:flex;align-items:center;justify-content:center;flex-shrink:0}
.logo-icon svg{width:16px;height:16px;fill:#fff}
.logo-text h1{font-size:16px;font-weight:600;letter-spacing:-.2px}
.logo-text p{font-size:11px;color:var(--muted);margin-top:1px}
/* Sections */
.section-label{font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:1.5px;color:var(--hint);margin-bottom:8px}
/* API Key */
.key-row{display:flex;gap:6px}
.key-input{flex:1;padding:9px 11px;background:var(--surface2);border:1px solid var(--border);border-radius:var(--radius-sm);font-family:'JetBrains Mono',monospace;font-size:12px;color:var(--text);outline:none;transition:border-color .15s;min-width:0}
.key-input:focus{border-color:var(--red)}
.key-input::placeholder{color:var(--hint)}
.key-btn{padding:9px 12px;background:var(--surface2);border:1px solid var(--border);border-radius:var(--radius-sm);color:var(--muted);font-size:11px;font-weight:600;font-family:'Inter',sans-serif;cursor:pointer;white-space:nowrap;transition:all .15s}
.key-btn:hover{border-color:var(--border2);color:var(--text)}
.key-saved{display:flex;align-items:center;gap:6px;font-size:11px;color:var(--green);margin-top:6px}
.key-dot{width:6px;height:6px;border-radius:50%;background:var(--green)}
.api-link{font-size:11px;color:var(--hint);margin-top:6px;line-height:1.5}
.api-link a{color:var(--red);text-decoration:none}
.api-link a:hover{text-decoration:underline}
/* URL input */
.drop-zone{background:var(--surface2);border:1px solid var(--border);border-radius:var(--radius);padding:12px;transition:border-color .15s;position:relative}
.drop-zone.dragover{border-color:var(--red);background:var(--red-dim)}
textarea{width:100%;min-height:160px;resize:vertical;background:transparent;border:none;font-family:'JetBrains Mono',monospace;font-size:12px;color:var(--text);outline:none;line-height:1.8;color-scheme:dark}
textarea::placeholder{color:var(--hint)}
.url-count{font-size:10px;color:var(--hint);margin-top:6px;font-family:'JetBrains Mono',monospace}
/* Buttons */
.btn-group{display:flex;flex-direction:column;gap:6px}
.btn{width:100%;padding:11px;border-radius:var(--radius-sm);font-size:13px;font-weight:600;font-family:'Inter',sans-serif;cursor:pointer;border:none;transition:all .15s;text-align:center}
.btn-primary{background:var(--red);color:#fff}
.btn-primary:hover{background:var(--red2)}
.btn-primary:disabled{opacity:.4;cursor:not-allowed}
.btn-secondary{background:var(--surface2);border:1px solid var(--border);color:var(--muted)}
.btn-secondary:hover{border-color:var(--border2);color:var(--text)}
.btn-secondary:disabled{opacity:.4;cursor:not-allowed}
/* Status */
.status{font-size:12px;color:var(--muted);display:flex;align-items:center;gap:7px;min-height:18px}
.status.err{color:#f87171}
.status.ok{color:var(--green)}
.spinner{width:12px;height:12px;border:2px solid var(--border2);border-top-color:var(--red);border-radius:50%;animation:spin .6s linear infinite;flex-shrink:0}
@keyframes spin{to{transform:rotate(360deg)}}
/* Main area */
.main-empty{display:flex;flex-direction:column;align-items:center;justify-content:center;min-height:60vh;color:var(--hint);text-align:center;gap:12px}
.main-empty svg{width:48px;height:48px;opacity:.2}
.main-empty p{font-size:13px;line-height:1.6}
/* Results header */
.results-top{display:flex;align-items:center;justify-content:space-between;margin-bottom:1rem}
.results-title{font-size:13px;font-weight:600;color:var(--text);display:flex;align-items:center;gap:8px}
.count{background:var(--red-dim);color:var(--red);font-size:11px;font-weight:600;padding:2px 8px;border-radius:20px;border:1px solid rgba(255,0,0,.2)}
.export-btns{display:flex;gap:6px}
.exp-btn{padding:6px 12px;background:var(--surface2);border:1px solid var(--border);border-radius:var(--radius-sm);font-size:11px;font-weight:600;font-family:'Inter',sans-serif;cursor:pointer;color:var(--muted);transition:all .15s}
.exp-btn:hover{border-color:var(--border2);color:var(--text)}
/* Table */
.table-wrap{overflow-x:auto;border:1px solid var(--border);border-radius:var(--radius);background:var(--surface)}
table{width:100%;border-collapse:collapse;font-size:12px}
thead th{padding:10px 14px;text-align:left;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:1.2px;color:var(--hint);border-bottom:1px solid var(--border);white-space:nowrap;background:var(--surface)}
tbody tr{border-bottom:1px solid var(--border);transition:background .1s}
tbody tr:last-child{border-bottom:none}
tbody tr:hover{background:var(--surface2)}
td{padding:12px 14px;vertical-align:middle}
.td-thumb{width:80px}
.thumb-img{width:80px;height:45px;object-fit:cover;border-radius:6px;display:block;background:var(--surface2)}
.td-title{min-width:200px;max-width:260px}
.title-text{font-weight:500;color:var(--text);font-size:12px;line-height:1.4;margin-bottom:3px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.channel-text{font-size:11px;color:var(--muted)}
.td-link{min-width:160px}
.link-a{font-family:'JetBrains Mono',monospace;font-size:10px;color:#60a5fa;text-decoration:none;word-break:break-all;line-height:1.5}
.link-a:hover{text-decoration:underline}
.td-views{white-space:nowrap;font-family:'JetBrains Mono',monospace;color:var(--text);font-size:12px}
.td-thumb-url{max-width:180px}
.thumb-url-text{font-family:'JetBrains Mono',monospace;font-size:9px;color:var(--muted);word-break:break-all;line-height:1.5}
.td-dur{white-space:nowrap;font-family:'JetBrains Mono',monospace;color:var(--text);font-size:12px}
/* TSV preview */
.tsv-section{margin-top:1.5rem;background:var(--surface);border:1px solid var(--border);border-radius:var(--radius);padding:1.25rem}
.tsv-header{display:flex;align-items:center;justify-content:space-between;margin-bottom:10px}
.tsv-label{font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:1.5px;color:var(--hint)}
.copy-btn{padding:5px 11px;background:var(--surface2);border:1px solid var(--border);border-radius:6px;font-size:11px;font-weight:600;font-family:'Inter',sans-serif;cursor:pointer;color:var(--muted);transition:all .15s}
.copy-btn:hover{border-color:var(--border2);color:var(--text)}
.copy-btn.copied{border-color:var(--green);color:var(--green)}
pre{font-family:'JetBrains Mono',monospace;font-size:10px;color:var(--muted);white-space:pre;overflow-x:auto;line-height:1.7;max-height:140px;overflow-y:auto}
/* Steps */
.steps{display:flex;flex-direction:column;gap:8px}
.step{display:flex;align-items:flex-start;gap:10px;font-size:12px;color:var(--muted);line-height:1.5}
.step-num{width:20px;height:20px;border-radius:50%;background:var(--surface2);border:1px solid var(--border);display:flex;align-items:center;justify-content:center;font-size:10px;font-weight:600;color:var(--hint);flex-shrink:0;margin-top:1px}
.step.done .step-num{background:var(--green-dim);border-color:var(--green);color:var(--green)}
.step.done{color:var(--text)}
</style>
</head>
<body>
<div class="layout">
  <!-- SIDEBAR -->
  <aside class="sidebar">
    <div class="logo">
      <div class="logo-icon"><svg viewBox="0 0 24 24"><path d="M10 16.5l6-4.5-6-4.5v9zM12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8z"/></svg></div>
      <div class="logo-text"><h1>YouTube Converter</h1><p>Title · Channel · Views · Thumbnail · Duration</p></div>
    </div>

    <!-- Step 1: API Key -->
    <div>
      <div class="section-label">Step 1 — API Key</div>
      <div class="key-row">
        <input class="key-input" type="password" id="apiKey" placeholder="AIza…" autocomplete="off" oninput="onKeyInput()">
        <button class="key-btn" onclick="saveKey()">Save</button>
      </div>
      <div class="key-saved" id="keySaved" style="display:none"><div class="key-dot"></div>Key saved on this device</div>
      <p class="api-link">No key? <a href="https://console.cloud.google.com/apis/library/youtube.googleapis.com" target="_blank">Get one free</a> → enable YouTube Data API v3 → Credentials → Create API Key</p>
    </div>

    <!-- Step 2: URLs -->
    <div>
      <div class="section-label">Step 2 — Paste URLs</div>
      <div class="drop-zone" id="dropZone">
        <textarea id="urls" placeholder="https://youtube.com/watch?v=…&#10;https://youtu.be/…&#10;https://youtube.com/shorts/…&#10;&#10;One URL per line — drag a text file here too" oninput="onUrlInput()"></textarea>
        <div class="url-count" id="urlCount">0 URLs detected</div>
      </div>
    </div>

    <!-- Step 3: Convert -->
    <div>
      <div class="section-label">Step 3 — Convert</div>
      <div class="btn-group">
        <button class="btn btn-primary" id="convertBtn" onclick="convert()">▶ Convert Links</button>
        <button class="btn btn-secondary" id="clearBtn" onclick="clearAll()">Clear</button>
      </div>
    </div>

    <div class="status" id="status"></div>
  </aside>

  <!-- MAIN -->
  <main class="main" id="main">
    <div class="main-empty" id="emptyState">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1"><circle cx="12" cy="12" r="10"/><polygon points="10,8 16,12 10,16"/></svg>
      <p>Paste YouTube URLs on the left<br>and click <strong>Convert Links</strong></p>
    </div>
    <div id="resultsSection" style="display:none">
      <div class="results-top">
        <div class="results-title">Results <span class="count" id="resultCount">0</span></div>
        <div class="export-btns">
          <button class="exp-btn" onclick="copyTSV()">Copy TSV</button>
          <button class="exp-btn" onclick="downloadCSV()">Download CSV</button>
        </div>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Thumbnail</th>
              <th>Title &amp; Channel</th>
              <th>Video Link</th>
              <th>Views</th>
              <th>Thumbnail Link</th>
              <th>Length</th>
            </tr>
          </thead>
          <tbody id="tableBody"></tbody>
        </table>
      </div>
      <div class="tsv-section">
        <div class="tsv-header">
          <span class="tsv-label">TSV — paste into Google Sheets / Excel</span>
          <button class="copy-btn" id="copyBtn2" onclick="copyTSV()">Copy</button>
        </div>
        <pre id="tsvOut"></pre>
      </div>
    </div>
  </main>
</div>

<script>
let allData = [];

// Load saved key on start
window.addEventListener('DOMContentLoaded', () => {
  fetch('/getkey').then(r=>r.json()).then(d => {
    if (d.key) {
      document.getElementById('apiKey').value = d.key;
      document.getElementById('keySaved').style.display = 'flex';
    }
  }).catch(()=>{});

  // Drag-drop support
  const dz = document.getElementById('dropZone');
  dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('dragover'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));
  dz.addEventListener('drop', e => {
    e.preventDefault(); dz.classList.remove('dragover');
    const file = e.dataTransfer.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = ev => {
        document.getElementById('urls').value = ev.target.result;
        onUrlInput();
      };
      reader.readAsText(file);
    }
  });
});

function onKeyInput() {
  document.getElementById('keySaved').style.display = 'none';
}

function saveKey() {
  const key = document.getElementById('apiKey').value.trim();
  if (!key) return;
  fetch('/savekey', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify({key}) })
    .then(() => { document.getElementById('keySaved').style.display = 'flex'; });
}

function onUrlInput() {
  const lines = document.getElementById('urls').value.split('\n').map(l=>l.trim()).filter(Boolean);
  const count = lines.filter(l => extractId(l)).length;
  document.getElementById('urlCount').textContent = count === 0 ? '0 URLs detected' : `${count} URL${count!==1?'s':''} detected`;
}

function extractId(url) {
  const patterns = [
    /(?:youtube\.com\/watch\?(?:.*&)?v=)([a-zA-Z0-9_-]{11})/,
    /(?:youtu\.be\/)([a-zA-Z0-9_-]{11})/,
    /(?:youtube\.com\/(?:embed|shorts)\/)([a-zA-Z0-9_-]{11})/,
  ];
  for (const p of patterns) { const m = url.match(p); if (m) return m[1]; }
  return null;
}

async function convert() {
  const key = document.getElementById('apiKey').value.trim();
  const raw = document.getElementById('urls').value;
  if (!key) { setStatus('Enter your API key in Step 1.', 'err'); return; }
  const lines = raw.split('\n').map(l=>l.trim()).filter(Boolean);
  if (!lines.length) { setStatus('Paste at least one URL.', 'err'); return; }

  setStatus('loading');
  document.getElementById('convertBtn').disabled = true;
  document.getElementById('resultsSection').style.display = 'none';
  document.getElementById('emptyState').style.display = 'flex';

  try {
    const resp = await fetch('/convert', {
      method: 'POST',
      headers: {'Content-Type':'application/json'},
      body: JSON.stringify({ api_key: key, urls: lines })
    });
    const data = await resp.json();
    if (data.error) throw new Error(data.error);
    allData = data.videos;
    setStatus(`${allData.length} video${allData.length!==1?'s':''} converted`, 'ok');
    renderTable(allData);
    renderTSV(allData);
    document.getElementById('emptyState').style.display = 'none';
    document.getElementById('resultsSection').style.display = '';
    document.getElementById('resultCount').textContent = allData.length;
  } catch(e) {
    setStatus('Error: ' + e.message, 'err');
  }
  document.getElementById('convertBtn').disabled = false;
}

function esc(s){ return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;') }

function renderTable(data) {
  const tbody = document.getElementById('tableBody');
  tbody.innerHTML = data.map(v => `
    <tr>
      <td class="td-thumb">
        <img class="thumb-img" src="${esc(v.thumbnail)}" loading="lazy"
          onerror="this.src='https://i.ytimg.com/vi/${esc(v.id)}/mqdefault.jpg'">
      </td>
      <td class="td-title">
        <div class="title-text">${esc(v.title)}</div>
        <div class="channel-text">${esc(v.channel)}</div>
      </td>
      <td class="td-link"><a class="link-a" href="${esc(v.link)}" target="_blank">${esc(v.link)}</a></td>
      <td class="td-views">${esc(v.views)}</td>
      <td class="td-thumb-url"><div class="thumb-url-text">${esc(v.thumbnail)}</div></td>
      <td class="td-dur">${esc(v.duration)}</td>
    </tr>`).join('');
}

function renderTSV(data) {
  const hdr = 'Title\tVideo Link\tChannel Name\tViews\tThumbnail Link\tVideo Length';
  const rows = data.map(v => [v.title, v.link, v.channel, v.views_raw||v.views, v.thumbnail, v.duration].join('\t'));
  document.getElementById('tsvOut').textContent = [hdr,...rows].join('\n');
}

async function copyTSV() {
  const text = document.getElementById('tsvOut').textContent;
  await navigator.clipboard.writeText(text).catch(()=>{});
  ['copyBtn2'].forEach(id => {
    const b = document.getElementById(id);
    if (!b) return;
    b.textContent = 'Copied!'; b.classList.add('copied');
    setTimeout(() => { b.textContent = 'Copy'; b.classList.remove('copied'); }, 1800);
  });
}

function downloadCSV() {
  const hdr = 'Title,Video Link,Channel Name,Views,Thumbnail Link,Video Length';
  const rows = allData.map(v =>
    [v.title, v.link, v.channel, v.views_raw||v.views, v.thumbnail, v.duration]
      .map(f=>`"${String(f).replace(/"/g,'""')}"`)
      .join(',')
  );
  const blob = new Blob([[hdr,...rows].join('\n')], {type:'text/csv'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'youtube_videos.csv'; a.click();
}

function clearAll() {
  document.getElementById('urls').value = '';
  document.getElementById('urlCount').textContent = '0 URLs detected';
  document.getElementById('resultsSection').style.display = 'none';
  document.getElementById('emptyState').style.display = 'flex';
  document.getElementById('status').textContent = '';
  document.getElementById('status').className = 'status';
  allData = [];
}

function setStatus(msg, type) {
  const el = document.getElementById('status');
  if (msg === 'loading') {
    el.innerHTML = '<div class="spinner"></div><span>Fetching…</span>';
    el.className = 'status';
  } else {
    el.textContent = msg;
    el.className = 'status ' + (type||'');
  }
}
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def do_GET(self):
        if self.path == "/getkey":
            key = load_key()
            self._json({"key": key})
        else:
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML.encode())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length))

        if self.path == "/savekey":
            save_key(body.get("key","").strip())
            self._json({"ok": True})
            return

        if self.path == "/convert":
            api_key = body.get("api_key","").strip()
            urls = body.get("urls", [])
            try:
                id_list, seen = [], set()
                for url in urls:
                    vid_id = extract_id(url)
                    if vid_id and vid_id not in seen:
                        id_list.append(vid_id); seen.add(vid_id)
                if not id_list:
                    raise Exception("No valid YouTube URLs found.")
                videos = fetch_videos(id_list, api_key)
                self._json({"videos": videos})
            except Exception as e:
                self._json({"error": str(e)})
            return

        self.send_response(404); self.end_headers()

    def _json(self, data):
        payload = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


PORT = 8765

if __name__ == "__main__":
    server = HTTPServer(("localhost", PORT), Handler)
    url = f"http://localhost:{PORT}"
    print(f"\n✅  YouTube Converter → {url}")
    print("   Press Ctrl+C to stop.\n")
    threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n👋  Stopped.")
