#!/usr/bin/env python3
"""
kanban_server.py

An INTERACTIVE kanban board for Taskwarrior. Unlike kanban.py (a static HTML
snapshot), this serves a small local web app that writes your changes straight
back into Taskwarrior:

    - tick a card off            -> task <uuid> done   (moves to Done column)
    - drag a card to a column    -> re-tags its context
    - click the description      -> edit the text inline
    - pick a date                -> sets/clears due
    - cycle priority             -> click the !/!!/!!! badge
    - colour a card              -> swatches (off by default; enable in ⚙ settings)

REAL-TIME PROPOSALS (the "watch Claude" workflow)
    When Claude proposes acting on a set of tasks (e.g. a delete), it lights
    those cards up on YOUR live board so you can see exactly what it means
    before you confirm:

        python3 kanban_server.py --highlight red --label "About to delete" <uuids|filter>
        python3 kanban_server.py --clear-highlight

    The board polls for highlights every ~2s, rings the proposed cards in the
    chosen colour, dims the rest, and shows a banner with the label. You keep
    chatting to Claude in the terminal while watching the board.

DONE COLUMN
    Shows everything completed since the last manual clear, so you can see what
    you got through in a week. NEVER cleared automatically. Clear it only with
    (this is wired into the weekly review):

        python3 kanban_server.py --clear-done

Usage:
    python3 kanban_server.py                 # serve http://127.0.0.1:8787
    python3 kanban_server.py --port 9000     # different port
    python3 kanban_server.py --no-open       # don't auto-open a browser
    python3 kanban_server.py --clear-done    # advance the Done marker, exit
    python3 kanban_server.py --highlight red --label "..." <uuids|filter>
    python3 kanban_server.py --clear-highlight
"""

import json
import re
import subprocess
import sys
import webbrowser
from datetime import datetime, date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

# --- config -----------------------------------------------------------------

CONTEXTS = [
    "inbox", "lab", "analysis", "read", "write", "understanding_phd",
    "admin_phd", "admin_personal", "emails", "social", "connections",
    "errands", "financial", "sports", "low_energy", "hmw", "waiting",
    "tickler", "someday",
]

CONTEXT_LABELS = {
    "inbox": "📥 Inbox", "lab": "🔬 Lab", "analysis": "📊 Analysis",
    "read": "📖 Read", "write": "✍️ Write",
    "understanding_phd": "🧠 Understanding", "admin_phd": "🎓 Admin (PhD)",
    "admin_personal": "🏠 Admin (Personal)", "emails": "📧 Emails",
    "social": "👋 Social", "connections": "🤝 Connections",
    "errands": "🏃 Errands", "financial": "💰 Financial", "sports": "🏅 Sports",
    "low_energy": "🔋 Low Energy", "hmw": "💡 HMW", "waiting": "⏳ Waiting",
    "tickler": "⏰ Tickler", "someday": "🌤 Someday",
}

# Manual colour swatches (stored in the `color` UDA). Also used for highlights.
SWATCHES = {
    "": "none", "red": "#ef4444", "amber": "#f59e0b", "green": "#22c55e",
    "blue": "#3b82f6", "purple": "#a855f7",
}
HILITE_COLORS = {"red", "amber", "green", "blue", "purple"}

# Canonical active projects (keep in sync with CLAUDE.md). Every one of these
# should always have at least one pending next action; the Projects view flags
# any that don't (stalled).
ACTIVE_PROJECTS = [
    "grab-ne", "first-year-report", "cholinergic-manuscript",
    "sdt-wagering", "neurips-2026", "k-limbic", "cumpc-secretary",
]

HERE = Path(__file__).resolve().parent
DONE_MARKER = HERE / ".kanban-done-since"
HILITE_FILE = HERE / ".kanban-highlight.json"
PROPOSAL_FILE = HERE / ".kanban-proposal.json"
UUID_RE = re.compile(r"^[0-9a-fA-F-]{36}$")


# --- taskwarrior helpers ----------------------------------------------------

def run_task(args: list[str]) -> tuple[int, str, str]:
    p = subprocess.run(
        ["task", "rc.confirmation=off", "rc.recurrence.confirmation=off", *args],
        capture_output=True, text=True, stdin=subprocess.DEVNULL,
    )
    return p.returncode, p.stdout, p.stderr


def export(args: list[str]) -> list[dict]:
    p = subprocess.run(
        ["task", *args, "export"],
        capture_output=True, text=True, stdin=subprocess.DEVNULL,
    )
    try:
        return json.loads(p.stdout or "[]")
    except json.JSONDecodeError:
        return []


