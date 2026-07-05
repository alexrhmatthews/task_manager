#!/usr/bin/env python3
"""
trello_server.py — the always-on backend for the Trello-backed task system.

It is the evolution of the old kanban_server.py. It owns EVERYTHING that talks
to Trello (through trello_client, which is the single rate-limited path), keeps
an in-memory board cache, serves the GUI (live board + proposal window), writes
the daily backup, and exposes a localhost API that the thin MCP (mcp_server.py)
drives. Claude never touches Trello directly; it only calls this server.

Run it in its own terminal:
    python3 trello_server.py                 # serves http://127.0.0.1:8787
    python3 trello_server.py --port 9000
    python3 trello_server.py --no-open
    python3 trello_server.py --clear-done     # archive Done cards, advance marker

Two write paths:
  - /api/action     Alex's own manual board edits -> applied to Trello directly
  - /mcp/*          Claude stages proposals; nothing hits Trello until /mcp/commit
"""

import json
import queue
import re
import sys
import threading
import time
import webbrowser
from datetime import datetime, date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import gtd_map as G
from board_pages import EMAILS_PAGE, NOTES_PAGE, PAGE, PLAN_PAGE, PROPOSAL_PAGE
from trello_client import TrelloClient, TrelloError, load_config

HERE = Path(__file__).resolve().parent
NOTES_DIR = HERE / "obsidian-staging"
EMAILS_DIR = HERE / "email-drafts"
DONE_MARKER = HERE / ".kanban-done-since"
HILITE_FILE = HERE / ".kanban-highlight.json"
PROPOSAL_FILE = HERE / ".kanban-proposal.json"
BACKUP_DIR = HERE / "backups"
AUDIT_LOG = HERE / "mcp-audit.log"
# Running log of proposed changes Alex toggled OFF in the proposal window before
# approving. The agent reads this before staging so it stops re-proposing things
# Alex has rejected. Human-readable markdown; gitignored.
PROPOSAL_WORKSPACE = HERE / "proposal-workspace.md"
# The time-blocked day/week plan the morning/weekly review drafts with Alex. It
# is a staging surface for the schedule (never touches Trello): blocks appear on
# /plan as they are proposed, Alex approves in the GUI, then the agent writes the
# approved snapshot into the vault .md files.
PLAN_FILE = HERE / ".kanban-plan.json"
PLAN_RESULT_FILE = HERE / ".kanban-plan-approved.json"

REFRESH_SECS = 15

SWATCHES = {
    "": "none", "red": "#ef4444", "amber": "#f59e0b", "green": "#22c55e",
    "blue": "#3b82f6", "purple": "#a855f7",
}
HILITE_COLORS = {"delete": "red", "move": "amber", "due": "blue",
                 "priority": "blue", "project": "purple", "tag": "blue",
                 "add": "green", "edit": "blue", "done": "green", "note": "purple"}

CLIENT: TrelloClient | None = None
CACHE: dict = {"lists": [], "labels": [], "cards": [], "generated": "", "ts": 0}
CACHE_LOCK = threading.Lock()

# Approvals don't block: a committed batch is dropped on this queue and written
# to Trello by a background worker, so Alex is straight onto the next change.
WRITE_Q: "queue.Queue[dict]" = queue.Queue()
WRITE_STATUS: dict = {"queued": 0, "writing": False, "last": "", "errors": []}
WRITE_LOCK = threading.Lock()

# Voice mode. The voice MCP / TTS layer pings /api/voice to say "I'm in voice
# mode" (active) and "I'm speaking right now" (speaking). The proposal window
# polls this and shows a voice orb that reacts while Claude talks. It's just a
# signal flag; no audio flows through here. `speaking` auto-expires so a missed
# "stopped" ping can't leave the orb stuck on.
VOICE: dict = {"active": False, "speaking": False, "ts": 0.0, "expires": 0.0}
VOICE_LOCK = threading.Lock()
SPEAK_TTL = 8.0  # seconds a single speaking=true persists without a refresh

# Button-only approval/decline events. Agents use this to continue after Alex
# clicks in the GUI, without treating spoken "yes" as permission to commit.
BUTTON_EVENT: dict = {"seq": 0, "kind": "", "ts": "", "ops": 0, "message": ""}
BUTTON_COND = threading.Condition()

# Speech gate. In manual mode Claude stages the line it wants to say and waits
# for Alex to click Go before actually speaking; auto mode speaks freely. The
# server can't hold the voice tool back itself, so this is a protocol the agent
# follows (mirrors the button/approval pattern above). Talk records Alex's
# intent to take a turn (click-driven push-to-talk).
SPEAK: dict = {"mode": "auto", "pending": ""}      # mode: auto|manual
SPEAK_COND = threading.Condition()
SPEAK_GO = {"seq": 0, "talk_seq": 0}               # bumps each time you click Go/Talk


def voice_state() -> dict:
    with VOICE_LOCK:
        speaking = VOICE["speaking"] and time.time() < VOICE["expires"]
        return {"active": VOICE["active"], "speaking": speaking, "ts": VOICE["ts"]}


def set_voice(active=None, speaking=None) -> dict:
    with VOICE_LOCK:
        if active is not None:
            VOICE["active"] = bool(active)
        if speaking is not None:
            VOICE["speaking"] = bool(speaking)
            VOICE["expires"] = time.time() + SPEAK_TTL if speaking else 0.0
            if speaking:
                VOICE["active"] = True  # speaking implies we're in voice mode
        VOICE["ts"] = time.time()
    return voice_state()


def record_button_event(kind: str, ops: int = 0, message: str = "") -> dict:
    with BUTTON_COND:
        BUTTON_EVENT["seq"] += 1
        BUTTON_EVENT["kind"] = kind
        BUTTON_EVENT["ts"] = datetime.now().isoformat(timespec="seconds")
        BUTTON_EVENT["ops"] = int(ops or 0)
        BUTTON_EVENT["message"] = message
        out = dict(BUTTON_EVENT)
        BUTTON_COND.notify_all()
        return out


def button_status() -> dict:
    with BUTTON_COND:
        event = dict(BUTTON_EVENT)
    event["write_status"] = write_status()
    return event


def wait_for_button(since: int = 0, timeout: float = 600.0) -> dict:
    deadline = time.time() + max(1.0, min(float(timeout or 600.0), 3600.0))
    with BUTTON_COND:
        while BUTTON_EVENT["seq"] <= int(since or 0):
            remaining = deadline - time.time()
            if remaining <= 0:
                return {"ok": False, "timeout": True, "event": dict(BUTTON_EVENT),
                        "write_status": write_status()}
            BUTTON_COND.wait(timeout=remaining)
        return {"ok": True, "timeout": False, "event": dict(BUTTON_EVENT),
                "write_status": write_status()}


def speak_state() -> dict:
    with SPEAK_COND:
        return {"mode": SPEAK["mode"], "pending": SPEAK["pending"],
                "has_pending": bool(SPEAK["pending"]), "go_seq": SPEAK_GO["seq"],
                "talk_seq": SPEAK_GO["talk_seq"]}


def set_mode(mode: str) -> dict:
    with SPEAK_COND:
        SPEAK["mode"] = "manual" if mode == "manual" else "auto"
        if SPEAK["mode"] == "auto":
            SPEAK["pending"] = ""                    # never strand a line
        SPEAK_COND.notify_all()
        return {"ok": True, "mode": SPEAK["mode"]}


