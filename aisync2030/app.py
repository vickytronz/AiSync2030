# -*- coding: utf-8 -*-
"""AiSync2030 Web App.

Open the app in a browser and it automatically refreshes from live sources and
shows the newest report. A background thread keeps refreshing while the app is
open, and a "Refresh now" button forces an immediate update.

Zero third-party dependencies: Python standard library only.
The service binds 0.0.0.0 and honours the PORT environment variable.
"""
from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from . import config as C
from .agent import REPORT_DIR, run

MIN_OPEN_GAP = 60          # opening the app triggers a refresh at most once per minute
AUTO_INTERVAL = 30 * 60    # background refresh interval while the app stays open
CHECK_TICK = 30            # how often the background loop wakes up
DEFAULT_PORT = 8000

_HOURS = C.DEFAULT_HOURS
_lock = threading.Lock()
_state = {
    "refreshing": False,
    "last_run": None,        # ISO timestamp of the last successful run
    "last_run_ts": 0.0,
    "error": None,
    "runs": 0,
    "stats": {},
    "report_date": None,
    "started_at": datetime.now().astimezone().isoformat(timespec="seconds"),
}


# --------------------------------------------------------------- report files
def latest_report():
    """Return (html_path, day) for the newest generated dashboard, or None."""
    if not os.path.isdir(REPORT_DIR):
        return None
    days = sorted(
        (d for d in os.listdir(REPORT_DIR)
         if os.path.isdir(os.path.join(REPORT_DIR, d))),
        reverse=True,
    )
    for day in days:
        path = os.path.join(REPORT_DIR, day, f"AiSync2030_Daily_{day}.html")
        if os.path.isfile(path):
            return path, day
    return None


def _init_state():
    rep = latest_report()
    if not rep:
        return
    ts = os.path.getmtime(rep[0])
    with _lock:
        _state["last_run_ts"] = ts
        _state["last_run"] = datetime.fromtimestamp(ts).astimezone().isoformat(timespec="seconds")
        _state["report_date"] = rep[1]