def ensure_color_uda() -> None:
    p = subprocess.run(["task", "_get", "rc.uda.color.type"],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if p.stdout.strip():
        return
    run_task(["config", "uda.color.type", "string"])
    run_task(["config", "uda.color.label", "Color"])


def done_since() -> str:
    if DONE_MARKER.exists():
        val = DONE_MARKER.read_text().strip()
        if val:
            return val
    return (date.today() - timedelta(days=7)).strftime("%Y-%m-%dT00:00:00")


def clear_done() -> str:
    now = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    DONE_MARKER.write_text(now)
    return now


# --- highlight side-channel -------------------------------------------------

def read_highlight() -> dict | None:
    if not HILITE_FILE.exists():
        return None
    try:
        return json.loads(HILITE_FILE.read_text() or "null")
    except json.JSONDecodeError:
        return None


def highlight_version() -> int:
    try:
        return int(HILITE_FILE.stat().st_mtime) if HILITE_FILE.exists() else 0
    except OSError:
        return 0


def write_highlight(color: str, label: str, uuids: list[str]) -> None:
    HILITE_FILE.write_text(json.dumps(
        {"color": color, "label": label, "uuids": uuids}))


def clear_highlight() -> None:
    if HILITE_FILE.exists():
        HILITE_FILE.unlink()


# --- proposal workspace (the "what Claude is about to do" window) -----------

def read_proposal() -> dict | None:
    if not PROPOSAL_FILE.exists():
        return None
    try:
        return json.loads(PROPOSAL_FILE.read_text() or "null")
    except json.JSONDecodeError:
        return None


def proposal_version() -> int:
    try:
        return int(PROPOSAL_FILE.stat().st_mtime) if PROPOSAL_FILE.exists() else 0
    except OSError:
        return 0


def clear_proposal() -> None:
    if PROPOSAL_FILE.exists():
        PROPOSAL_FILE.unlink()


# --- board data -------------------------------------------------------------

def build_board() -> dict:
    pending = export(["status:pending"])
    marker = done_since()
    done = export([f"end.after:{marker}", "status:completed"])
    return {
        "contexts": CONTEXTS,
        "labels": CONTEXT_LABELS,
        "swatches": SWATCHES,
        "pending": pending,
        "done": done,
        "doneSince": marker,
        "highlight": read_highlight(),
        "highlightVersion": highlight_version(),
        "generated": datetime.now().strftime("%A %d %B, %H:%M"),
    }


def task_tags(uuid: str) -> list[str]:
    rows = export([uuid])
    return rows[0].get("tags", []) if rows else []


def build_projects() -> dict:
    """Overview of every project: pending count, stalled flag, sample next action."""
    pending = export(["status:pending"])
    by_proj: dict[str, list[dict]] = {}
    for t in pending:
        p = t.get("project")
        if p:
            by_proj.setdefault(p, []).append(t)
    names = list(dict.fromkeys(ACTIVE_PROJECTS + sorted(by_proj.keys())))
    projects = []
    for name in names:
        tasks = by_proj.get(name, [])
        nxt = ""
        if tasks:
            tasks.sort(key=lambda x: -(x.get("urgency", 0)))
            nxt = tasks[0].get("description", "")[:70]
        projects.append({
            "name": name,
            "pending": len(tasks),
            "stalled": len(tasks) == 0,            # active project with no next action
            "canonical": name in ACTIVE_PROJECTS,
            "next": nxt,
        })
    unassigned = len([t for t in pending if not t.get("project")])
    return {"projects": projects, "unassigned": unassigned,
            "generated": datetime.now().strftime("%A %d %B, %H:%M")}


# --- action handlers --------------------------------------------------------

def do_action(op: str, body: dict) -> dict:
    # undo needs no uuid: revert the most recent Taskwarrior change
    if op == "undo":
        rc, _, err = run_task(["undo"])
        if rc != 0:
            return {"ok": False, "error": err.strip() or "nothing to undo"}
        return {"ok": True}

    # decline: user rejects Claude's current proposal (clears proposal + rings)
    if op == "decline":
        clear_proposal()
        clear_highlight()
        return {"ok": True}

    # create: user adds a card directly into a column (no proposal needed)
    if op == "create":
        desc = (body.get("description") or "").strip()
        ctx = body.get("context", "")
        if not desc:
            return {"ok": False, "error": "empty description"}
        if ctx not in CONTEXTS:
            return {"ok": False, "error": "bad context"}
        rc, _, err = run_task(["add", desc, f"+{ctx}"])
        if rc != 0:
            return {"ok": False, "error": err.strip() or "add failed"}
        return {"ok": True}

    uuid = body.get("uuid", "")
    if not UUID_RE.match(uuid):
        return {"ok": False, "error": "bad uuid"}

    if op == "done":
        rc, _, err = run_task([uuid, "done"])
    elif op == "undone":
        rc, _, err = run_task([uuid, "modify", "status:pending"])
    elif op == "delete":
        rc, _, err = run_task([uuid, "delete"])
    elif op == "move":
        ctx = body.get("context", "")
        if ctx not in CONTEXTS:
            return {"ok": False, "error": "bad context"}
        args = [uuid, "modify"]
        for t in task_tags(uuid):
            if t in CONTEXTS:
                args.append(f"-{t}")
        args.append(f"+{ctx}")
        rc, _, err = run_task(args)
    elif op == "due":
        val = (body.get("value") or "").strip()
        if val and not re.match(r"^\d{4}-\d{2}-\d{2}$", val):
            return {"ok": False, "error": "bad date"}
        rc, _, err = run_task([uuid, "modify", f"due:{val}"])
    elif op == "description":
        val = (body.get("value") or "").strip()
        if not val:
            return {"ok": False, "error": "empty description"}
        rc, _, err = run_task([uuid, "modify", f"description:{val}"])
    elif op == "color":
        val = (body.get("value") or "").strip()
        if val not in SWATCHES:
            return {"ok": False, "error": "bad color"}
        rc, _, err = run_task([uuid, "modify", f"color:{val}"])
    elif op == "priority":
        val = (body.get("value") or "").strip()
        if val not in ("", "L", "M", "H"):
            return {"ok": False, "error": "bad priority"}
        rc, _, err = run_task([uuid, "modify", f"priority:{val}"])
    else:
        return {"ok": False, "error": f"unknown op {op}"}

    if rc != 0:
        return {"ok": False, "error": err.strip() or "task command failed"}
    return {"ok": True}


# --- http server ------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code: int, body: bytes, ctype: str):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/proposal":
            self._send(200, PROPOSAL_PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/api/board":
            self._send(200, json.dumps(build_board()).encode(), "application/json")
        elif self.path == "/api/highlight":
            data = {"version": highlight_version(), "highlight": read_highlight()}
            self._send(200, json.dumps(data).encode(), "application/json")
        elif self.path == "/api/proposal":
            data = {"version": proposal_version(), "proposal": read_proposal()}
            self._send(200, json.dumps(data).encode(), "application/json")
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/action":
            self._send(404, b"not found", "text/plain")
            return
        length = int(self.headers.get("Content-Length", 0))
        try:
            body = json.loads(self.rfile.read(length) or "{}")
        except json.JSONDecodeError:
            self._send(400, b'{"ok":false,"error":"bad json"}', "application/json")
            return
        result = do_action(body.get("op", ""), body)
        self._send(200, json.dumps(result).encode(), "application/json")


# --- the page (HTML + CSS + JS) --------------------------------------------

PAGE = r"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Task Board (live)</title>
<style>
  :root{
    --bg:#0f1117;--surface:#1a1d27;--card-bg:#22252f;--border:#2e3140;
    --text:#e2e4e9;--text-dim:#8b8fa3;--text-faint:#5c5f73;--accent:#6c9eff;
    --danger:#ef4444;--success:#22c55e;
  }
  @media (prefers-color-scheme:light){:root{
    --bg:#f0f2f5;--surface:#fff;--card-bg:#fff;--border:#e0e2e8;
    --text:#1a1d27;--text-dim:#6b7080;--text-faint:#9ca0b0;--accent:#4a7cdb;
    --danger:#dc2626;--success:#16a34a;}}
  *{margin:0;padding:0;box-sizing:border-box}
  body{font-family:'JetBrains Mono','SF Mono','Fira Code',monospace;
    background:var(--bg);color:var(--text);min-height:100vh}
  .header{padding:12px 20px;background:var(--surface);
    border-bottom:1px solid var(--border);display:flex;
    justify-content:space-between;align-items:center;position:sticky;top:0;z-index:5;gap:12px}
  .header h1{font-size:13px;font-weight:600;letter-spacing:.5px;
    text-transform:uppercase;color:var(--text-dim);white-space:nowrap}
  .header .stats{font-size:11px;color:var(--text-faint);margin-left:auto}
  .header .done{color:var(--success)}
  .gear{cursor:pointer;font-size:16px;background:none;border:none;color:var(--text-dim)}
  .gear:hover{color:var(--text)}
  .settings{position:absolute;top:46px;right:14px;background:var(--card-bg);
    border:1px solid var(--border);border-radius:8px;padding:12px 14px;
    font-size:12px;display:none;z-index:30;min-width:220px}
  .settings.open{display:block}
  .settings label{display:flex;align-items:center;gap:8px;cursor:pointer}
  .settings h3{font-size:11px;text-transform:uppercase;color:var(--text-faint);
    margin-bottom:8px;letter-spacing:.3px}
  .banner{display:none;align-items:center;gap:10px;padding:9px 16px;
    font-size:12px;border-bottom:1px solid var(--border);position:sticky;top:50px;z-index:4}
  .banner.show{display:flex}
  .banner .dot{width:12px;height:12px;border-radius:50%}
  .banner .who{margin-left:auto;color:var(--text-faint);font-size:11px}
  .bx{background:none;border:1px solid var(--border);color:var(--text-dim);
    cursor:pointer;border-radius:5px;font-size:12px;padding:2px 8px;margin-left:10px}
  .bx:hover{border-color:var(--danger);color:var(--danger)}
  .adder{margin-bottom:6px}
  .adder .add-btn{width:100%;text-align:left;background:none;border:1px dashed var(--border);
    color:var(--text-faint);border-radius:6px;padding:6px 9px;cursor:pointer;
    font-family:inherit;font-size:12px}
  .adder .add-btn:hover{border-color:var(--accent);color:var(--accent)}
  .adder textarea{width:100%;background:var(--card-bg);border:1px solid var(--accent);
    color:var(--text);border-radius:6px;padding:7px 9px;font-family:inherit;
    font-size:12px;resize:vertical;min-height:46px;outline:none}
  .toast{position:fixed;bottom:16px;left:50%;transform:translateX(-50%);
    background:var(--card-bg);border:1px solid var(--border);color:var(--text);
    padding:8px 14px;border-radius:6px;font-size:12px;opacity:0;
    transition:opacity .2s;pointer-events:none;z-index:40}
  .toast.show{opacity:1}
  .toast.err{border-color:var(--danger);color:var(--danger)}
  .board{display:flex;gap:10px;padding:14px;overflow-x:auto;
    min-height:calc(100vh - 50px);align-items:flex-start}
  .column{min-width:248px;max-width:288px;flex-shrink:0;background:var(--surface);
    border-radius:8px;border:1px solid var(--border);display:flex;
    flex-direction:column;max-height:calc(100vh - 78px)}
  .column.dragover{border-color:var(--accent);box-shadow:0 0 0 1px var(--accent)}
  .column.done-col{border-color:var(--success)}
  .column-header{padding:10px 12px;display:flex;justify-content:space-between;
    align-items:center;border-bottom:1px solid var(--border);position:sticky;
    top:0;background:var(--surface);border-radius:8px 8px 0 0}
  .column-title{font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.3px}
  .column-count{font-size:11px;color:var(--text-faint);background:var(--bg);
    padding:2px 7px;border-radius:10px}
  .column-body{padding:8px;overflow-y:auto;flex:1;min-height:40px}
  .card{background:var(--card-bg);border:1px solid var(--border);
    border-left:3px solid var(--border);border-radius:6px;padding:8px 10px;
    margin-bottom:6px;cursor:grab;transition:opacity .15s,box-shadow .15s}
  .card:hover{border-color:var(--accent)}
  .card.dragging{opacity:.4}
  .card.hl{box-shadow:0 0 0 2px var(--hl);animation:pulse 1.4s infinite}
  .card.dimmed{opacity:.3}
  @keyframes pulse{0%,100%{box-shadow:0 0 0 2px var(--hl)}50%{box-shadow:0 0 0 4px var(--hl)}}
  .card-top{display:flex;align-items:center;gap:6px;margin-bottom:4px;font-size:11px}
  .check{width:15px;height:15px;border:1.5px solid var(--text-faint);
    border-radius:4px;cursor:pointer;flex-shrink:0;display:inline-flex;
    align-items:center;justify-content:center;font-size:11px;line-height:1}
  .check:hover{border-color:var(--success);color:var(--success)}
  .card-id{color:var(--text-faint);font-size:10px}
  .due-wrap{margin-left:auto;display:flex;align-items:center;gap:4px}
  .due-input{background:transparent;border:none;color:var(--text-dim);
    font-size:10px;font-family:inherit;cursor:pointer;width:104px}
  .due-input.overdue{color:var(--danger);font-weight:600}
  .desc{font-size:12px;line-height:1.4;color:var(--text);outline:none;
    border-radius:3px;padding:1px 2px}
  .desc:focus{background:var(--bg);box-shadow:0 0 0 1px var(--accent)}
  .annotation{font-size:10px;color:var(--text-faint);margin-top:3px;
    font-style:italic;line-height:1.3}
  .card-foot{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px;align-items:center}
  .project{font-size:10px;color:var(--accent);
    background:rgba(108,158,255,.1);padding:1px 6px;border-radius:3px}
  .swatches{display:flex;gap:3px;margin-left:auto}
  .swatch{width:11px;height:11px;border-radius:50%;cursor:pointer;border:1px solid var(--border)}
  .swatch.none{background:transparent}
  .swatch.sel{outline:2px solid var(--text);outline-offset:1px}
  .pri{font-weight:700;font-size:11px;cursor:pointer;user-select:none}
  .done-card{opacity:.7}
  .done-card .desc{text-decoration:line-through;color:var(--text-dim)}
</style></head>
<body>
  <div class="header">
    <h1>Task Board · live</h1>
    <div class="stats" id="stats">loading…</div>
    <button class="gear" id="gear" title="Settings">⚙</button>
  </div>
  <div class="settings" id="settings">
    <h3>Settings</h3>
    <label><input type="checkbox" id="setClaude"> Show Claude's proposals on this board</label>
    <label><input type="checkbox" id="setSwatches"> Show colour swatches on cards</label>
  </div>
  <div class="banner" id="banner">
    <span class="dot" id="bannerDot"></span>
    <span id="bannerText"></span>
    <span class="who">proposed by Claude · confirm in the terminal</span>
    <button class="bx" id="bannerX" title="Decline / dismiss">✕</button>
  </div>
  <div class="board" id="board"></div>
  <div class="toast" id="toast"></div>
<script>
let BOARD=null;
let HILITE={version:-1,highlight:null};
const settings={swatches:localStorage.getItem('kb_swatches')==='1',
  claude:localStorage.getItem('kb_claude')!=='0'};

function toast(msg,isErr){const t=document.getElementById('toast');
  t.textContent=msg;t.className='toast show'+(isErr?' err':'');
  setTimeout(()=>t.className='toast',1600);}

async function api(op,extra){
  const r=await fetch('/api/action',{method:'POST',
    headers:{'Content-Type':'application/json'},
    body:JSON.stringify(Object.assign({op},extra))});
  const j=await r.json();
  if(!j.ok)toast(j.error||'failed',true);
  return j.ok;
}

async function load(){const r=await fetch('/api/board');BOARD=await r.json();
  HILITE={version:BOARD.highlightVersion,highlight:BOARD.highlight};render();}

function isOverdue(due){if(!due)return false;
  const d=due.slice(0,8),y=d.slice(0,4),m=d.slice(4,6),da=d.slice(6,8);
  return new Date(y+'-'+m+'-'+da)<new Date(new Date().toDateString());}
function dueValue(due){if(!due)return '';const d=due.slice(0,8);
  return d.slice(0,4)+'-'+d.slice(4,6)+'-'+d.slice(6,8);}
function firstContext(tags){for(const c of BOARD.contexts)if((tags||[]).includes(c))return c;return null;}
function swColor(name){return (BOARD.swatches[name]||'none');}

function card(t,isDone){
  const el=document.createElement('div');
  el.className='card'+(isDone?' done-card':'');
  const col=swColor(t.color||'');
  if(t.color&&col&&col!=='none')el.style.borderLeftColor=col;
  el.draggable=!isDone;el.dataset.uuid=t.uuid;

  const top=document.createElement('div');top.className='card-top';
  const chk=document.createElement('span');chk.className='check';
  if(isDone){chk.style.borderColor='var(--success)';chk.style.color='var(--success)';chk.textContent='✓';
    chk.title='Click to un-complete';chk.style.cursor='pointer';
    chk.onclick=async()=>{if(await api('undone',{uuid:t.uuid})){toast('reopened');load();}};}
  else{chk.title='Mark done';
    chk.onclick=async()=>{if(await api('done',{uuid:t.uuid})){toast('done ✓');load();}};}
  top.appendChild(chk);
  const id=document.createElement('span');id.className='card-id';
  id.textContent='#'+(t.id||'·');top.appendChild(id);

  if(t.priority){const p=document.createElement('span');p.className='pri';
    p.style.color=t.priority==='H'?'#ef4444':t.priority==='M'?'#f59e0b':'#3b82f6';
    p.textContent={H:'!!!',M:'!!',L:'!'}[t.priority];p.title='Click to cycle priority';
    if(!isDone)p.onclick=async()=>{const o=['','L','M','H'];
      const n=o[(o.indexOf(t.priority||'')+1)%4];
      if(await api('priority',{uuid:t.uuid,value:n}))load();};
    top.appendChild(p);}

  if(!isDone){const dw=document.createElement('div');dw.className='due-wrap';
    const di=document.createElement('input');di.type='date';
    di.className='due-input'+(isOverdue(t.due)?' overdue':'');
    di.value=dueValue(t.due);di.title='Set / clear due date';
    di.onchange=async()=>{if(await api('due',{uuid:t.uuid,value:di.value})){toast('due set');load();}};
    dw.appendChild(di);top.appendChild(dw);}
  el.appendChild(top);

  const desc=document.createElement('div');desc.className='desc';
  desc.textContent=t.description;
  if(!isDone){desc.contentEditable=true;
    desc.onkeydown=(e)=>{if(e.key==='Enter'){e.preventDefault();desc.blur();}};
    desc.onblur=async()=>{const v=desc.textContent.trim();
      if(v&&v!==t.description){if(await api('description',{uuid:t.uuid,value:v})){toast('saved');t.description=v;}else desc.textContent=t.description;}
      else if(!v)desc.textContent=t.description;};}
  el.appendChild(desc);

  if(t.annotations&&t.annotations.length){const a=document.createElement('div');
    a.className='annotation';
    a.textContent=t.annotations[t.annotations.length-1].description.slice(0,90);
    el.appendChild(a);}

  const foot=document.createElement('div');foot.className='card-foot';
  if(t.project){const pj=document.createElement('span');pj.className='project';
    pj.textContent=t.project;foot.appendChild(pj);}
  if(!isDone&&settings.swatches){const sw=document.createElement('div');sw.className='swatches';
    for(const name of Object.keys(BOARD.swatches)){const s=document.createElement('span');
      s.className='swatch '+(name===''?'none':'')+((t.color||'')===name?' sel':'');
      if(name!=='')s.style.background=BOARD.swatches[name];
      s.title=name||'no colour';
      s.onclick=async()=>{if(await api('color',{uuid:t.uuid,value:name})){t.color=name;load();}};
      sw.appendChild(s);}
    foot.appendChild(sw);}
  el.appendChild(foot);

  if(!isDone){el.ondragstart=(e)=>{el.classList.add('dragging');
    e.dataTransfer.setData('text/plain',t.uuid);};
    el.ondragend=()=>el.classList.remove('dragging');}
  return el;
}

function adder(ctx){
  const wrap=document.createElement('div');wrap.className='adder';
  const btn=document.createElement('button');btn.className='add-btn';btn.textContent='+ add card';
  const ta=document.createElement('textarea');
  ta.placeholder='New task… Enter to add, Esc to cancel';ta.style.display='none';
  btn.onclick=()=>{btn.style.display='none';ta.style.display='block';ta.focus();};
  ta.onkeydown=async(e)=>{
    if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();const v=ta.value.trim();
      if(v&&await api('create',{description:v,context:ctx})){toast('added ✓');load();}}
    else if(e.key==='Escape'){ta.value='';ta.style.display='none';btn.style.display='block';}};
  ta.onblur=()=>{if(!ta.value.trim()){ta.style.display='none';btn.style.display='block';}};
  wrap.appendChild(btn);wrap.appendChild(ta);return wrap;
}

function column(key,label,tasks,isDone){
  const c=document.createElement('div');c.className='column'+(isDone?' done-col':'');
  const h=document.createElement('div');h.className='column-header';
  h.innerHTML='<span class="column-title">'+label+'</span><span class="column-count">'+tasks.length+'</span>';
  c.appendChild(h);
  const b=document.createElement('div');b.className='column-body';
  if(!isDone)b.appendChild(adder(key));   // Trello-style add card at top of column
  tasks.forEach(t=>b.appendChild(card(t,isDone)));c.appendChild(b);
  if(!isDone){c.ondragover=(e)=>{e.preventDefault();c.classList.add('dragover');};
    c.ondragleave=()=>c.classList.remove('dragover');
    c.ondrop=async(e)=>{e.preventDefault();c.classList.remove('dragover');
      const u=e.dataTransfer.getData('text/plain');
      if(await api('move',{uuid:u,context:key})){toast('moved → '+key);load();}};}
  return c;
}

function applyHighlight(){
  const hl=HILITE.highlight;const banner=document.getElementById('banner');
  document.querySelectorAll('.card').forEach(c=>{c.classList.remove('hl','dimmed');c.style.removeProperty('--hl');});
  if(!settings.claude||!hl||!hl.uuids||!hl.uuids.length){banner.className='banner';return;}
  const color=BOARD.swatches[hl.color]||'#ef4444';
  const set=new Set(hl.uuids);
  document.querySelectorAll('.card').forEach(c=>{
    if(set.has(c.dataset.uuid)){c.classList.add('hl');c.style.setProperty('--hl',color);}
    else c.classList.add('dimmed');});
  document.getElementById('bannerDot').style.background=color;
  document.getElementById('bannerText').textContent=
    (hl.label||'Proposed action')+' — '+hl.uuids.length+' card'+(hl.uuids.length===1?'':'s');
  banner.style.borderBottomColor=color;banner.className='banner show';
}

function render(){
  const board=document.getElementById('board');board.innerHTML='';
  const cols={};BOARD.contexts.forEach(c=>cols[c]=[]);
  BOARD.pending.forEach(t=>{const c=firstContext(t.tags);if(c)cols[c].push(t);});
  // overdue first, then newest-created first (entry descending)
  for(const c in cols)cols[c].sort((a,b)=>(isOverdue(b.due)-isOverdue(a.due))
    ||((b.entry||'')<(a.entry||'')?-1:(b.entry||'')>(a.entry||'')?1:0));
  BOARD.contexts.forEach(c=>{if(cols[c].length===0&&c!=='inbox')return;
    board.appendChild(column(c,BOARD.labels[c]||c,cols[c],false));});
  board.appendChild(column('done','✅ Done (since '+BOARD.doneSince.slice(0,10)+')',BOARD.done,true));
  document.getElementById('stats').innerHTML=BOARD.pending.length+' pending · '+
    '<span class="done">'+BOARD.done.length+' done since '+BOARD.doneSince.slice(0,10)+'</span> · '+BOARD.generated;
  applyHighlight();
}

// settings panel
const gear=document.getElementById('gear'),panel=document.getElementById('settings'),
  setSw=document.getElementById('setSwatches'),setCl=document.getElementById('setClaude');
setSw.checked=settings.swatches;setCl.checked=settings.claude;
gear.onclick=()=>panel.classList.toggle('open');
setSw.onchange=()=>{settings.swatches=setSw.checked;
  localStorage.setItem('kb_swatches',setSw.checked?'1':'0');render();};
setCl.onchange=()=>{settings.claude=setCl.checked;
  localStorage.setItem('kb_claude',setCl.checked?'1':'0');applyHighlight();};
document.addEventListener('click',(e)=>{if(!panel.contains(e.target)&&e.target!==gear)panel.classList.remove('open');});

// decline / dismiss Claude's current proposal from the board banner
document.getElementById('bannerX').onclick=async()=>{
  if(await api('decline',{})){toast('declined');HILITE={version:-1,highlight:null};applyHighlight();}};

// poll highlight fast (~2s) for real-time proposals; full board slower (15s)
async function pollHighlight(){try{const r=await fetch('/api/highlight');const j=await r.json();
  if(j.version!==HILITE.version){HILITE=j;applyHighlight();}}catch(e){}}

// don't auto-refresh (which rebuilds the DOM and would wipe an in-progress
// edit + its undo history) while a card is being edited
function isEditing(){const a=document.activeElement;
  return a&&(a.isContentEditable||a.tagName==='INPUT'||a.tagName==='TEXTAREA');}

// Ctrl/Cmd+Z = undo the last card action (done, move, delete, edit, ...).
// While editing text in a card, let the browser's native text-undo run instead.
document.addEventListener('keydown',async(e)=>{
  if((e.ctrlKey||e.metaKey)&&!e.shiftKey&&e.key.toLowerCase()==='z'){
    if(isEditing())return;
    e.preventDefault();
    if(await api('undo',{})){toast('undone ↩');load();}
  }
});

load();
setInterval(()=>{if(!isEditing())load();},15000);
setInterval(pollHighlight,2000);
</script>
</body></html>"""


PROPOSAL_PAGE = r"""<!DOCTYPE html>
<html lang="en"><head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Claude · proposed changes</title>
<style>
  :root{--bg:#0f1117;--surface:#1a1d27;--card:#22252f;--border:#2e3140;
    --text:#e2e4e9;--dim:#8b8fa3;--faint:#5c5f73;
    --del:#ef4444;--add:#22c55e;--move:#f59e0b;--edit:#6c9eff;--proj:#a855f7}
  @media (prefers-color-scheme:light){:root{--bg:#f0f2f5;--surface:#fff;
    --card:#fff;--border:#e0e2e8;--text:#1a1d27;--dim:#6b7080;--faint:#9ca0b0}}
  *{margin:0;padding:0;box-sizing:border-box}
  body{font-family:'JetBrains Mono','SF Mono',monospace;background:var(--bg);
    color:var(--text);min-height:100vh}
  .head{padding:14px 20px;background:var(--surface);
    border-bottom:1px solid var(--border);position:sticky;top:0;z-index:2}
  .head h1{font-size:14px;font-weight:600;letter-spacing:.3px}
  .head .sub{font-size:11px;color:var(--faint);margin-top:3px}
  .head .note{font-size:11px;color:var(--dim);margin-top:6px}
  .wrap{max-width:760px;margin:0 auto;padding:18px}
  .empty{text-align:center;color:var(--faint);font-size:13px;padding:80px 20px;line-height:1.7}
  .op{background:var(--card);border:1px solid var(--border);border-left:4px solid var(--border);
    border-radius:8px;padding:12px 14px;margin-bottom:10px;animation:in .2s}
  @keyframes in{from{opacity:0;transform:translateY(4px)}to{opacity:1}}
  .op.delete{border-left-color:var(--del)}
  .op.add{border-left-color:var(--add)}
  .op.move{border-left-color:var(--move)}
  .op.due,.op.priority,.op.tag{border-left-color:var(--edit)}
  .op.project{border-left-color:var(--proj)}
  .badge{display:inline-block;font-size:10px;font-weight:700;text-transform:uppercase;
    letter-spacing:.4px;padding:2px 7px;border-radius:4px;margin-bottom:7px}
  .badge.delete{background:rgba(239,68,68,.15);color:var(--del)}
  .badge.add{background:rgba(34,197,94,.15);color:var(--add)}
  .badge.move{background:rgba(245,158,11,.15);color:var(--move)}
  .badge.due,.badge.priority,.badge.tag{background:rgba(108,158,255,.15);color:var(--edit)}
  .badge.project{background:rgba(168,85,247,.15);color:var(--proj)}
  .desc{font-size:13px;line-height:1.45}
  .op.delete .desc{text-decoration:line-through;color:var(--dim)}
  .ctx{font-size:10px;color:var(--faint);margin-top:4px}
  .change{font-size:12px;margin-top:6px;color:var(--dim);display:flex;
    align-items:center;gap:8px;flex-wrap:wrap}
  .from{color:var(--faint);text-decoration:line-through}
  .to{color:var(--text);font-weight:600}
  .arrow{color:var(--move)}
  .chip{font-size:10px;background:var(--bg);border:1px solid var(--border);
    padding:1px 6px;border-radius:3px}
  .pulse{display:inline-block;width:8px;height:8px;border-radius:50%;
    background:var(--add);margin-right:6px;animation:blink 1.2s infinite}
  @keyframes blink{0%,100%{opacity:1}50%{opacity:.3}}
</style></head>
<body>
  <div class="head">
    <h1>Claude · proposed changes</h1>
    <div class="sub" id="sub">nothing staged</div>
    <div class="note"><span class="pulse"></span>This is Claude's workspace. Confirm or adjust in the terminal. Nothing here is done until you say so.</div>
  </div>
  <div class="wrap" id="wrap"></div>
<script>
let VER=-1;
function esc(s){const d=document.createElement('div');d.textContent=s==null?'':s;return d.innerHTML;}
function chips(arr){return (arr||[]).map(t=>'<span class="chip">'+esc(t)+'</span>').join(' ');}

// Humanise a YYYY-MM-DD date: relative within a week, else "3 October 2026".
function fmtDate(s){
  if(!s)return '';
  const m=String(s).match(/^(\d{4})-(\d{2})-(\d{2})/);if(!m)return s;
  const d=new Date(+m[1],+m[2]-1,+m[3]);if(isNaN(d))return s;
  const today=new Date();today.setHours(0,0,0,0);
  const delta=Math.round((d-today)/86400000);
  if(delta===0)return 'today';
  if(delta===1)return 'tomorrow';
  if(delta===-1)return 'yesterday';
  if(delta>1&&delta<=7){
    const wd=d.toLocaleDateString('en-GB',{weekday:'long'});
    const monday=x=>{const y=new Date(x);y.setDate(y.getDate()-((y.getDay()+6)%7));y.setHours(0,0,0,0);return y;};
    const weeks=Math.round((monday(d)-monday(today))/(7*86400000));
    return (weeks<=0?'this ':'next ')+wd+', '+d.getDate()+' '+d.toLocaleDateString('en-GB',{month:'long'});
  }
  return d.getDate()+' '+d.toLocaleDateString('en-GB',{month:'long'})+' '+d.getFullYear();
}

function opEl(o){
  const el=document.createElement('div');el.className='op '+o.action;
  let inner='<span class="badge '+o.action+'">'+o.action+'</span>';
  inner+='<div class="desc">'+esc(o.desc||o.to||'')+'</div>';
  if(o.action==='delete'){
    if(o.ctx)inner+='<div class="ctx">from: '+esc(o.ctx)+'</div>';}
  else if(o.action==='add'){
    let bits=[];if(o.tags&&o.tags.length)bits.push(chips(o.tags));
    if(o.project)bits.push('<span class="chip">project:'+esc(o.project)+'</span>');
    if(o.due)bits.push('<span class="chip">due: '+esc(fmtDate(o.due))+'</span>');
    if(bits.length)inner+='<div class="change">'+bits.join(' ')+'</div>';}
  else if(o.action==='move'){
    inner+='<div class="change"><span class="from">'+esc(o.from||'(none)')+
      '</span><span class="arrow">→</span><span class="to">'+esc(o.to)+'</span></div>';}
  else if(o.action==='due'||o.action==='priority'||o.action==='project'){
    const fmt=(o.action==='due')?fmtDate:(x=>x);
    inner+='<div class="change">'+o.action+': <span class="from">'+esc(fmt(o.from)||'(none)')+
      '</span><span class="arrow">→</span><span class="to">'+esc(o.to?fmt(o.to):'(cleared)')+'</span></div>';}
  else if(o.action==='tag'){
    let bits=[];(o.add||[]).forEach(t=>bits.push('<span class="to">+'+esc(t)+'</span>'));
    (o.remove||[]).forEach(t=>bits.push('<span class="from">-'+esc(t)+'</span>'));
    inner+='<div class="change">'+bits.join(' ')+'</div>';}
  el.innerHTML=inner;return el;
}

async function poll(){
  try{const r=await fetch('/api/proposal');const j=await r.json();
    if(j.version===VER)return;VER=j.version;
    const wrap=document.getElementById('wrap'),sub=document.getElementById('sub');
    wrap.innerHTML='';
    const p=j.proposal;
    if(!p||!p.ops||!p.ops.length){
      sub.textContent='nothing staged';
      wrap.innerHTML='<div class="empty">No proposed changes yet.<br>'+
        'When Claude proposes adding, deleting, moving, or editing tasks,<br>they appear here as a clear before → after list.</div>';
      return;}
    sub.textContent=p.ops.length+' change'+(p.ops.length===1?'':'s')+' staged'+(p.note?' · '+p.note:'');
    p.ops.forEach(o=>wrap.appendChild(opEl(o)));
  }catch(e){}
}
poll();setInterval(poll,1500);
</script>
</body></html>"""


# --- entrypoint -------------------------------------------------------------

def cmd_highlight(argv: list[str]) -> None:
    """argv is everything after --highlight."""
    label = "Proposed action"
    if "--label" in argv:
        i = argv.index("--label")
        if i + 1 < len(argv):
            label = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    color = "red"
    if argv and argv[0] in HILITE_COLORS:
        color = argv.pop(0)
    rest = argv
    if rest and all(UUID_RE.match(x) for x in rest):
        uuids = rest
    elif rest:
        uuids = [r["uuid"] for r in export(rest)]  # treat as task filter
    else:
        uuids = []
    write_highlight(color, label, uuids)
    print(f"Highlighted {len(uuids)} card(s) {color}: {label}")


def main():
    argv = sys.argv[1:]

    if "--clear-done" in argv:
        print(f"Done column cleared. Counting completions after {clear_done()}.")
        return
    if "--clear-highlight" in argv:
        clear_highlight()
        print("Highlight cleared.")
        return
    if "--highlight" in argv:
        i = argv.index("--highlight")
        cmd_highlight(argv[i + 1:])
        return

    port = 8787
    if "--port" in argv:
        i = argv.index("--port")
        if i + 1 < len(argv):
            port = int(argv[i + 1])

    ensure_color_uda()
    if not DONE_MARKER.exists():
        clear_done()

    url = f"http://127.0.0.1:{port}/"
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Live board: {url}  (Ctrl+C to stop)")
    if "--no-open" not in argv:
        try:
            webbrowser.open(url)
        except Exception:
            print(f"Open it manually: {url}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