def stage_speech(text: str) -> dict:
    with SPEAK_COND:
        SPEAK["pending"] = text or ""
        SPEAK_COND.notify_all()
        return {"ok": True, "mode": SPEAK["mode"]}


def speak_go() -> dict:
    with SPEAK_COND:
        SPEAK_GO["seq"] += 1
        SPEAK["pending"] = ""
        SPEAK_COND.notify_all()
        return {"ok": True, "seq": SPEAK_GO["seq"]}


def speak_talk() -> dict:
    with SPEAK_COND:
        SPEAK_GO["talk_seq"] += 1
        SPEAK_COND.notify_all()
        return {"ok": True, "talk_seq": SPEAK_GO["talk_seq"]}


def wait_for_go(since: int = 0, timeout: float = 600.0) -> dict:
    deadline = time.time() + max(1.0, min(float(timeout or 600.0), 3600.0))
    with SPEAK_COND:
        while SPEAK_GO["seq"] <= int(since or 0):
            remaining = deadline - time.time()
            if remaining <= 0:
                return {"ok": False, "timeout": True, "seq": SPEAK_GO["seq"]}
            SPEAK_COND.wait(timeout=remaining)
        return {"ok": True, "timeout": False, "seq": SPEAK_GO["seq"]}


# --- cache + backup ---------------------------------------------------------

def refresh_cache() -> None:
    lists = CLIENT.get_lists()
    labels = CLIENT.get_labels()
    cards = CLIENT.get_cards()
    with CACHE_LOCK:
        CACHE["lists"] = lists
        CACHE["labels"] = labels
        CACHE["cards"] = cards
        CACHE["generated"] = datetime.now().strftime("%A %d %B, %H:%M")
        CACHE["ts"] = time.time()
    write_backup(lists, labels, cards)


def write_backup(lists, labels, cards) -> None:
    """One dated file per day; overwritten all day, so each date file ends up
    holding that day's final board state. One backup per day, no scheduler."""
    BACKUP_DIR.mkdir(exist_ok=True)
    fname = BACKUP_DIR / f"{date.today().isoformat()}.json"
    fname.write_text(json.dumps({
        "saved": datetime.now().isoformat(),
        "board_id": CLIENT.board_id,
        "lists": lists, "labels": labels, "cards": cards,
    }, ensure_ascii=False))


def audit(action: str, card_id: str, detail: str) -> None:
    with AUDIT_LOG.open("a") as f:
        f.write(f"{datetime.now().isoformat()}\t{action}\t{card_id}\t{detail}\n")


# --- cache-derived lookups --------------------------------------------------

def _snapshot():
    with CACHE_LOCK:
        return (list(CACHE["lists"]), list(CACHE["labels"]),
                list(CACHE["cards"]), CACHE["generated"])


def _labels_by_id():
    with CACHE_LOCK:
        return {l["id"]: (l.get("name") or "") for l in CACHE["labels"]}


def tw_due(iso: str | None) -> str:
    """Trello ISO due -> the YYYYMMDDT000000Z shape the board JS expects."""
    if not iso:
        return ""
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", iso)
    return f"{m.group(1)}{m.group(2)}{m.group(3)}T000000Z" if m else ""


def to_iso(ymd: str) -> str:
    return f"{ymd}T12:00:00.000Z" if ymd else ""


def card_label_names(card: dict, labels_by_id: dict) -> list[str]:
    names = [(l.get("name") or "") for l in card.get("labels", []) if l.get("name")]
    if not names:  # some endpoints give idLabels only
        names = [labels_by_id.get(i, "") for i in card.get("idLabels", [])]
    return [n for n in names if n]


def shape_card(card: dict, list_ctx: dict, labels_by_id: dict) -> dict:
    ctx = list_ctx.get(card.get("idList"), "")
    lbl_names = card_label_names(card, labels_by_id)
    tags, priority, project = G.parse_labels(lbl_names)
    desc = (card.get("desc") or "").strip()
    return {
        "id": card.get("idShort", ""),
        "uuid": card["id"],
        "context": ctx,
        "description": card.get("name", ""),
        "tags": [ctx] + [t for t in tags if t != ctx],
        "project": project,
        "due": tw_due(card.get("due")),
        "priority": priority,
        "color": "",
        "annotations": [{"description": desc}] if desc else [],
        "entry": card.get("dateLastActivity", ""),
    }


def list_context_map(lists) -> tuple[dict, str | None]:
    """{list_id: context} plus the done list's id (or None).

    A card's context IS its Trello list name — we mirror the real board rather
    than remap onto a fixed taxonomy. The one special list is Done."""
    ctx = {}
    done_id = None
    for l in lists:
        if G.is_done_list(l["name"]):
            ctx[l["id"]] = "done"
            done_id = l["id"]
        else:
            ctx[l["id"]] = l["name"]
    return ctx, done_id


def live_list_names(lists=None) -> list[str]:
    """Open, non-done list names in board order — the board's columns."""
    if lists is None:
        lists, _, _, _ = _snapshot()
    return [l["name"] for l in lists if not G.is_done_list(l["name"])]


# --- board payload for the GUI ----------------------------------------------

def done_since() -> str:
    if DONE_MARKER.exists() and DONE_MARKER.read_text().strip():
        return DONE_MARKER.read_text().strip()
    return (date.today() - timedelta(days=7)).strftime("%Y-%m-%dT00:00:00")


def inbox_list_name(lists) -> str | None:
    """Whatever list the board uses as its inbox (detected, not hard-coded), or
    None if this board has no inbox list. Inbox is a concept across boards."""
    for l in lists:
        if not G.is_done_list(l["name"]) and G.is_inbox_list(l["name"]):
            return l["name"]
    return None


def build_board() -> dict:
    lists, labels, cards, generated = _snapshot()
    list_ctx, done_id = list_context_map(lists)
    labels_by_id = {l["id"]: (l.get("name") or "") for l in labels}
    pending, done = [], []
    for c in cards:
        shaped = shape_card(c, list_ctx, labels_by_id)
        (done if c.get("idList") == done_id else pending).append(shaped)
    columns = live_list_names(lists)
    inbox_name = inbox_list_name(lists)
    inbox_cards = [t for t in pending if t["context"] == inbox_name] if inbox_name else []
    return {
        "contexts": columns,
        "labels": {name: name for name in columns},
        "swatches": SWATCHES,
        "pending": pending,
        "done": done,
        "doneSince": done_since(),
        "highlight": read_highlight(),
        "highlightVersion": highlight_version(),
        "generated": generated,
        "inbox": {
            "list": inbox_name,          # None if the board has no inbox list
            "count": len(inbox_cards),
            "cards": inbox_cards,
        },
    }


# --- card resolution (filters) ----------------------------------------------