# --------------------------------------------------------------- refresh logic
def _worker():
    try:
        res = run(hours=_HOURS, verbose=False)
        with _lock:
            _state["last_run"] = datetime.now().astimezone().isoformat(timespec="seconds")
            _state["last_run_ts"] = time.time()
            _state["runs"] += 1
            _state["error"] = None
            _state["stats"] = {
                k: res["stats"].get(k)
                for k in ("raw", "unique", "clusters", "sources", "new", "tracked")
            }
            rep = latest_report()
            _state["report_date"] = rep[1] if rep else res.get("report_date")
    except Exception as exc:                                   # noqa: BLE001
        with _lock:
            _state["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        with _lock:
            _state["refreshing"] = False


def refresh(force: bool = False) -> str:
    """Start a background collection run. Returns a short status string."""
    with _lock:
        if _state["refreshing"]:
            return "already running"
        recent = time.time() - _state["last_run_ts"] < MIN_OPEN_GAP
        if not force and recent and latest_report():
            return "skipped (recent)"
        _state["refreshing"] = True
        _state["error"] = None
    threading.Thread(target=_worker, daemon=True).start()
    return "started"


def status() -> dict:
    rep = latest_report()
    with _lock:
        s = {k: v for k, v in _state.items() if k != "last_run_ts"}
        age = time.time() - _state["last_run_ts"]
    s["report_date"] = rep[1] if rep else s.get("report_date")
    s["has_report"] = bool(rep)
    s["stale"] = (rep is None) or (age > MIN_OPEN_GAP and not s["refreshing"])
    s["age_seconds"] = int(age) if rep else None
    s["auto_interval_min"] = AUTO_INTERVAL // 60
    s["min_open_gap"] = MIN_OPEN_GAP
    s["agent_version"] = C.AGENT_VERSION
    return s


def _auto_loop():
    while True:
        time.sleep(CHECK_TICK)
        try:
            with _lock:
                due = time.time() - _state["last_run_ts"] >= AUTO_INTERVAL
                busy = _state["refreshing"]
            if due and not busy:
                refresh(force=True)
        except Exception:                                      # noqa: BLE001
            pass


# --------------------------------------------------------------- injected UI
_LIVE_HTML = """
<div id="aisync-live" role="status" aria-live="polite">
  <span class="aisync-dot"></span>
  <span id="aisync-live-text">Checking for updates&hellip;</span>
  <button type="button" id="aisync-refresh">Refresh now</button>
</div>
<style>
#aisync-live{position:fixed;top:14px;right:18px;z-index:99999;display:flex;align-items:center;gap:9px;
background:rgba(19,24,40,.95);border:1px solid #33406a;border-radius:30px;padding:7px 8px 7px 14px;
font:12px/1.35 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#dbe4ff;
box-shadow:0 8px 30px #0009;backdrop-filter:blur(8px);max-width:min(92vw,520px)}
#aisync-live .aisync-dot{width:8px;height:8px;border-radius:50%;background:#37c9a3;flex:0 0 auto;
animation:aisync-pulse 2s infinite}
#aisync-live.busy .aisync-dot{background:#ffb454;animation-duration:.8s}
#aisync-live.err .aisync-dot{background:#ff7a7a;animation:none}
#aisync-live.new{border-color:#8b6cff;cursor:pointer}
@keyframes aisync-pulse{0%,100%{opacity:1}50%{opacity:.3}}
#aisync-live button{background:#2a2150;border:1px solid #4b3a8a;color:#d5c6ff;
border-radius:20px;padding:4px 11px;font:inherit;font-size:11.5px;cursor:pointer;white-space:nowrap}
#aisync-live button:hover{background:#3a2d6b}
@media(max-width:640px){#aisync-live{top:auto;bottom:14px;right:14px;left:14px;justify-content:space-between}}
</style>
<script>
(function(){
  var bar=document.getElementById('aisync-live'),
      txt=document.getElementById('aisync-live-text'),
      btn=document.getElementById('aisync-refresh');
  if(!bar||!txt||!btn)return;
  var shown=null,_t=null;
  function get(){return fetch('/api/status',{cache:'no-store'}).then(function(r){return r.json();});}
  function fmt(iso){
    if(!iso)return 'never';
    try{return new Date(iso).toLocaleString(undefined,
      {month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});}
    catch(e){return String(iso).slice(0,16);}
  }
  function paint(s){
    if(s.error){bar.className='err';txt.textContent='Update failed - showing last report';return;}
    if(s.refreshing){bar.className='busy';txt.textContent='Updating from live sources...';return;}
    bar.className='';
    txt.textContent='Updated '+fmt(s.last_run)+' | '+s.report_date;
  }
  function waitDone(){
    (function tick(){
      get().then(function(s){
        if(s.refreshing){paint(s);_t=setTimeout(tick,1200);return;}
        if(s.last_run&&s.last_run!==shown){location.reload();return;}
        paint(s);
      }).catch(function(){});
    })();
  }
  function kick(force){
    bar.className='busy';txt.textContent='Updating from live sources...';
    fetch('/api/refresh'+(force?'?force=1':''),{method:'POST'})
      .then(function(){_t=setTimeout(waitDone,700);})
      .catch(function(){txt.textContent='Offline - showing saved report';});
  }
  get().then(function(s){
    shown=s.last_run;paint(s);
    var auto=sessionStorage.getItem('aisync_auto');
    if(!auto&&!s.refreshing&&s.stale){
      sessionStorage.setItem('aisync_auto','1');kick(false);
    } else if(s.refreshing){
      waitDone();
    }
    setInterval(function(){
      get().then(function(s){
        if(s.last_run&&s.last_run!==shown&&!s.refreshing&&bar.className!=='new'){
          bar.className='new';
          txt.innerHTML='<b>New update ready</b> - click to load';
          bar.style.cursor='pointer';
          bar.onclick=function(){location.reload();};
        }
      }).catch(function(){});
    },60000);
  }).catch(function(){txt.textContent='Offline - showing saved report';});
  btn.addEventListener('click',function(e){e.stopPropagation();kick(true);});
})();
</script>
"""


def inject(html: str) -> str:
    """Add the live-update bar to a generated dashboard without touching the renderer."""
    idx = html.rfind("</body>")
    if idx == -1:
        return html + _LIVE_HTML
    return html[:idx] + _LIVE_HTML + html[idx:]


# --------------------------------------------------------------- HTTP layer
class Handler(BaseHTTPRequestHandler):
    server_version = "AiSync2030/1.0"

    def log_message(self, fmt, *args):                          # quiet by default
        pass

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except BrokenPipeError:
            pass

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/health", "/api/health"):
            self._send(200, b'{"status":"ok"}', "application/json; charset=utf-8")
        elif path == "/api/status":
            self._send(200, json.dumps(status()).encode("utf-8"),
                       "application/json; charset=utf-8")
        elif path == "/favicon.ico":
            self._send(204, b"", "image/x-icon")
        elif path in ("/", "/index.html"):
            rep = latest_report()
            if not rep:
                refresh(force=True)
                self._send(200,
                           b"<h1 style='font-family:sans-serif'>Building your first report... reload in a few seconds.</h1>",
                           "text/html; charset=utf-8")
                return
            with open(rep[0], "r", encoding="utf-8") as f:
                page = inject(f.read())
            self._send(200, page.encode("utf-8"), "text/html; charset=utf-8")
            if status()["stale"]:
                refresh()
        else:
            self._send(404, b"Not found", "text/plain; charset=utf-8")

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/refresh":
            force = "force=1" in (parsed.query or "")
            result = refresh(force=force)
            body = json.dumps({"result": result, **status()}).encode("utf-8")
            self._send(202, body, "application/json; charset=utf-8")
        else:
            self._send(404, b"Not found", "text/plain; charset=utf-8")


def serve(port: int | None = None, hours: int = C.DEFAULT_HOURS, host: str = "0.0.0.0"):
    """Start the web app. Blocks until interrupted."""
    global _HOURS
    _HOURS = hours
    _init_state()
    p = port or int(os.environ.get("PORT", DEFAULT_PORT))
    threading.Thread(target=_auto_loop, daemon=True).start()
    server = ThreadingHTTPServer((host, p), Handler)
    server.daemon_threads = True
    print(f"[AiSync2030] Web app running at http://localhost:{p} "
          f"(auto-refresh every {AUTO_INTERVAL // 60} min, {hours}h window)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
