# -*- coding: utf-8 -*-
"""BOT RADAR Web App.

Open the app in a browser and it automatically refreshes from live sources and
shows the newest Global Tech + 3D, VFX & Tech report. A background thread keeps
refreshing while the app is open, and a "Refresh now" button forces an update.

Zero third-party dependencies: Python standard library only.
The service binds 0.0.0.0 and honours the PORT environment variable.
"""
from __future__ import annotations

import html as _html
import json
import os
import shutil
import threading
import time
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

from . import config as C
from .agent import BASE_DIR, REPORT_DIR, run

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
    "vfx_stats": {},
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
        for prefix in ("BOT_RADAR_Daily_", "AiSync2030_Daily_"):
            path = os.path.join(REPORT_DIR, day, f"{prefix}{day}.html")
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
            vs = res.get("vfx_stats") or {}
            _state["vfx_stats"] = {
                k: vs.get(k)
                for k in ("raw", "unique", "clusters", "sources", "papers", "production_ready_pct")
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
    s["agent_name"] = C.AGENT_NAME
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
<div id="botradar-live" role="status" aria-live="polite">
  <span class="br-dot"></span>
  <span id="br-live-text">Checking for updates&hellip;</span>
  <button type="button" id="br-refresh">Refresh now</button>
</div>
<style>
#botradar-live{position:fixed;bottom:16px;right:18px;z-index:99999;display:flex;align-items:center;gap:8px;
background:rgba(15,21,34,.95);border:1px solid #2a3750;border-radius:30px;padding:5px 7px 5px 12px;
font:12px/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#dbe4ff;
box-shadow:0 8px 26px #0008;backdrop-filter:blur(8px);max-width:min(92vw,440px)}
#botradar-live.docked{position:static;box-shadow:none;backdrop-filter:none;background:#111827;padding:4px 6px 4px 11px}
#botradar-live .br-dot{width:8px;height:8px;border-radius:50%;background:#34d399;flex:0 0 auto;
animation:br-pulse 2s infinite}
#botradar-live.busy .br-dot{background:#f59e0b;animation-duration:.8s}
#botradar-live.err .br-dot{background:#fb7185;animation:none}
#botradar-live.new{border-color:#2dd4bf;cursor:pointer}
@keyframes br-pulse{0%,100%{opacity:1}50%{opacity:.3}}
#botradar-live button{background:#152c36;border:1px solid #275866;color:#99f6e4;
border-radius:20px;padding:4px 10px;font:inherit;font-size:11.5px;font-weight:600;cursor:pointer;white-space:nowrap}
#botradar-live button:hover{background:#1c3d4a}
@media(max-width:720px){#botradar-live.docked{width:100%;justify-content:space-between}}
</style>
<script>
(function(){
  var bar=document.getElementById('botradar-live'),
      txt=document.getElementById('br-live-text'),
      btn=document.getElementById('br-refresh');
  if(!bar||!txt||!btn)return;
  var anchor=document.getElementById('radar-live-anchor');
  if(anchor){
    anchor.innerHTML='';
    bar.classList.add('docked');
    anchor.appendChild(bar);
  }
  var shown=null,_t=null;
  function get(){return fetch('/api/status',{cache:'no-store'}).then(function(r){return r.json();});}
  function fmt(iso){
    if(!iso)return 'never';
    try{return new Date(iso).toLocaleString(undefined,
      {month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});}
    catch(e){return String(iso).slice(0,16);}
  }
  function setCls(st){
    var docked=bar.classList.contains('docked')?'docked':'';
    bar.className=(docked?docked+' ':'')+(st||'');
  }
  function paint(s){
    if(s.error){setCls('err');txt.textContent='Update failed - showing last report';return;}
    if(s.refreshing){setCls('busy');txt.textContent='Updating live sources...';return;}
    setCls('');
    txt.textContent='Updated '+fmt(s.last_run)+' · '+s.report_date;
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
    setCls('busy');txt.textContent='Updating live sources...';
    fetch('/api/refresh'+(force?'?force=1':''),{method:'POST'})
      .then(function(){_t=setTimeout(waitDone,700);})
      .catch(function(){txt.textContent='Offline - showing saved report';});
  }
  get().then(function(s){
    shown=s.last_run;paint(s);
    var auto=sessionStorage.getItem('botradar_auto');
    if(!auto&&!s.refreshing&&s.stale){
      sessionStorage.setItem('botradar_auto','1');kick(false);
    } else if(s.refreshing){
      waitDone();
    }
    setInterval(function(){
      get().then(function(s){
        if(s.last_run&&s.last_run!==shown&&!s.refreshing&&!bar.classList.contains('new')){
          setCls('new');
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


_STATIC_LIVE_HTML = """
<div id="botradar-live" role="status" aria-live="polite">
  <span class="br-dot"></span>
  <span id="br-live-text">Updated __DATE__</span>
  <button type="button" id="br-refresh">Check now</button>
</div>
<style>
#botradar-live{position:fixed;bottom:16px;right:18px;z-index:99999;display:flex;align-items:center;gap:8px;
background:rgba(15,21,34,.95);border:1px solid #2a3750;border-radius:30px;padding:5px 7px 5px 12px;
font:12px/1.3 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;color:#dbe4ff;
box-shadow:0 8px 26px #0008;backdrop-filter:blur(8px);max-width:min(92vw,460px)}
#botradar-live.docked{position:static;box-shadow:none;backdrop-filter:none;background:#111827;padding:4px 6px 4px 11px}
#botradar-live .br-dot{width:8px;height:8px;border-radius:50%;background:#34d399;flex:0 0 auto;
animation:br-pulse 2s infinite}
#botradar-live.busy .br-dot{background:#f59e0b;animation-duration:.8s}
#botradar-live.new{border-color:#2dd4bf;cursor:pointer}
@keyframes br-pulse{0%,100%{opacity:1}50%{opacity:.3}}
#botradar-live button{background:#152c36;border:1px solid #275866;color:#99f6e4;
border-radius:20px;padding:4px 10px;font:inherit;font-size:11.5px;font-weight:600;cursor:pointer;white-space:nowrap}
#botradar-live button:hover{background:#1c3d4a}
@media(max-width:720px){#botradar-live.docked{width:100%;justify-content:space-between}}
</style>
<script>
(function(){
  var bar=document.getElementById('botradar-live'),
      txt=document.getElementById('br-live-text'),
      btn=document.getElementById('br-refresh');
  if(!bar||!txt||!btn)return;
  var anchor=document.getElementById('radar-live-anchor');
  if(anchor){
    anchor.innerHTML='';
    bar.classList.add('docked');
    anchor.appendChild(bar);
  }
  var initialUpdated=__UPDATED_JSON__,
      initialDate=__DATE_JSON__,
      resetTimer=null;
  function fmt(iso){
    if(!iso)return initialDate||'recently';
    try{return new Date(iso).toLocaleString(undefined,
      {month:'short',day:'numeric',hour:'2-digit',minute:'2-digit'});}
    catch(e){return String(iso).slice(0,16);}
  }
  function setCls(st){
    var docked=bar.classList.contains('docked')?'docked':'';
    bar.className=(docked?docked+' ':'')+(st||'');
  }
  function paintDefault(iso, rdate){
    setCls('');
    txt.textContent='Updated '+fmt(iso)+' · '+(rdate||initialDate);
  }
  function check(manual){
    if(manual){setCls('busy');txt.textContent='Checking for updates...';}
    fetch('./status.json?t='+Date.now(),{cache:'no-store'})
      .then(function(r){if(!r.ok)throw new Error('HTTP '+r.status);return r.json();})
      .then(function(s){
        if(s&&s.updated_at&&s.updated_at!==initialUpdated){
          if(manual){location.reload();return;}
          setCls('new');
          txt.innerHTML='<b>New update ready</b> - click to load';
          bar.style.cursor='pointer';
          bar.onclick=function(){location.reload();};
          return;
        }
        if(manual){
          setCls('');
          txt.textContent='Up to date · '+fmt(s&&s.updated_at?s.updated_at:initialUpdated);
          clearTimeout(resetTimer);
          resetTimer=setTimeout(function(){paintDefault(initialUpdated,initialDate);},2200);
        } else {
          paintDefault(s&&s.updated_at?s.updated_at:initialUpdated, s&&s.report_date?s.report_date:initialDate);
        }
      })
      .catch(function(){paintDefault(initialUpdated,initialDate);});
  }
  paintDefault(initialUpdated,initialDate);
  check(false);
  setInterval(function(){check(false);},300000);
  btn.addEventListener('click',function(e){e.stopPropagation();check(true);});
})();
</script>
"""


def inject_static_live(html_text: str, updated_iso: str, report_date: str) -> str:
    """Dock a static status.json-polling live indicator into the exported HTML app."""
    block = (
        _STATIC_LIVE_HTML
        .replace("__DATE__", _html.escape(report_date or ""))
        .replace("__UPDATED_JSON__", json.dumps(updated_iso))
        .replace("__DATE_JSON__", json.dumps(report_date))
    )
    idx = html_text.rfind("</body>")
    if idx == -1:
        return html_text + block
    return html_text[:idx] + block + html_text[idx:]


def build_site(out_dir: str = "_site", hours: int = C.DEFAULT_HOURS,
               offline_from: str | None = None) -> dict:
    """Run the dual intelligence pipeline and assemble a static auto-updating GitHub Pages site."""
    res = run(hours=hours, offline_from=offline_from, verbose=True)
    os.makedirs(out_dir, exist_ok=True)
    updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    report_date = res["report_date"]

    with open(res["paths"]["html"], "r", encoding="utf-8") as f:
        index_html = inject_static_live(f.read(), updated_at, report_date)
    index_path = os.path.join(out_dir, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(index_html)

    vs = res.get("vfx_stats") or {}
    status_payload = {
        "agent_name": C.AGENT_NAME,
        "agent_version": C.AGENT_VERSION,
        "report_date": report_date,
        "updated_at": updated_at,
        "refresh_cadence": "Auto-updates every 2 hours via GitHub Actions",
        "stats": {k: res["stats"].get(k) for k in ("raw", "unique", "clusters", "sources", "new", "tracked")},
        "vfx_stats": {k: vs.get(k) for k in ("raw", "unique", "clusters", "sources", "papers", "production_ready_pct")},
    }
    status_path = os.path.join(out_dir, "status.json")
    with open(status_path, "w", encoding="utf-8") as f:
        json.dump(status_payload, f, ensure_ascii=False, indent=2)

    shutil.copy2(res["paths"]["markdown"], os.path.join(out_dir, "daily.md"))
    shutil.copy2(res["paths"]["analysis"], os.path.join(out_dir, "analysis.json"))

    docs_dir = os.path.join(BASE_DIR, "docs")
    for src_name, dst_name in (("index.html", "about.html"),
                               ("screenshot.png", "screenshot.png"),
                               ("TECHNICAL.md", "TECHNICAL.md")):
        src = os.path.join(docs_dir, src_name)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(out_dir, dst_name))

    with open(os.path.join(out_dir, ".nojekyll"), "w", encoding="utf-8") as f:
        f.write("")

    return {
        "out_dir": os.path.abspath(out_dir),
        "index": index_path,
        "status": status_path,
        "report_date": report_date,
        "updated_at": updated_at,
        "stats": status_payload["stats"],
        "vfx_stats": status_payload["vfx_stats"],
    }


# --------------------------------------------------------------- HTTP layer
class Handler(BaseHTTPRequestHandler):
    server_version = "BOT-RADAR/1.2"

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
                           b"<h1 style='font-family:sans-serif'>BOT RADAR is building your first dual report... reload in a few seconds.</h1>",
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
    print(f"[BOT RADAR] Web app v{C.AGENT_VERSION} running at http://localhost:{p} "
          f"(auto-refresh every {AUTO_INTERVAL // 60} min, {hours}h global / {max(hours, C.VFX_DEFAULT_HOURS)}h vfx window)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