def resolve_cards(filt: dict) -> list[dict]:
    """Shape + filter cache cards. filt keys (all optional, AND-ed):
    ids (card ids or short numbers), context, project, tag, search."""
    lists, labels, cards, _ = _snapshot()
    list_ctx, done_id = list_context_map(lists)
    labels_by_id = {l["id"]: (l.get("name") or "") for l in labels}
    ids = {str(x) for x in (filt.get("ids") or [])}
    ctx = (filt.get("context") or "").strip().lower() or None
    proj = filt.get("project")
    tag = filt.get("tag")
    search = (filt.get("search") or "").lower()
    include_done = bool(ids) or filt.get("include_done")
    out = []
    for c in cards:
        if c.get("idList") == done_id and not include_done:
            continue
        s = shape_card(c, list_ctx, labels_by_id)
        if ids and not (str(s["id"]) in ids or s["uuid"] in ids):
            continue
        if ctx:
            sctx = (s["context"] or "").strip().lower()
            # "inbox" matches whatever list the board detects as its inbox
            # (emoji/prefix and case differences are ignored).
            if ctx == "inbox":
                if not G.is_inbox_list(s["context"]):
                    continue
            elif sctx != ctx:
                continue
        if proj and s["project"] != proj:
            continue
        if tag and tag not in s["tags"]:
            continue
        if search and search not in s["description"].lower():
            continue
        out.append(s)
    return out


# --- highlight + proposal side-channels (files, same as before) -------------

def read_highlight():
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


def write_highlight(color, label, uuids, kinds=None):
    HILITE_FILE.write_text(json.dumps({"color": color, "label": label,
                                       "uuids": uuids, "kinds": kinds or []}))


def clear_highlight():
    if HILITE_FILE.exists():
        HILITE_FILE.unlink()


def read_proposal():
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


def load_prop():
    return read_proposal() or {"ops": [], "note": ""}


def save_prop(p):
    PROPOSAL_FILE.write_text(json.dumps(p))
    refresh_highlight(p)


def clear_proposal():
    if PROPOSAL_FILE.exists():
        PROPOSAL_FILE.unlink()


def refresh_highlight(p):
    uuids = [o["uuid"] for o in p["ops"] if o.get("uuid")]
    if not uuids:
        clear_highlight()
        return
    color = HILITE_COLORS.get(p["ops"][0]["action"], "red")
    label = p.get("note") or f"{len(p['ops'])} proposed change(s)"
    kinds = sorted({o["action"] for o in p["ops"]})
    write_highlight(color, label, uuids, kinds)


# --- list / label resolution for writes -------------------------------------

def ensure_context_list(ctx: str) -> str:
    """Resolve a column (Trello list) by its exact name; create it if absent."""
    lists, _, _, _ = _snapshot()
    for l in lists:
        if not G.is_done_list(l["name"]) and l["name"].lower() == ctx.lower():
            return l["id"]
    newl = CLIENT.create_list(ctx)
    refresh_cache()
    return newl["id"]


def first_column_name() -> str:
    names = live_list_names()
    return names[0] if names else "Inbox"


def first_context_list_id() -> str:
    """First non-done list (used when reopening a Done card)."""
    lists, _, _, _ = _snapshot()
    for l in lists:
        if not G.is_done_list(l["name"]):
            return l["id"]
    newl = CLIENT.create_list("Inbox")
    refresh_cache()
    return newl["id"]


def origin_before_done(uuid: str, done_id: str) -> str | None:
    """The list a card sat in immediately before it was last moved into Done,
    if that list still exists and is open. Read from Trello's own move history,
    so it works even when the card was completed by dragging in the Trello app."""
    try:
        moves = CLIENT.get_card_list_moves(uuid)
    except TrelloError:
        return None
    lists, _, _, _ = _snapshot()
    open_ids = {l["id"] for l in lists}
    for a in moves:  # newest first
        data = a.get("data", {})
        after = (data.get("listAfter") or {}).get("id")
        before = (data.get("listBefore") or {}).get("id")
        if after == done_id and before and before != done_id and before in open_ids:
            return before
    return None


def ensure_done_list() -> str:
    lists, _, _, _ = _snapshot()
    for l in lists:
        if G.is_done_list(l["name"]):
            return l["id"]
    newl = CLIENT.create_list(G.DONE_LIST_NAME)
    refresh_cache()
    return newl["id"]


def set_priority(uuid: str, prio: str):
    card = CLIENT.get_card(uuid)
    lbi = _labels_by_id()
    prio_names = {n.lower() for n in G.PRIORITY_LABEL.values()} | set(G._PRIORITY_ALIASES)
    for lid in card.get("idLabels", []):
        if lbi.get(lid, "").lower() in prio_names:
            CLIENT.remove_label(uuid, lid)
    if prio in ("H", "M", "L"):
        lbl = CLIENT.ensure_label(G.PRIORITY_LABEL[prio], "orange" if prio == "H" else "yellow")
        CLIENT.add_label(uuid, lbl["id"])


def set_project(uuid: str, proj: str):
    card = CLIENT.get_card(uuid)
    lbi = _labels_by_id()
    for lid in card.get("idLabels", []):
        if lbi.get(lid, "").lower().startswith(G.PROJECT_LABEL_PREFIX):
            CLIENT.remove_label(uuid, lid)
    if proj:
        lbl = CLIENT.ensure_label(G.project_label_name(proj), "purple")
        CLIENT.add_label(uuid, lbl["id"])


def set_tags(uuid: str, add: list[str], remove: list[str]):
    for name in add:
        lbl = CLIENT.ensure_label(name)
        CLIENT.add_label(uuid, lbl["id"])
    if remove:
        card = CLIENT.get_card(uuid)
        lbi = _labels_by_id()
        rem = {r.lower() for r in remove}
        for lid in card.get("idLabels", []):
            if lbi.get(lid, "").lower() in rem:
                CLIENT.remove_label(uuid, lid)


# --- staging (proposals) ----------------------------------------------------

def stage_delete(cards, hard=False):
    p = load_prop()
    for t in cards:
        p["ops"].append({"action": "delete", "uuid": t["uuid"], "desc": t["description"],
                         "ctx": t["context"], "hard": bool(hard)})
    save_prop(p)
    return f"staged {len(cards)}× {'HARD delete' if hard else 'delete (archive)'}"


def stage_move(cards, to_ctx):
    names = live_list_names()
    if not any(n.lower() == to_ctx.lower() for n in names):
        return f"unknown list '{to_ctx}'. Board lists: {', '.join(names)}"
    p = load_prop()
    for t in cards:
        p["ops"].append({"action": "move", "uuid": t["uuid"], "desc": t["description"],
                         "from": t["context"], "to": to_ctx})
    save_prop(p)
    return f"staged {len(cards)}× move → {to_ctx}"


def stage_attr(action, value, cards):
    value = "" if value == "none" else value
    if action == "due" and value and not re.match(r"^\d{4}-\d{2}-\d{2}$", value):
        return "bad date (use YYYY-MM-DD or none)"
    if action == "priority" and value not in ("", "L", "M", "H"):
        return "bad priority (L|M|H|none)"
    p = load_prop()
    for t in cards:
        frm = {"due": (t["due"][:4] + "-" + t["due"][4:6] + "-" + t["due"][6:8]) if t["due"] else "",
               "priority": t["priority"], "project": t["project"]}[action]
        p["ops"].append({"action": action, "uuid": t["uuid"], "desc": t["description"],
                         "from": frm, "to": value})
    save_prop(p)
    return f"staged {len(cards)}× {action} → {value or '(cleared)'}"


def stage_edit(value, cards):
    value = (value or "").strip()
    if not value:
        return "edit needs new text"
    p = load_prop()
    for t in cards:
        p["ops"].append({"action": "edit", "uuid": t["uuid"], "desc": t["description"],
                         "from": t["description"], "to": value})
    save_prop(p)
    return f"staged {len(cards)}× edit text"


