"""The recording page: a local web server for reading a script, line by line or a whole video in one take.

    python record_narration.py

then open http://localhost:8025 in Chrome or Edge and allow the microphone. Takes are saved in ./takes.
Set NARRATION_PORT to use another port (the Canvas week-video recorder also uses 8025 by default).
"""
from __future__ import annotations

import io
import json
import os
import re
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import narration  # noqa: E402
import scripts as sc  # noqa: E402
import screens  # noqa: E402

PORT = int(os.environ.get("NARRATION_PORT", "8025"))
PROJECT = "Online Teaching Portfolio walkthroughs"
_shoot_lock = threading.Lock()


def say(text: str) -> str:
    """The line as spoken, for the recorder's pause finder."""
    return text.replace("&", " ")


def script() -> dict:
    scripts, edits = sc.read_scripts(), narration.load_edits()
    videos = []
    for n in sorted(scripts):
        v = scripts[n]
        rows = []
        for x in v["lines"]:
            k = narration.key(n, x["i"])
            wav = narration.wav_path(k)
            rows.append({
                "key": k, "i": x["i"], "original": x["text"], "text": edits.get(k, x["text"]),
                "display": x["display"], "confirm": x["confirm"],
                "screen": " ".join("[" + c + "]" for c in x["cues_before"] + x["cues_inline"]),
                "seconds": round(narration.seconds(wav), 1) if os.path.exists(wav) else None,
            })
        videos.append({"n": n, "title": v["title"], "slug": v["slug"], "length": v["length"], "lines": rows})
    return {"videos": videos}


def _placeholder(text: str) -> bytes:
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (1280, 720), "#2b303a")
    ImageDraw.Draw(img).multiline_text((60, 300), text, fill="#dfe5ee", spacing=10, font_size=30)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def frame_png(k: str) -> bytes:
    """The picture for a line: the saved screenshot, taken now (from the running site) if it isn't there yet."""
    path = screens.shot_path(k)
    if not os.path.exists(path):
        n = int(narration.KEY.match(k).group(1))
        try:
            with _shoot_lock:
                if not os.path.exists(path):
                    screens.make({n}, write_map=False)
        except Exception as e:  # noqa: BLE001
            return _placeholder("No picture yet for this line.\n\nStart the portfolio site, then run\n"
                                f"  python screens.py {n}\n\n({str(e).splitlines()[0][:90]})")
    with open(path, "rb") as f:
        return f.read()