def stage_obsidian(subject, dest, snippet, cards):
    """Stage turning inbox card(s) into Obsidian note(s): subject header, vault
    destination, snippet. Cardless (pure info) is allowed too.

    For card-sourced notes the snippet is always the card's verbatim
    description — Alex's original text, typos and all. Any `snippet` the
    caller supplies is ignored for those; agents don't get to paraphrase his
    material on the way into the vault."""
    if not (subject or snippet):
        return "note needs a subject or snippet"
    p = load_prop()
    if cards:
        for t in cards:
            p["ops"].append({"action": "note", "uuid": t["uuid"], "desc": t["description"],
                             "subject": subject or t["description"], "dest": dest,
                             "snippet": t["description"]})
        n = len(cards)
    else:
        p["ops"].append({"action": "note", "uuid": "", "desc": "",
                         "subject": subject, "dest": dest, "snippet": snippet})
        n = 1
    save_prop(p)
    return f"staged {n}× obsidian note → {dest or '(dest TBD)'}"


def stage_tag(add, remove, cards):
    p = load_prop()
    for t in cards:
        p["ops"].append({"action": "tag", "uuid": t["uuid"], "desc": t["description"],
                         "add": add, "remove": remove})
    save_prop(p)
    return f"staged {len(cards)}× tag (+{','.join(add)} -{','.join(remove)})"


def stage_add(desc, tags, project, due, priority):
    if not desc:
        return "add needs a description"
    p = load_prop()
    p["ops"].append({"action": "add", "desc": desc, "tags": tags or [],
                     "project": project or "", "due": due or "", "priority": priority or ""})
    save_prop(p)
    return f"staged add: {desc[:50]}"


def stage_note(text):
    p = load_prop()
    p["note"] = text
    save_prop(p)
    return "note set"


# --- commit -----------------------------------------------------------------

def apply_op(o: dict):
    a = o["action"]
    if a == "delete":
        if o.get("hard"):
            CLIENT.delete_card_hard(o["uuid"])
            audit("hard-delete", o["uuid"], o.get("desc", ""))
        else:
            CLIENT.archive_card(o["uuid"])
            audit("archive", o["uuid"], o.get("desc", ""))
    elif a == "move":
        CLIENT.move_card(o["uuid"], ensure_context_list(o["to"]))
        audit("move", o["uuid"], f"{o.get('from')} -> {o['to']}")
    elif a == "due":
        CLIENT.set_due(o["uuid"], to_iso(o["to"]))
        audit("due", o["uuid"], f"{o.get('from')} -> {o['to'] or '(cleared)'}")
    elif a == "priority":
        set_priority(o["uuid"], o["to"])
        audit("priority", o["uuid"], f"{o.get('from')} -> {o['to'] or '(cleared)'}")
    elif a == "project":
        set_project(o["uuid"], o["to"])
        audit("project", o["uuid"], f"{o.get('from')} -> {o['to'] or '(cleared)'}")
    elif a == "edit":
        CLIENT.set_name(o["uuid"], o["to"])
        audit("edit", o["uuid"], f"{o.get('from', '')!r} -> {o['to']!r}")
    elif a == "note":
        append_staging_note(o.get("subject", ""), o.get("dest", ""), o.get("snippet", ""))
        if o.get("uuid"):                      # inbox card converted -> archive it
            CLIENT.archive_card(o["uuid"])
        audit("note", o.get("uuid", "-"), f"{o.get('subject', '')} -> {o.get('dest', '')}")
    elif a == "tag":
        set_tags(o["uuid"], o.get("add", []), o.get("remove", []))
        audit("tag", o["uuid"], f"+{o.get('add')} -{o.get('remove')}")
    elif a == "add":
        tags = o.get("tags", [])
        cols = {n.lower() for n in live_list_names()}
        ctx = next((t for t in tags if t.lower() in cols), o.get("context") or first_column_name())
        extra = [t for t in tags if t.lower() not in cols]
        list_id = ensure_context_list(ctx)
        label_ids = []
        for t in extra:
            label_ids.append(CLIENT.ensure_label(t)["id"])
        if o.get("priority"):
            label_ids.append(CLIENT.ensure_label(G.PRIORITY_LABEL[o["priority"]])["id"])
        if o.get("project"):
            label_ids.append(CLIENT.ensure_label(G.project_label_name(o["project"]), "purple")["id"])
        new = CLIENT.create_card(list_id, o["desc"], due=to_iso(o.get("due", "")),
                                 label_ids=label_ids)
        audit("add", new.get("id", "?"), o["desc"])


def op_summary(o: dict) -> str:
    """One-line human description of a staged op (used in the workspace log)."""
    a = o.get("action", "?")
    who = o.get("desc") or o.get("subject") or o.get("to") or ""
    if a == "move":
        detail = f"{o.get('from', '')} → {o.get('to', '')}"
    elif a in ("due", "priority", "project"):
        detail = f"{a} → {o.get('to') or '(cleared)'}"
    elif a == "tag":
        detail = f"+{','.join(o.get('add', []))} -{','.join(o.get('remove', []))}"
    elif a == "add":
        detail = f"new card{(' · project:' + o['project']) if o.get('project') else ''}"
    elif a == "edit":
        detail = f"retitle → {o.get('to', '')}"
    elif a == "note":
        detail = f"→ {o.get('dest', '')}"
    elif a == "delete":
        detail = "hard delete" if o.get("hard") else "archive"
    else:
        detail = ""
    return f"[{a}] {who} — {detail}".strip(" —")


def log_rejected_ops(rejected: list[dict], note: str = "") -> None:
    """Append the ops Alex toggled OFF before approving to the workspace file, so
    the agent can read what he did not want and stop re-proposing it."""
    if not rejected:
        return
    ts = datetime.now().isoformat(timespec="seconds")
    lines = [f"\n## {ts} · declined {len(rejected)} item(s)"]
    if note:
        lines.append(f"batch note: {note}")
    for o in rejected:
        lines.append(f"- {op_summary(o)}")
    with PROPOSAL_WORKSPACE.open("a") as f:
        f.write("\n".join(lines) + "\n")


def log_override_requests(archived: list[dict], notes: list[tuple[dict, str]]) -> None:
    """Append per-item redirects Alex chose in the proposal window: cards he told
    us to archive instead of the staged op (already actioned this commit), and
    cards he left untouched with a note about what he actually wants (for the
    agent to read and restage). This is the record the agent must read before the
    next batch so it acts on Alex's instruction, not the guess it first staged."""
    if not archived and not notes:
        return
    ts = datetime.now().isoformat(timespec="seconds")
    n = len(archived) + len(notes)
    lines = [f"\n## {ts} · redirected {n} item(s)"]
    for o in archived:
        lines.append(f"- [archived instead] {o.get('desc') or op_summary(o)}")
    for o, text in notes:
        lines.append(f"- [do instead → Claude] {o.get('desc') or op_summary(o)} — {text}")
    with PROPOSAL_WORKSPACE.open("a") as f:
        f.write("\n".join(lines) + "\n")


def commit(source: str = "mcp", deselected=None, overrides=None) -> dict:
    """Approve = enqueue and return immediately. The pre-commit backup is taken
    now (cheap, local); the Trello writes happen on the background worker so the
    approve call never blocks. This is what makes the voice flow feel instant.

    `deselected` is a list of op indices Alex toggled OFF in the proposal window;
    those are NOT written (their cards stay untouched) and are logged to the
    workspace file.

    `overrides` are per-item redirects Alex chose by right-clicking a staged
    item: each is {oi, kind, text}. The original op at `oi` is never written.
    kind 'archive' replaces it with an archive of that card in this same commit;
    kind 'note' leaves the card untouched and records what Alex wants instead so
    the agent restages it. Only the still-selected ops (plus archive redirects)
    are committed."""
    p = read_proposal()
    if not p or not p["ops"]:
        return {"ok": False, "message": "nothing staged"}
    all_ops = list(p["ops"])
    drop = {int(i) for i in (deselected or []) if str(i).lstrip("-").isdigit()}
    ov_map = {}
    for ov in (overrides or []):
        try:
            oi = int(ov.get("oi"))
        except (TypeError, ValueError):
            continue
        if 0 <= oi < len(all_ops):
            ov_map[oi] = ov
            drop.add(oi)                     # the guessed op is never written
    extra, archived_reqs, note_reqs = [], [], []
    for oi, ov in ov_map.items():
        src = all_ops[oi]
        if ov.get("kind") == "archive":
            if src.get("uuid"):              # can't archive a not-yet-created card
                extra.append({"action": "delete", "uuid": src["uuid"],
                              "desc": src.get("desc", ""),
                              "ctx": src.get("from") or src.get("ctx", ""), "hard": False})
                archived_reqs.append(src)
        elif ov.get("kind") == "note":
            note_reqs.append((src, (ov.get("text") or "").strip()))
    ops = [o for i, o in enumerate(all_ops) if i not in drop] + extra
    rejected = [o for i, o in enumerate(all_ops) if i in drop and i not in ov_map]
    log_rejected_ops(rejected, p.get("note", ""))
    log_override_requests(archived_reqs, note_reqs)
    if not ops:                              # everything was toggled off
        clear_proposal()
        clear_highlight()
        return {"ok": True, "ops": 0, "source": source,
                "message": f"nothing written — you declined all {len(rejected)} item(s)"}
    lists, labels, cards, _ = _snapshot()
    write_backup(lists, labels, cards)      # so any commit can be reconstructed
    WRITE_Q.put({"ops": ops, "note": p.get("note", "")})
    with WRITE_LOCK:
        WRITE_STATUS["queued"] += len(ops)
        WRITE_STATUS["writing"] = True
    clear_proposal()
    clear_highlight()
    skipped = f", skipped {len(rejected)}" if rejected else ""
    return {"ok": True,
            "message": f"approved — writing {len(ops)} change(s) in the background{skipped}",
            "ops": len(ops),
            "source": source}


def commit_worker() -> None:
    """Drains WRITE_Q one batch at a time (preserving order and the single
    rate-limit queue), applies each op to Trello, then refreshes the cache so
    the board catches up. Errors are recorded, not raised, so one bad op can't
    wedge the queue."""
    while True:
        batch = WRITE_Q.get()
        counts, errors = {}, []
        for o in batch["ops"]:
            try:
                apply_op(o)
                counts[o["action"]] = counts.get(o["action"], 0) + 1
            except TrelloError as e:
                errors.append(str(e))
        try:
            refresh_cache()
        except TrelloError:
            pass
        summary = ", ".join(f"{n} {a}" for a, n in counts.items()) or "nothing"
        with WRITE_LOCK:
            WRITE_STATUS["queued"] = max(0, WRITE_STATUS["queued"] - len(batch["ops"]))
            WRITE_STATUS["writing"] = not WRITE_Q.empty() or WRITE_STATUS["queued"] > 0
            WRITE_STATUS["last"] = f"wrote {summary}" + (f" · {len(errors)} error(s)" if errors else "")
            if errors:
                WRITE_STATUS["errors"] = (WRITE_STATUS["errors"] + errors)[-10:]
        WRITE_Q.task_done()


def write_status() -> dict:
    with WRITE_LOCK:
        return dict(WRITE_STATUS)


def cancel() -> dict:
    clear_proposal()
    clear_highlight()
    return {"ok": True, "message": "proposal cleared"}


# --- day/week plan draft ----------------------------------------------------
# Drafted out loud during /morning (and the weekly overview during /review).
# Each block is proposed one at a time and shows live on /plan; Alex approves or
# skips individual blocks with the same GUI button/shortcut as Trello proposals.
# The approval fires a button event (kind plan_approve) the agent waits on, then
# the agent reads the approved snapshot and writes it into the vault .md files.
# Nothing here writes to Trello.

def blank_plan() -> dict:
    return {"generated": datetime.now().strftime("%A %d %B, %H:%M"),
            "day": {"label": "", "date": "", "blocks": []},
            "week": {"label": "", "blocks": []}}


def read_plan():
    if not PLAN_FILE.exists():
        return None
    try:
        return json.loads(PLAN_FILE.read_text() or "null")
    except json.JSONDecodeError:
        return None


def plan_version() -> int:
    try:
        return int(PLAN_FILE.stat().st_mtime) if PLAN_FILE.exists() else 0
    except OSError:
        return 0


def load_plan() -> dict:
    return read_plan() or blank_plan()


def save_plan(p: dict) -> None:
    p["generated"] = datetime.now().strftime("%A %d %B, %H:%M")
    PLAN_FILE.write_text(json.dumps(p, ensure_ascii=False))


def clear_plan() -> None:
    for f in (PLAN_FILE, PLAN_RESULT_FILE):
        if f.exists():
            f.unlink()


def plan_flat(p: dict) -> list[tuple[str, dict]]:
    """Day blocks then week blocks, in stored order. This is the canonical index
    order that both the /plan page and plan_approve use to identify a block, so a
    skipped index means the same block on each side."""
    out = [("day", b) for b in p.get("day", {}).get("blocks", [])]
    out += [("week", b) for b in p.get("week", {}).get("blocks", [])]
    return out


def plan_start(day_label: str, day_date: str, week_label: str) -> str:
    p = blank_plan()
    p["day"]["label"] = day_label or ""
    p["day"]["date"] = day_date or ""
    p["week"]["label"] = week_label or ""
    save_plan(p)
    return "started a fresh plan draft — open /plan to watch it build"


def plan_add_block(scope, time_str, activity, day, date, source, card_id, priority) -> str:
    scope = "week" if scope == "week" else "day"
    activity = (activity or "").strip()
    if not activity:
        return "block needs an activity"
    p = load_plan()
    block = {"time": (time_str or "").strip(), "activity": activity,
             "source": source or ("trello" if card_id else ""),
             "cardId": (card_id or "").strip(), "priority": priority or ""}
    if scope == "week":
        block["day"] = (day or "").strip()
        block["date"] = (date or "").strip()
    p[scope]["blocks"].append(block)
    save_plan(p)
    where = f"{block['time']} " if block["time"] else ""
    return f"added {scope} block: {where}{activity[:50]}"