class Server(ThreadingHTTPServer):
    allow_reuse_address = False      # on Windows this would let a second recorder share the port, and requests would go to either


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):      # keep the terminal quiet except for takes
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _key(self, path, prefix):
        """The line key in a URL, or None unless it names a line in the script."""
        k = unquote(path[len(prefix):])
        k = k[:-4] if k.endswith((".wav", ".png")) else k
        m = narration.KEY.match(k)
        if not m:
            return None
        n, i = int(m.group(1)), int(m.group(2))
        scripts = sc.read_scripts()
        return k if n in scripts and 1 <= i <= len(scripts[n]["lines"]) else None

    def do_GET(self):
        u = urlparse(self.path)
        try:
            if u.path == "/":
                return self._send(200, PAGE.replace("{{PROJECT}}", PROJECT), "text/html; charset=utf-8")
            if u.path == "/api/script":
                return self._send(200, script())
            if u.path.startswith("/frame/"):
                k = self._key(u.path, "/frame/")
                return self._send(200, frame_png(k), "image/png") if k else self._send(404, {"error": "no line"})
            if u.path.startswith("/take/"):
                k = self._key(u.path, "/take/")
                if k and os.path.exists(narration.wav_path(k)):
                    return self._send(200, open(narration.wav_path(k), "rb").read(), "audio/wav")
            return self._send(404, {"error": "not found"})
        except Exception as e:  # noqa: BLE001 - report to the page instead of dropping the connection
            return self._send(500, {"error": str(e)})

    def do_POST(self):
        u = urlparse(self.path)
        size = int(self.headers.get("Content-Length") or 0)
        data = self.rfile.read(size)
        try:
            if u.path.startswith("/take/"):
                k = self._key(u.path, "/take/")
                if not k:
                    return self._send(404, {"error": "no line"})
                res = narration.save_take(k, data)
                print(f"  {k}: {res['seconds']:.1f} s" + ("  (" + " ".join(res["warnings"]) + ")" if res["warnings"] else ""),
                      flush=True)
                return self._send(200, res)
            if u.path.startswith("/long/"):
                q = parse_qs(u.query)
                n = int(re.sub(r"\D", "", u.path[len("/long/"):]) or 0)
                scripts = sc.read_scripts()
                if n not in scripts:
                    return self._send(404, {"error": "no such video"})
                edits = narration.load_edits()
                texts = [edits.get(narration.key(n, x["i"]), x["text"]) for x in scripts[n]["lines"]]
                first = max(1, min(len(texts), int((q.get("first") or ["1"])[0])))
                marks = json.loads(unquote(self.headers.get("X-Marks") or "") or "null")
                print(f"  video {n}: cutting a {len(data) / 1e6:.1f} MB take from line {first}"
                      f" ({'taps' if marks and marks.get('events') else 'pauses'})...", flush=True)
                try:
                    res = narration.save_long_take(n, data, [say(t) for t in texts], first, marks,
                                                   (q.get("ext") or ["webm"])[0])
                except ValueError as e:
                    print(f"  video {n}: {e}", flush=True)
                    return self._send(422, {"error": str(e)})
                flagged = [x["key"] for x in res["lines"] if x["flag"]]
                print(f"  video {n}: {len(res['lines'])} lines cut ({res['mode']})"
                      + (f", check {', '.join(flagged)}" if flagged else "")
                      + (f", missing {', '.join(res['missing'])}" if res["missing"] else ""), flush=True)
                return self._send(200, res)
            if u.path.startswith("/text/"):
                k = self._key(u.path, "/text/")
                if not k:
                    return self._send(404, {"error": "no line"})
                n, i = (int(x) for x in narration.KEY.match(k).groups())
                original = sc.read_scripts()[n]["lines"][i - 1]["text"]
                narration.save_edit(k, json.loads(data or b"{}").get("text", ""), original)
                return self._send(200, {"text": narration.load_edits().get(k, original)})
            if u.path.startswith("/delete/"):
                k = self._key(u.path, "/delete/")
                if k:
                    narration.delete_take(k)
                    return self._send(200, {"ok": True})
            return self._send(404, {"error": "not found"})
        except Exception as e:  # noqa: BLE001
            return self._send(500, {"error": str(e)})


PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Record narration: {{PROJECT}}</title>
<style>
  * { box-sizing: border-box; }
  body { margin: 0; font: 15px/1.45 "Segoe UI", system-ui, sans-serif; color: #1d2733; display: flex; height: 100vh; }
  nav { width: 290px; overflow-y: auto; border-right: 1px solid #d8dee5; background: #f6f8fb; padding: .6rem; flex: none; }
  nav h3 { font-size: .85rem; margin: .8rem 0 .25rem; color: #16323d; cursor: pointer; }
  nav h3 span { font-weight: 400; color: #667; }
  nav .ln { display: flex; gap: .35rem; padding: .12rem .3rem; border-radius: 3px; cursor: pointer; font-size: .8rem;
            white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  nav .ln:hover { background: #e6ecf2; }
  nav .ln.cur { background: #044751; color: #fff; }
  nav .ln .mk { flex: none; width: 1rem; text-align: center; }
  nav .ln.done .mk { color: #2e7d32; } nav .ln.flag .mk { color: #b58900; } nav .ln.cur .mk { color: #fff; }
  main { flex: 1; overflow-y: auto; padding: 1rem 1.6rem 3rem; }
  .bar { display: flex; flex-wrap: wrap; gap: .6rem 1rem; align-items: center; margin-bottom: .7rem; font-size: .85rem; }
  .bar select { max-width: 22rem; }
  .modes button { padding: .3rem .8rem; }
  .modes button.on { background: #044751; color: #fff; border-color: #044751; }
  #meter { width: 160px; height: 10px; background: #e6ecf2; border-radius: 5px; overflow: hidden; }
  #meter div { height: 100%; width: 0; background: #2e7d32; transition: width .05s; }
  .where { color: #556; font-size: .9rem; }
  .screen { color: #556; font-style: italic; font-size: .85rem; margin: .3rem 0 .5rem; }
  .pics { display: flex; gap: .6rem; flex-wrap: wrap; }
  .pics img { width: 560px; max-width: 100%; border: 1px solid #ccd; background: #222; }
  textarea { width: 100%; font: 26px/1.4 "Segoe UI", system-ui, sans-serif; padding: .5rem .7rem; margin: .7rem 0 .2rem;
             border: 2px solid #cfd8e3; border-radius: 6px; resize: vertical; min-height: 6.5rem; }
  textarea.rec { border-color: #c62828; background: #fff7f7; }
  .edited { color: #b58900; font-size: .8rem; }
  .next { color: #889; font-size: 1.05rem; margin: .4rem 0 .8rem; }
  .btns { display: flex; gap: .5rem; flex-wrap: wrap; align-items: center; margin: .5rem 0; }
  button { font: inherit; padding: .45rem 1rem; border-radius: 5px; border: 1px solid #b8c4d0; background: #fff; cursor: pointer; }
  button.rec { background: #c62828; color: #fff; border-color: #c62828; font-weight: 600; min-width: 9rem; }
  button.rec.on { background: #1d2733; border-color: #1d2733; }
  .status { margin-left: .4rem; font-size: .9rem; }
  .warn { color: #a3331f; font-weight: 600; }
  .ok { color: #2e7d32; }
  .keys { color: #667; font-size: .8rem; margin-top: 1.2rem; }
  #banner { display: none; position: fixed; top: 0; left: 290px; right: 0; background: #c62828; color: #fff;
            text-align: center; padding: .25rem; font-weight: 600; letter-spacing: .05em; z-index: 5; }
  .long-top { display: flex; gap: 1.2rem; align-items: flex-start; flex-wrap: wrap; }
  .long-top .pic img { width: 320px; border: 1px solid #ccd; background: #222; }
  .long-top .pic .screen { max-width: 320px; }
  #prompter { margin: .8rem 0; max-height: 52vh; overflow-y: auto; border: 2px solid #cfd8e3; border-radius: 6px;
              padding: .4rem .8rem; scroll-behavior: smooth; }
  #prompter.rec { border-color: #c62828; }
  #prompter p { margin: .35rem 0; font-size: 19px; color: #8a96a3; cursor: pointer; }
  #prompter p .n { display: inline-block; width: 2.2rem; color: #aab; font-size: .8em; }
  #prompter p.cur { font-size: 26px; color: #1d2733; background: #fff8e1; border-left: 5px solid #b58900; padding-left: .4rem; }
  #prompter p.read { color: #556; }
  table.res { border-collapse: collapse; font-size: .85rem; margin-top: .6rem; width: 100%; }
  table.res td, table.res th { border: 1px solid #d8dee5; padding: .2rem .4rem; text-align: left; vertical-align: top; }
  table.res th { background: #e8f4f7; }
  table.res tr.flag td { background: #fff8e1; }
  table.res button { padding: .1rem .5rem; }
  .hidden { display: none; }
  mark.cf { background: #ffe08a; color: #5b4300; border-radius: 3px; padding: 0 .15rem; }
  nav .ln .cfm { color: #b58900; font-weight: 700; flex: none; }
  nav .ln.cur .cfm { color: #ffe08a; }
  .cfnote { background: #fff3cd; border: 1px solid #e6c65c; color: #5b4300; border-radius: 6px; padding: .35rem .7rem;
            margin: .4rem 0; font-size: .9rem; }
  .cfnote .asw { font-size: 1.15rem; line-height: 1.5; margin-top: .2rem; color: #1d2733; }
  .cue { color: #556; font-style: italic; font-size: .85rem; margin: .3rem 0 .5rem; }
</style></head>
<body>
<nav id="nav"></nav>
<main>
  <div id="banner">● RECORDING (Space to stop)</div>
  <div class="bar">
    <span class="modes"><button id="mLong">Whole video in one take</button><button id="mLine">One line at a time</button></span>
    <label>Microphone <select id="mic"></select></label>
    <div id="meter"><div></div></div>
  </div>
  <div class="warn" id="micWarn" style="display:none; margin:-.3rem 0 .7rem">No sound is coming from this
    microphone. Pick another one from the Microphone menu and talk until the green bar moves. If none works, open
    your computer's privacy settings for the microphone (Windows: Settings &gt; Privacy &amp; security &gt; Microphone;
    Mac: System Settings &gt; Privacy &amp; Security &gt; Microphone), allow your browser, and reload this page.</div>

  <section id="longMode">
    <div class="long-top">
      <div style="flex:1; min-width: 22rem">
        <div class="where" id="lWhere"></div>
        <div class="btns">
          <button class="rec" id="lRecBtn">● Record</button>
          <label>Start from line <select id="lStart"></select></label>
          <span class="status" id="lStatus"></span>
        </div>
        <div class="keys" style="margin-top:.2rem">Space: start and stop &nbsp;·&nbsp; → (or Enter): I finished this
          line &nbsp;·&nbsp; R: I flubbed it, reading it again &nbsp;·&nbsp; ←: back a line.<br>
          Tapping is what tells me where each line ends, and it moves the highlight for you. If you'd rather not tap,
          leave about a second of quiet after each line and read on to the end of the video; I'll find the lines
          from the pauses.</div>
      </div>
      <div class="pic"><img id="lPic" alt=""><div class="screen" id="lScreen"></div></div>
    </div>
    <div id="prompter"></div>
    <div class="btns">Or upload a recording of this video made somewhere else (read from the start line to the end,
      with a pause after each line): <input type="file" id="lFile" accept="audio/*,video/*"></div>
    <div id="lResults"></div>
  </section>

  <section id="lineMode" class="hidden">
    <div class="bar">
      <label><input type="checkbox" id="adv" checked> Next line after each take</label>
      <label><input type="checkbox" id="pb"> Play each take back</label>
    </div>
    <div class="where" id="where"></div>
    <div class="screen" id="screen"></div>
    <div class="pics" id="pics"></div>
    <div id="cf"></div>
    <textarea id="text" spellcheck="false"></textarea>
    <div><span class="edited" id="edited"></span></div>
    <div class="btns">
      <button class="rec" id="recBtn">● Record</button>
      <button id="playBtn">▶ Play take</button>
      <button id="prevBtn">← Back</button>
      <button id="nextBtn">Next →</button>
      <button id="delBtn">Delete take</button>
      <span class="status" id="status"></span>
    </div>
    <div class="next" id="next"></div>
    <div class="keys">Space: record / stop &nbsp;·&nbsp; P: play the take &nbsp;·&nbsp; ← →: move between lines
      (these keys don't work while you're typing in the text box; click outside it first).
      A new take replaces the old one. The words in the box become the caption and the transcript, so if you change how a line is
      worded, change the box too (the picture and the ◆ note stay); "Back to the script's wording" undoes that.</div>
  </section>
</main>
<script>
let data, mode = 'long', vi = 0, li = 0, stream, rec, chunks = [], recording = false, audio = new Audio();
let longStart = 0, events = [], t0 = 0, flags = {};
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]));
const fmt = s => { s = Math.round(s); return Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0'); };
const V = () => data.videos[vi];
const cur = () => V().lines[li];
// the author-to-confirm marker and the sentence it opens, highlighted (only while the line still has the script's own wording)
const mark = s => esc(s).replace(/\u25c6\s*([^.!?]*[.!?]?)/g, '<mark class="cf">\u25c6 $1</mark>');
const shown = x => x.text === x.original ? mark(x.display) : esc(x.text);

async function load() {
  data = await (await fetch('/api/script')).json();
  render();
}

function setMode(m) {
  if (recording) return;
  mode = m;
  if (m === 'long') longStart = li;
  render();
}
$('mLong').onclick = () => setMode('long');
$('mLine').onclick = () => setMode('line');

function renderNav() {
  const nav = $('nav'); nav.innerHTML = '';
  data.videos.forEach((v, a) => {
    const done = v.lines.filter(x => x.seconds != null).length;
    const secs = v.lines.reduce((s, x) => s + (x.seconds || 0), 0);
    const h = document.createElement('h3');
    const nc = v.lines.filter(x => x.confirm).length;
    h.innerHTML = `${v.n}. ${esc(v.title)} <span>${done}/${v.lines.length}${done ? ', ' + fmt(secs) : ''}${nc ? ', \u25c6' + nc : ''}</span>`;
    h.onclick = () => { if (!recording) { vi = a; li = 0; longStart = 0; render(); } };
    nav.appendChild(h);
    v.lines.forEach((x, b) => {
      const d = document.createElement('div');
      const fl = flags[x.key];
      d.className = 'ln' + (x.seconds != null ? ' done' : '') + (fl ? ' flag' : '') + (a === vi && b === li ? ' cur' : '');
      d.title = fl || '';
      d.innerHTML = `<span class="mk">${fl ? '!' : x.seconds != null ? '✓' : '○'}</span>${x.confirm ? '<span class="cfm" title="author to confirm">\u25c6</span>' : ''}<span>${x.i}. ${esc(x.text)}</span>`;
      d.onclick = () => { if (!recording) { vi = a; li = b; longStart = b; render(); } };
      nav.appendChild(d);
      if (a === vi && b === li) setTimeout(() => d.scrollIntoView({block: 'nearest'}), 0);
    });
  });
}

function render() {
  renderNav();
  $('mLong').classList.toggle('on', mode === 'long');
  $('mLine').classList.toggle('on', mode === 'line');
  $('longMode').classList.toggle('hidden', mode !== 'long');
  $('lineMode').classList.toggle('hidden', mode !== 'line');
  mode === 'long' ? renderLong() : renderLine();
}

// ---------------------------------------------------------------- whole video in one take
function renderLong() {
  const v = V();
  const done = v.lines.filter(x => x.seconds != null).length;
  $('lWhere').textContent = `Video ${v.n}, "${v.title}" (walkthrough-${v.slug}${v.length ? ', ' + v.length : ''}): ${v.lines.length} lines, ${done} recorded`;
  $('lStart').innerHTML = v.lines.map((x, b) => `<option value="${b}" ${b === longStart ? 'selected' : ''}>${x.i}</option>`).join('');
  $('lStart').disabled = recording;
  const pr = $('prompter');
  pr.innerHTML = v.lines.slice(longStart).map((x, k) => {
    const b = k + longStart;
    return `<p data-b="${b}" class="${b === li ? 'cur' : b < li ? 'read' : ''}"><span class="n">${x.i}.</span>${shown(x)}</p>`;
  }).join('');
  pr.querySelectorAll('p').forEach(p => p.onclick = () => { if (!recording) { li = longStart = +p.dataset.b; render(); } });
  const c = pr.querySelector('p.cur');
  if (c) pr.scrollTop = Math.max(0, c.offsetTop - pr.offsetTop - pr.clientHeight / 3);
  const x = cur();
  $('lPic').src = `/frame/${x.key}.png`;
  $('lScreen').textContent = x.screen ? 'Cue: ' + x.screen : '';
}
$('lStart').onchange = e => { li = longStart = +e.target.value; render(); };

function longStartRec() {
  if (recording || !stream) return;
  li = longStart; events = []; chunks = [];
  rec = newRecorder();
  rec.onstart = () => { t0 = performance.now(); recording = true; recUI(true); render(); };
  rec.onstop = longUpload;
  rec.start(1000);
}
function longEvent(to) {
  const n = V().lines.length;
  to = Math.max(0, Math.min(n - 1, to));
  events.push([(performance.now() - t0) / 1000, to + 1]);
  li = to; renderLong();
}
async function longUpload() {
  recording = false; recUI(false);
  const marks = {events: events, stop: (performance.now() - t0) / 1000};
  await sendLong(new Blob(chunks, {type: 'audio/webm'}), 'webm', marks);
}
async function sendLong(blob, ext, marks) {
  const v = V();
  $('lStatus').textContent = 'Cutting the take into lines…';
  const headers = marks ? {'X-Marks': encodeURIComponent(JSON.stringify(marks))} : {};
  const r = await fetch(`/long/${v.n}?first=${longStart + 1}&ext=${ext}`, {method: 'POST', body: blob, headers});
  const res = await r.json();
  if (!r.ok) { $('lStatus').innerHTML = `<span class="warn">${esc(res.error || r.statusText)}</span>`; render(); return; }
  data = await (await fetch('/api/script')).json();
  res.lines.forEach(x => { if (x.flag) flags[x.key] = x.flag; else delete flags[x.key]; });
  const nflag = res.lines.filter(x => x.flag).length;
  $('lStatus').innerHTML = `<span class="ok">Cut into ${res.lines.length} lines (${res.mode === 'taps' ? 'from your taps' : 'from the pauses'}).</span>`
    + (nflag ? ` <span class="warn">${nflag} to listen to.</span>` : '')
    + (res.missing.length ? ` <span class="warn">Not found: ${res.missing.join(', ')}.</span>` : '');
  $('lResults').innerHTML = '<table class="res"><tr><th>Line</th><th>Length</th><th></th><th>Text</th></tr>'
    + res.lines.map(x => {
        const t = v.lines[x.line - 1];
        return `<tr class="${x.flag ? 'flag' : ''}"><td>${x.line}</td><td>${x.seconds} s</td>`
          + `<td><button data-k="${x.key}">▶</button></td><td>${t.confirm ? '<span class="cfm" style="color:#b58900">\u25c6</span> ' : ''}${esc(t.text)}${x.flag ? `<br><span class="warn">This piece is ${esc(x.flag)}.</span>` : ''}</td></tr>`;
      }).join('') + '</table>'
    + '<p class="keys">Play any line to check it. To redo one line, switch to "One line at a time", pick it on the left, and record it by itself; or record the video again from that line.</p>';
  $('lResults').querySelectorAll('button[data-k]').forEach(b => b.onclick = () => play(b.dataset.k));
  render();
}
$('lFile').onchange = async e => {
  const f = e.target.files[0]; if (!f) return;
  const ext = (f.name.split('.').pop() || 'webm').toLowerCase();
  await sendLong(f, ext, null);
  e.target.value = '';
};
$('lRecBtn').onclick = () => recording ? rec.stop() : longStartRec();

// ---------------------------------------------------------------- one line at a time
function renderLine() {
  const v = V(), x = cur();
  $('where').textContent = `Video ${v.n}, "${v.title}": line ${x.i} of ${v.lines.length}`;
  $('screen').textContent = x.screen ? 'Cue (not spoken): ' + x.screen : '';
  $('cf').innerHTML = x.confirm ? `<div class="cfnote">\u25c6 Author to confirm: check the highlighted part is true before you record it. The \u25c6 is not spoken and is not in the caption.<div class="asw">${mark(x.display)}</div></div>` : '';
  $('pics').innerHTML = `<img src="/frame/${x.key}.png">`;
  $('text').value = x.text;
  $('edited').innerHTML = x.text !== x.original ? 'Reworded from the script. <a href="#" id="revert">Back to the script\'s wording</a>' : '';
  if ($('revert')) $('revert').onclick = e => { e.preventDefault(); saveText(x.original); };
  const nx = v.lines[li + 1] || (data.videos[vi + 1] || {lines: []}).lines[0];
  $('next').textContent = nx ? 'Next: ' + nx.text : 'That was the last line.';
  $('status').innerHTML = x.seconds != null ? `<span class="ok">Recorded (${x.seconds} s)</span>` + (flags[x.key] ? ` <span class="warn">The cut from the long take is ${esc(flags[x.key])}.</span>` : '') : 'Not recorded yet';
}
async function saveText(t) {
  const x = cur();
  const r = await (await fetch('/text/' + x.key, {method: 'POST', body: JSON.stringify({text: t})})).json();
  x.text = r.text; render();
}
$('text').addEventListener('blur', () => { if ($('text').value.trim() !== cur().text) saveText($('text').value); });

function lineStart() {
  if (recording || !stream) return;
  $('text').blur(); chunks = [];
  rec = newRecorder();
  rec.onstop = lineUpload;
  rec.onstart = () => { recording = true; recUI(true); };
  rec.start();
}
async function lineUpload() {
  recording = false; recUI(false);
  const x = cur(), at = [vi, li];
  $('status').textContent = 'Saving…';
  const r = await fetch('/take/' + x.key, {method: 'POST', body: new Blob(chunks, {type: 'audio/webm'})});
  const res = await r.json();
  if (!r.ok) { $('status').innerHTML = `<span class="warn">Not saved: ${esc(res.error || r.statusText)}</span>`; return; }
  x.seconds = res.seconds; delete flags[x.key];
  if ($('pb').checked) play(x.key);
  const warn = res.warnings.length ? res.warnings : null;
  if ($('adv').checked && !warn && !$('pb').checked) advance();
  render();
  if (warn) { [vi, li] = at; render(); $('status').innerHTML = `<span class="warn">${esc(warn.join(' '))}</span>`; }
}
function advance() {
  if (li + 1 < V().lines.length) li++;
  else if (vi + 1 < data.videos.length) { vi++; li = 0; }
}
$('recBtn').onclick = () => recording ? rec.stop() : lineStart();
$('playBtn').onclick = () => cur().seconds != null && play();
$('prevBtn').onclick = () => { if (recording) return; if (li > 0) li--; else if (vi > 0) { vi--; li = V().lines.length - 1; } render(); };
$('nextBtn').onclick = () => { if (recording) return; advance(); render(); };
$('delBtn').onclick = async () => { const x = cur(); if (x.seconds == null || recording) return;
  await fetch('/delete/' + x.key, {method: 'POST'}); x.seconds = null; render(); };

// ---------------------------------------------------------------- shared
function newRecorder() {
  chunks = [];
  const r = new MediaRecorder(stream, MediaRecorder.isTypeSupported('audio/webm;codecs=opus') ? {mimeType: 'audio/webm;codecs=opus'} : {});
  r.ondataavailable = e => chunks.push(e.data);
  return r;
}
function recUI(on) {
  $('banner').style.display = on ? 'block' : 'none';
  $('text').classList.toggle('rec', on); $('prompter').classList.toggle('rec', on);
  for (const id of ['recBtn', 'lRecBtn']) { $(id).textContent = on ? '■ Stop' : '● Record'; $(id).classList.toggle('on', on); }
  $('lStart').disabled = on;
}
function play(k) { audio.src = '/take/' + (k || cur().key) + '.wav?' + Date.now(); audio.play(); }

async function openMic(id) {
  if (stream) stream.getTracks().forEach(t => t.stop());
  stream = await navigator.mediaDevices.getUserMedia({audio: {deviceId: id ? {exact: id} : undefined,
      echoCancellation: false, autoGainControl: false, noiseSuppression: true, channelCount: 1}});
  const devs = (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'audioinput');
  const sel = $('mic'), now = stream.getAudioTracks()[0].getSettings().deviceId;
  sel.innerHTML = devs.map(d => `<option value="${d.deviceId}" ${d.deviceId === now ? 'selected' : ''}>${esc(d.label || 'Microphone')}</option>`).join('');
  const ctx = new AudioContext(), an = ctx.createAnalyser(); an.fftSize = 1024;
  ctx.createMediaStreamSource(stream).connect(an);
  const buf = new Float32Array(an.fftSize);
  const opened = performance.now();
  let heard = 0;
  $('micWarn').style.display = 'none';
  (function tick() {
    an.getFloatTimeDomainData(buf);
    let peak = 0; for (const s of buf) peak = Math.max(peak, Math.abs(s));
    heard = Math.max(heard, peak);
    // a real mic always picks up a little room noise; a muted or blocked one sends exact zeros
    $('micWarn').style.display = performance.now() - opened > 2500 && heard < 0.0003 ? 'block' : 'none';
    const bar = $('meter').firstChild;
    bar.style.width = Math.min(100, peak * 140) + '%';
    bar.style.background = peak > .95 ? '#c62828' : '#2e7d32';
    requestAnimationFrame(tick);
  })();
}
$('mic').onchange = e => openMic(e.target.value);

// a clicked button, checkbox or menu gives up the keyboard, so Space and Enter always mean record / next line
document.addEventListener('click', e => { const t = e.target.closest('button, input[type=checkbox]'); if (t) t.blur(); });
document.addEventListener('change', e => { if (e.target.tagName === 'SELECT' || e.target.type === 'checkbox') e.target.blur(); });
document.addEventListener('keydown', e => {
  if (e.target === $('text') || e.target.tagName === 'SELECT' || e.target.tagName === 'INPUT') return;
  if (mode === 'long') {
    if (e.code === 'Space') { e.preventDefault(); recording ? rec.stop() : longStartRec(); }
    else if (!recording) return;
    else if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'Enter') { e.preventDefault(); longEvent(li + 1); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); longEvent(li - 1); }
    else if (e.key === 'r' || e.key === 'R' || e.key === 'ArrowUp') { e.preventDefault(); longEvent(li); }
    return;
  }
  if (e.code === 'Space') { e.preventDefault(); recording ? rec.stop() : lineStart(); }
  else if (e.key === 'ArrowRight') $('nextBtn').click();
  else if (e.key === 'ArrowLeft') $('prevBtn').click();
  else if (e.key === 'p' || e.key === 'P') $('playBtn').click();
});

load();
openMic().catch(e => {
  const msg = `<span class="warn">No microphone: ${esc(e.message)}. Use Chrome or Edge, and allow the microphone.</span>`;
  $('status').innerHTML = msg; $('lStatus').innerHTML = msg;
});
</script>
</body></html>
"""


def recut(n: int, moves: dict | None = None) -> None:
    """`record_narration.py recut 2`: cut video 2's last long take again, from the saved recording.
    `record_narration.py recut 2 1@9.7`: the same, with line 1 ending at the pause nearest 9.7 s into the take."""
    edits = narration.load_edits()
    texts = [edits.get(narration.key(n, x["i"]), x["text"]) for x in sc.read_scripts()[n]["lines"]]
    res = narration.recut(n, [say(t) for t in texts], moves)
    flagged = [x["key"] for x in res["lines"] if x["flag"]]
    short = [x["key"] for x in res["lines"] if x.get("shortened")]
    print(f"video {n}: {len(res['lines'])} lines cut ({res['mode']})" + (f", check {', '.join(flagged)}" if flagged else "")
          + (f"; long pauses shortened in {', '.join(short)}" if short else ""))


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if sys.argv[1:2] == ["recut"]:
        n, moves = int(sys.argv[2]), {}
        for a in sys.argv[3:]:
            line, at = a.split("@")
            moves[int(line)] = float(at)
        recut(n, moves or None)
        return
    os.makedirs(narration.DIR, exist_ok=True)
    try:
        srv = Server(("127.0.0.1", PORT), Handler)
    except OSError as e:
        print(f"Can't start: port {PORT} is already in use ({e}). Another recorder may be running; "
              f"close it, or set NARRATION_PORT to another number.", flush=True)
        sys.exit(1)
    print(f"Recorder running: open http://localhost:{PORT} in Chrome or Edge (Ctrl+C here to stop).", flush=True)
    print("Pictures come from the portfolio site at " + screens.SITE + " (only needed if a picture has not been taken yet).", flush=True)
    print(f"Takes are saved in {narration.DIR}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