def _plan_lines(day: dict, week: dict) -> str:
    lines = []
    if day.get("blocks"):
        lines.append(f"DAY — {day.get('label') or day.get('date') or 'today'}")
        for b in day["blocks"]:
            pri = f" !{b['priority']}" if b.get("priority") else ""
            cid = f" #{b['cardId']}" if b.get("cardId") else ""
            t = (b.get("time") or "").rjust(13)
            lines.append(f"  {t}  {b['activity'][:54]}{cid}{pri}")
    if week.get("blocks"):
        lines.append(f"WEEK — {week.get('label', '')}".rstrip(" —"))
        for b in week["blocks"]:
            pri = f" !{b['priority']}" if b.get("priority") else ""
            t = (b.get("time") or "").rjust(11)
            lines.append(f"  {(b.get('day') or '').ljust(4)} {t}  {b['activity'][:48]}{pri}")
    return "\n".join(lines) if lines else "no plan drafted"


def plan_text() -> str:
    p = read_plan()
    if not p:
        return "no plan drafted"
    return _plan_lines(p.get("day", {}), p.get("week", {}))


def plan_result_text() -> str:
    if not PLAN_RESULT_FILE.exists():
        return "no approved plan yet"
    try:
        r = json.loads(PLAN_RESULT_FILE.read_text() or "null")
    except json.JSONDecodeError:
        return "no approved plan yet"
    if not r:
        return "no approved plan yet"
    skip = f"  (skipped {r['skipped']})" if r.get("skipped") else ""
    return f"approved {r.get('approvedAt', '')}{skip}\n{_plan_lines(r.get('day', {}), r.get('week', {}))}"


def plan_approve(deselected=None) -> dict:
    """Write the approved snapshot (dropping blocks Alex toggled off) so the agent
    can read it and write the .md files. Deselected indices are positions in
    plan_flat(). Clears the draft afterwards so the /plan page empties out and
    shows the plan as done instead of leaving the approved blocks on screen."""
    p = read_plan()
    if not p:
        return {"ok": False, "message": "no plan drafted"}
    flat = plan_flat(p)
    drop = {int(i) for i in (deselected or []) if str(i).lstrip("-").isdigit()}
    day_blocks, week_blocks = [], []
    for i, (scope, b) in enumerate(flat):
        if i in drop:
            continue
        (week_blocks if scope == "week" else day_blocks).append(b)
    result = {"approvedAt": datetime.now().isoformat(timespec="seconds"),
              "day": {"label": p.get("day", {}).get("label", ""),
                      "date": p.get("day", {}).get("date", ""), "blocks": day_blocks},
              "week": {"label": p.get("week", {}).get("label", ""), "blocks": week_blocks},
              "skipped": len(drop)}
    PLAN_RESULT_FILE.write_text(json.dumps(result, ensure_ascii=False))
    PLAN_FILE.unlink(missing_ok=True)          # empties /plan on approve
    n = len(day_blocks) + len(week_blocks)
    msg = f"plan approved — {n} block(s)" + (f", {len(drop)} skipped" if drop else "")
    return {"ok": True, "ops": n, "message": msg}


# --- terse text renders for the MCP -----------------------------------------

def show_text(cards) -> str:
    lines = []
    for t in cards:
        ctx = t["context"] or "-"
        proj = f"  ({t['project']})" if t["project"] else ""
        due = f"  due:{t['due'][:4]}-{t['due'][4:6]}-{t['due'][6:8]}" if t["due"] else ""
        pri = f"  !{t['priority']}" if t["priority"] else ""
        lines.append(f"{str(t['id']):>4}  [{ctx}]  {t['description'][:62]}{proj}{due}{pri}")
    lines.append(f"— {len(cards)} card(s)")
    return "\n".join(lines)


def _due_date(t: dict) -> date | None:
    due = t.get("due") or ""
    if len(due) < 8:
        return None
    try:
        return date(int(due[:4]), int(due[4:6]), int(due[6:8]))
    except ValueError:
        return None


def digest_text() -> str:
    cards = resolve_cards({})
    done_cards = build_board().get("done", [])
    today = date.today()
    by_context, by_project, by_priority = {}, {}, {"H": 0, "M": 0, "L": 0, "none": 0}
    due = {"overdue": 0, "today": 0, "next_7_days": 0, "future": 0, "none": 0}
    for t in cards:
        by_context[t["context"] or "(none)"] = by_context.get(t["context"] or "(none)", 0) + 1
        by_project[t["project"] or "(none)"] = by_project.get(t["project"] or "(none)", 0) + 1
        by_priority[t["priority"] or "none"] = by_priority.get(t["priority"] or "none", 0) + 1
        d = _due_date(t)
        if not d:
            due["none"] += 1
        elif d < today:
            due["overdue"] += 1
        elif d == today:
            due["today"] += 1
        elif d <= today + timedelta(days=7):
            due["next_7_days"] += 1
        else:
            due["future"] += 1
    stalled = [p for p in G.ACTIVE_PROJECTS if by_project.get(p, 0) == 0]
    top_contexts = ", ".join(f"{k}:{v}" for k, v in sorted(by_context.items(), key=lambda x: -x[1])[:8])
    top_projects = ", ".join(f"{k}:{v}" for k, v in sorted(by_project.items(), key=lambda x: -x[1])[:8])
    return "\n".join([
        f"pending: {len(cards)}",
        f"done visible: {len(done_cards)}",
        "due: " + ", ".join(f"{k}:{v}" for k, v in due.items()),
        "priority: " + ", ".join(f"{k}:{v}" for k, v in by_priority.items()),
        "contexts: " + (top_contexts or "none"),
        "projects: " + (top_projects or "none"),
        "active projects with no pending next action: " + (", ".join(stalled) or "none"),
    ])


def proposal_text() -> str:
    p = read_proposal()
    if not p or not p["ops"]:
        return "nothing staged"
    out = []
    for o in p["ops"]:
        a = o["action"]
        if a == "delete":
            out.append(f"  delete   {o['desc'][:60]}" + ("  [HARD]" if o.get("hard") else ""))
        elif a == "add":
            extra = " ".join(filter(None, [
                " ".join(f"+{t}" for t in o.get("tags", [])),
                f"project:{o['project']}" if o.get("project") else "",
                f"due:{o['due']}" if o.get("due") else ""]))
            out.append(f"  add      {o['desc'][:50]}  {extra}")
        elif a == "move":
            out.append(f"  move     {o['desc'][:46]}  {o['from'] or '-'} → {o['to']}")
        elif a in ("due", "priority", "project"):
            out.append(f"  {a:<7}  {o['desc'][:46]}  {o['from'] or '-'} → {o['to'] or '(clear)'}")
        elif a == "edit":
            out.append(f"  edit     {o.get('from', '')[:28]} → {o['to'][:28]}")
        elif a == "note":
            out.append(f"  note     {o.get('subject', '')[:34]} → {o.get('dest', '')[:30]}")
        elif a == "tag":
            out.append(f"  tag      {o['desc'][:46]}  +{','.join(o.get('add', []))} -{','.join(o.get('remove', []))}")
    if p.get("note"):
        out.append(f"  note: {p['note']}")
    out.append(f"— {len(p['ops'])} staged")
    return "\n".join(out)


# --- Obsidian staging notes ------------------------------------------------
# An intermediate space: Claude writes processed notes here as plain .md, each
# chunk tagged with where it should go in the vault. Alex edits/pastes into
# Obsidian himself, so the vault stays 100% human-edited. Written DIRECTLY (not
# gated), because it's a scratch space he reviews before anything reaches the vault.

def _note_ok(name: str) -> bool:
    return bool(name) and "/" not in name and ".." not in name


def notes_list() -> list[dict]:
    NOTES_DIR.mkdir(exist_ok=True)
    out = []
    for f in sorted(NOTES_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True):
        out.append({"name": f.name,
                    "modified": datetime.fromtimestamp(f.stat().st_mtime).strftime("%d %b %H:%M"),
                    "content": f.read_text()})
    return out


def note_save(name: str, content: str) -> dict:
    if not _note_ok(name):
        return {"ok": False, "error": "bad note name"}
    NOTES_DIR.mkdir(exist_ok=True)
    if not name.endswith(".md"):
        name += ".md"
    (NOTES_DIR / name).write_text(content)
    return {"ok": True, "name": name}


def note_new(title: str, content: str) -> dict:
    NOTES_DIR.mkdir(exist_ok=True)
    slug = re.sub(r"[^\w\- ]", "", title or "").strip().replace(" ", "-").lower() or "note"
    name = f"{date.today().isoformat()}-{slug}.md"
    (NOTES_DIR / name).write_text(content or "")
    return {"ok": True, "name": name}


def append_staging_note(subject: str, dest: str, snippet: str) -> None:
    """Append one section (subject header, destination line, snippet) to today's
    inbox-notes staging doc. This is the paste-source Alex works from; the vault
    itself is never touched."""
    NOTES_DIR.mkdir(exist_ok=True)
    f = NOTES_DIR / f"{date.today().isoformat()}-inbox-notes.md"
    if not f.exists():
        f.write_text(f"# Inbox → Obsidian · {date.today().isoformat()}\n\n"
                     "> Paste each section into the vault path shown. "
                     "Human-edited; nothing is filed automatically.\n\n")
    with f.open("a") as fh:
        fh.write(f"## {subject or '(untitled)'}\n-> {dest or '(destination TBD)'}\n\n"
                 f"{snippet or ''}\n\n---\n\n")


# --- Email draft staging ----------------------------------------------------
# Quick two-minute email tasks can be drafted during reviews without becoming
# more Trello work. Alex edits/sends them himself from /emails.

def email_list() -> list[dict]:
    EMAILS_DIR.mkdir(exist_ok=True)
    out = []
    for f in sorted(EMAILS_DIR.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True):
        out.append({"name": f.name,
                    "modified": datetime.fromtimestamp(f.stat().st_mtime).strftime("%d %b %H:%M"),
                    "content": f.read_text()})
    return out


def email_save(name: str, content: str) -> dict:
    if not _note_ok(name):
        return {"ok": False, "error": "bad draft name"}
    EMAILS_DIR.mkdir(exist_ok=True)
    if not name.endswith(".md"):
        name += ".md"
    (EMAILS_DIR / name).write_text(content)
    return {"ok": True, "name": name}


def append_email_draft(title: str, to: str, body: str) -> str:
    EMAILS_DIR.mkdir(exist_ok=True)
    f = EMAILS_DIR / f"{date.today().isoformat()}-email-drafts.md"
    if not f.exists():
        f.write_text(f"# Email drafts · {date.today().isoformat()}\n\n"
                     "> Drafted during GTD reviews. Edit and send manually.\n\n")
    clean_title = (title or "Quick email").strip()
    clean_to = (to or "(recipient TBD)").strip()
    with f.open("a") as fh:
        fh.write(f"## {clean_title}\nTo: {clean_to}\n\n{body or ''}\n\n---\n\n")
    return f.name


# --- GUI direct actions (Alex's own edits, applied to Trello immediately) ----

def do_action(op: str, body: dict) -> dict:
    if op == "approve":
        # Alex approving Claude's staged proposal from the GUI. Same write path
        # as the MCP commit tool, but the button event is what agents wait on.
        # `deselected` holds op indices he toggled off in the proposal window;
        # `overrides` holds per-item redirects (archive-instead / note-to-Claude).
        r = commit(source="button", deselected=body.get("deselected"),
                   overrides=body.get("overrides"))
        if r.get("ok"):
            record_button_event("approve", r.get("ops", 0), r.get("message", ""))
        return r
    if op == "decline":
        p = read_proposal()
        ops = len((p or {}).get("ops", []))
        clear_proposal()
        clear_highlight()
        record_button_event("decline", ops, "proposal declined")
        return {"ok": True}
    if op == "plan_approve":
        # Alex approving the drafted day/week plan from /plan. Fires a distinct
        # button event (kind plan_approve) so the agent's wait_for_button knows
        # this is the plan going through, not a Trello proposal.
        r = plan_approve(deselected=body.get("deselected"))
        if r.get("ok"):
            record_button_event("plan_approve", r.get("ops", 0), r.get("message", ""))
        return r
    if op == "plan_decline":
        clear_plan()
        record_button_event("plan_decline", 0, "plan declined")
        return {"ok": True}
    if op == "undo":
        return {"ok": False, "error": "undo isn't available on Trello; edit the card directly or restore from Trello's archive"}
    if op == "color":
        return {"ok": True}  # colour swatches are a no-op against Trello

    if op == "create":
        desc = (body.get("description") or "").strip()
        ctx = body.get("context", "")
        if not desc:
            return {"ok": False, "error": "empty description"}
        if not any(n.lower() == ctx.lower() for n in live_list_names()):
            return {"ok": False, "error": "unknown list"}
        CLIENT.create_card(ensure_context_list(ctx), desc)
        refresh_cache()
        return {"ok": True}

    uuid = body.get("uuid", "")
    if not uuid:
        return {"ok": False, "error": "missing card id"}
    try:
        if op == "done":
            CLIENT.move_card(uuid, ensure_done_list())
        elif op == "undone":
            dest = origin_before_done(uuid, ensure_done_list()) or first_context_list_id()
            CLIENT.move_card(uuid, dest)
        elif op == "delete":
            CLIENT.archive_card(uuid)
        elif op == "move":
            ctx = body.get("context", "")
            if not any(n.lower() == ctx.lower() for n in live_list_names()):
                return {"ok": False, "error": "unknown list"}
            CLIENT.move_card(uuid, ensure_context_list(ctx))
        elif op == "due":
            val = (body.get("value") or "").strip()
            if val and not re.match(r"^\d{4}-\d{2}-\d{2}$", val):
                return {"ok": False, "error": "bad date"}
            CLIENT.set_due(uuid, to_iso(val))
        elif op == "description":
            val = (body.get("value") or "").strip()
            if not val:
                return {"ok": False, "error": "empty description"}
            CLIENT.set_name(uuid, val)
        elif op == "priority":
            val = (body.get("value") or "").strip()
            if val not in ("", "L", "M", "H"):
                return {"ok": False, "error": "bad priority"}
            set_priority(uuid, val)
        else:
            return {"ok": False, "error": f"unknown op {op}"}
    except TrelloError as e:
        return {"ok": False, "error": str(e)}
    refresh_cache()
    return {"ok": True}


# --- MCP localhost API dispatch ---------------------------------------------

def handle_mcp(path: str, body: dict) -> dict:
    if path == "/mcp/show":
        return {"ok": True, "text": show_text(resolve_cards(body.get("filter", {})))}
    if path == "/mcp/count":
        return {"ok": True, "count": len(resolve_cards(body.get("filter", {})))}
    if path == "/mcp/digest":
        return {"ok": True, "text": digest_text()}
    if path == "/mcp/proposal":
        return {"ok": True, "text": proposal_text()}
    if path == "/mcp/button_status":
        return {"ok": True, "event": button_status()}
    if path == "/mcp/wait_for_button":
        return wait_for_button(body.get("since", 0), body.get("timeout", 600))
    if path == "/mcp/get_mode":
        return {"ok": True, **speak_state()}
    if path == "/mcp/stage_speech":
        return {"ok": True, **stage_speech(body.get("text", ""))}
    if path == "/mcp/wait_for_go":
        return wait_for_go(body.get("since", 0), body.get("timeout", 600))
    if path == "/mcp/commit":
        return commit()
    if path == "/mcp/cancel":
        return cancel()
    if path == "/mcp/note":
        return {"ok": True, "message": stage_note(body.get("text", ""))}
    if path == "/mcp/save_note":
        r = note_new(body.get("title", ""), body.get("content", ""))
        return {"ok": r["ok"], "message": f"saved staging note {r.get('name','')} — open /notes to review"}
    if path == "/mcp/save_email_draft":
        name = append_email_draft(body.get("title", ""), body.get("to", ""), body.get("body", ""))
        return {"ok": True, "message": f"saved email draft in {name} — open /emails to review"}
    if path == "/mcp/plan_start":
        return {"ok": True, "message": plan_start(body.get("day_label", ""),
                                                  body.get("day_date", ""), body.get("week_label", ""))}
    if path == "/mcp/plan_block":
        msg = plan_add_block(body.get("scope", "day"), body.get("time", ""), body.get("activity", ""),
                             body.get("day", ""), body.get("date", ""), body.get("source", ""),
                             body.get("card_id", ""), body.get("priority", ""))
        return {"ok": not msg.startswith("block needs"), "message": msg}
    if path == "/mcp/plan_clear":
        clear_plan()
        return {"ok": True, "message": "plan draft cleared"}
    if path == "/mcp/plan_show":
        return {"ok": True, "text": plan_text()}
    if path == "/mcp/plan_result":
        return {"ok": True, "text": plan_result_text()}
    if path == "/mcp/propose":
        kind = body.get("kind")
        if kind == "add":
            msg = stage_add(body.get("desc", "").strip(), body.get("tags"),
                            body.get("project"), body.get("due"), body.get("priority"))
            return {"ok": not msg.startswith("add needs"), "message": msg}
        if kind == "obsidian":
            ncards = resolve_cards(body.get("filter", {})) if body.get("filter") else []
            msg = stage_obsidian(body.get("subject", ""), body.get("dest", ""),
                                 body.get("snippet", ""), ncards)
            return {"ok": not msg.startswith("note needs"), "message": msg}
        cards = resolve_cards(body.get("filter", {}))
        if not cards:
            return {"ok": False, "message": "no matching cards"}
        if kind == "delete":
            msg = stage_delete(cards, hard=bool(body.get("hard")))
        elif kind == "move":
            msg = stage_move(cards, body.get("to", ""))
        elif kind in ("due", "priority", "project"):
            msg = stage_attr(kind, body.get("value", "none"), cards)
        elif kind == "edit":
            msg = stage_edit(body.get("value", ""), cards)
        elif kind == "tag":
            msg = stage_tag(body.get("add", []), body.get("remove", []), cards)
        else:
            return {"ok": False, "message": f"unknown propose kind: {kind}"}
        return {"ok": True, "message": msg, "count": len(cards)}
    return {"ok": False, "message": f"unknown endpoint {path}"}


# --- http server ------------------------------------------------------------

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body: bytes, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200):
        self._send(code, json.dumps(obj).encode(), "application/json")

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/index"):
            self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/proposal":
            self._send(200, PROPOSAL_PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/plan":
            self._send(200, PLAN_PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/notes":
            self._send(200, NOTES_PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/emails":
            self._send(200, EMAILS_PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/api/board":
            self._json(build_board())
        elif self.path == "/api/highlight":
            self._json({"version": highlight_version(), "highlight": read_highlight()})
        elif self.path == "/api/proposal":
            self._json({"version": proposal_version(), "proposal": read_proposal()})
        elif self.path == "/api/plan":
            self._json({"version": plan_version(), "plan": read_plan()})
        elif self.path == "/api/writestatus":
            self._json(write_status())
        elif self.path == "/api/notes":
            self._json({"files": notes_list()})
        elif self.path == "/api/emails":
            self._json({"files": email_list()})
        elif self.path == "/api/voice":
            self._json(voice_state())
        elif self.path == "/api/speak":
            self._json(speak_state())
        elif self.path == "/api/button":
            self._json(button_status())
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        try:
            body = json.loads(self.rfile.read(length) or "{}")
        except json.JSONDecodeError:
            self._json({"ok": False, "error": "bad json"}, 400)
            return
        if self.path == "/api/action":
            self._json(do_action(body.get("op", ""), body))
        elif self.path == "/api/voice":
            self._json(set_voice(active=body.get("active"), speaking=body.get("speaking")))
        elif self.path == "/api/mode":
            self._json(set_mode(body.get("mode", "auto")))
        elif self.path == "/api/speak_go":
            self._json(speak_go())
        elif self.path == "/api/speak_talk":
            self._json(speak_talk())
        elif self.path == "/api/notes/save":
            self._json(note_save(body.get("name", ""), body.get("content", "")))
        elif self.path == "/api/emails/save":
            self._json(email_save(body.get("name", ""), body.get("content", "")))
        elif self.path.startswith("/mcp/"):
            try:
                self._json(handle_mcp(self.path, body))
            except TrelloError as e:
                self._json({"ok": False, "message": str(e)}, 200)
        else:
            self._send(404, b"not found", "text/plain")


# --- background refresh + entrypoint ----------------------------------------

def refresh_loop():
    while True:
        time.sleep(REFRESH_SECS)
        try:
            refresh_cache()
        except TrelloError:
            pass


def cmd_clear_done():
    global CLIENT
    CLIENT = TrelloClient()
    refresh_cache()
    _, _, cards, _ = _snapshot()
    lists, _, _, _ = _snapshot()
    _, done_id = list_context_map(lists)
    n = 0
    for c in cards:
        if c.get("idList") == done_id:
            CLIENT.archive_card(c["id"])
            n += 1
    DONE_MARKER.write_text(datetime.now().strftime("%Y-%m-%dT%H:%M:%S"))
    print(f"Archived {n} Done card(s). Done column reset.")


def main():
    global CLIENT
    argv = sys.argv[1:]

    if "--clear-done" in argv:
        cmd_clear_done()
        return

    port = 8787
    try:
        port = int(load_config().get("port", 8787))
    except TrelloError:
        pass
    if "--port" in argv:
        port = int(argv[argv.index("--port") + 1])

    try:
        CLIENT = TrelloClient()
    except TrelloError as e:
        print(f"Config error: {e}")
        sys.exit(1)

    print("Connecting to Trello…")
    refresh_cache()
    _, _, cards, _ = _snapshot()
    print(f"Board '{CLIENT.get_board().get('name','?')}' loaded: {len(cards)} card(s).")

    threading.Thread(target=refresh_loop, daemon=True).start()
    threading.Thread(target=commit_worker, daemon=True).start()

    url = f"http://127.0.0.1:{port}/"
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Live board: {url}   ·   proposal window: {url}proposal   (Ctrl+C to stop)")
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
