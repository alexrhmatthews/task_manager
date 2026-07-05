#!/usr/bin/env python3
"""
mcp_server.py — the thin MCP that Claude Code drives. It exposes the task verbs
as MCP tools and does nothing but forward them to the always-on backend
(trello_server.py) over localhost. It never touches Trello directly, so the
single rate-limit queue in the backend stays the one chokepoint.

Register in Claude Code via .mcp.json (already in this repo). The backend must
be running (`python3 trello_server.py`) for these tools to work.

Mutations only STAGE a proposal (they appear in the proposal window and ring the
cards on the board). Nothing reaches Trello until `commit`, the human-approved
step. `cancel` discards a staged proposal.
"""

import json
from pathlib import Path

import requests
from mcp.server.fastmcp import FastMCP

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "config.json"


def _base() -> str:
    port = 8787
    if CONFIG.exists():
        try:
            port = int(json.loads(CONFIG.read_text()).get("port", 8787))
        except (ValueError, OSError):
            pass
    return f"http://127.0.0.1:{port}"


def _post(path: str, payload: dict, timeout: float = 60) -> dict:
    try:
        r = requests.post(f"{_base()}{path}", json=payload, timeout=timeout)
        return r.json()
    except requests.exceptions.ConnectionError:
        return {"ok": False, "message": "backend not running — start it with `python3 trello_server.py`"}
    except Exception as e:  # noqa: BLE001
        return {"ok": False, "message": f"backend error: {e}"}


def _filter(ids=None, context=None, project=None, tag=None, search=None) -> dict:
    f = {}
    if ids:
        f["ids"] = ids
    if context:
        f["context"] = context
    if project:
        f["project"] = project
    if tag:
        f["tag"] = tag
    if search:
        f["search"] = search
    return f


mcp = FastMCP("trello-tasks")


# --- reads ------------------------------------------------------------------

@mcp.tool()
def show(context: str = "", project: str = "", tag: str = "",
         search: str = "", ids: list[str] | None = None) -> str:
    """List matching cards, terse. Filter by context, project, tag, text search,
    or explicit card ids/short numbers. No args = all pending cards."""
    return _post("/mcp/show", {"filter": _filter(ids, context, project, tag, search)}).get("text", "")


@mcp.tool()
def count(context: str = "", project: str = "", tag: str = "",
          search: str = "", ids: list[str] | None = None) -> str:
    """Count matching cards (same filters as show)."""
    return str(_post("/mcp/count", {"filter": _filter(ids, context, project, tag, search)}).get("count", 0))


@mcp.tool()
def digest() -> str:
    """Return a compact board digest: counts by context/project/priority, due
    buckets, visible Done count, and active projects with no pending action."""
    return _post("/mcp/digest", {}).get("text", "")


@mcp.tool()
def proposal() -> str:
    """Show the currently staged proposal (what commit would apply)."""
    return _post("/mcp/proposal", {}).get("text", "")


@mcp.tool()
def button_status() -> str:
    """Show the latest GUI button decision event and background write status.
    Agents use the seq value before staging, then wait_for_button after staging."""
    r = _post("/mcp/button_status", {})
    e = r.get("event", {})
    ws = e.get("write_status", {})
    return (
        f"seq={e.get('seq', 0)} kind={e.get('kind') or 'none'} "
        f"ops={e.get('ops', 0)} at={e.get('ts') or '-'} "
        f"writing={ws.get('writing', False)} queued={ws.get('queued', 0)} "
        f"last={ws.get('last') or '-'}"
    )


@mcp.tool()
def wait_for_button(since: int = 0, timeout_secs: int = 600) -> str:
    """Block until Alex clicks Approve or Decline in the GUI after `since`.
    This is the normal continuation path; spoken yes is not approval."""
    timeout_secs = max(1, min(int(timeout_secs or 600), 3600))
    r = _post("/mcp/wait_for_button", {"since": since, "timeout": timeout_secs},
              timeout=timeout_secs + 5)
    e = r.get("event", {})
    ws = r.get("write_status", {})
    if r.get("timeout"):
        return (
            f"timeout waiting for button after seq={since}; "
            f"current seq={e.get('seq', 0)} kind={e.get('kind') or 'none'}"
        )
    return (
        f"button {e.get('kind') or 'event'} seq={e.get('seq', 0)} "
        f"ops={e.get('ops', 0)} at={e.get('ts') or '-'} "
        f"writing={ws.get('writing', False)} queued={ws.get('queued', 0)} "
        f"last={ws.get('last') or '-'}"
    )


@mcp.tool()
def get_mode() -> str:
    """Return the board's speech mode: 'auto' (speak freely) or 'manual'
    (stage speech and wait for Go). Check this before speaking in voice."""
    return _post("/mcp/get_mode", {}).get("mode", "auto")


@mcp.tool()
def stage_speech(text: str) -> str:
    """Manual mode only: park the line you're about to say; the board's Go
    button goes green. Follow with wait_for_go, then actually speak."""
    return _post("/mcp/stage_speech", {"text": text}).get("mode", "auto")


@mcp.tool()
def wait_for_go(since: int = 0, timeout_secs: int = 600) -> str:
    """Block until Alex clicks Go on the board, then speak the staged line."""
    r = _post("/mcp/wait_for_go", {"since": since, "timeout": timeout_secs},
              timeout=timeout_secs + 5)
    return "go" if r.get("ok") and not r.get("timeout") else "timeout"


# --- staging (never hits Trello until commit) -------------------------------

@mcp.tool()
def propose_delete(ids: list[str] | None = None, context: str = "", project: str = "",
                   tag: str = "", search: str = "", hard: bool = False) -> str:
    """Stage deletion of matching cards. Default is ARCHIVE (recoverable in
    Trello). Set hard=True only for an irreversible hard delete."""
    r = _post("/mcp/propose", {"kind": "delete", "hard": hard,
                               "filter": _filter(ids, context, project, tag, search)})
    return r.get("message", "")


@mcp.tool()
def propose_move(to: str, ids: list[str] | None = None, context: str = "",
                 project: str = "", tag: str = "", search: str = "") -> str:
    """Stage moving matching cards to another context column (Trello list)."""
    r = _post("/mcp/propose", {"kind": "move", "to": to,
                               "filter": _filter(ids, context, project, tag, search)})
    return r.get("message", "")


@mcp.tool()
def propose_due(value: str, ids: list[str] | None = None, context: str = "",
                project: str = "", tag: str = "", search: str = "") -> str:
    """Stage a due date (YYYY-MM-DD or 'none' to clear) on matching cards."""
    r = _post("/mcp/propose", {"kind": "due", "value": value,
                               "filter": _filter(ids, context, project, tag, search)})
    return r.get("message", "")


@mcp.tool()
def propose_priority(value: str, ids: list[str] | None = None, context: str = "",
                     project: str = "", tag: str = "", search: str = "") -> str:
    """Stage a priority (H|M|L or 'none') on matching cards."""
    r = _post("/mcp/propose", {"kind": "priority", "value": value,
                               "filter": _filter(ids, context, project, tag, search)})
    return r.get("message", "")


@mcp.tool()
def propose_project(value: str, ids: list[str] | None = None, context: str = "",
                    project: str = "", tag: str = "", search: str = "") -> str:
    """Stage a project (name or 'none' to clear) on matching cards."""
    r = _post("/mcp/propose", {"kind": "project", "value": value,
                               "filter": _filter(ids, context, project, tag, search)})
    return r.get("message", "")


@mcp.tool()
def propose_edit(value: str, ids: list[str] | None = None, context: str = "",
                 project: str = "", tag: str = "", search: str = "") -> str:
    """Stage editing a card's description/title text to `value` (shows as a
    word-level diff in the proposal workspace)."""
    r = _post("/mcp/propose", {"kind": "edit", "value": value,
                               "filter": _filter(ids, context, project, tag, search)})
    return r.get("message", "")


@mcp.tool()
def propose_tag(add: list[str] | None = None, remove: list[str] | None = None,
                ids: list[str] | None = None, context: str = "", project: str = "",
                tag: str = "", search: str = "") -> str:
    """Stage adding/removing tags (Trello labels) on matching cards."""
    r = _post("/mcp/propose", {"kind": "tag", "add": add or [], "remove": remove or [],
                               "filter": _filter(ids, context, project, tag, search)})
    return r.get("message", "")


@mcp.tool()
def propose_add(desc: str, tags: list[str] | None = None, project: str = "",
                due: str = "", priority: str = "") -> str:
    """Stage a new card. The first tag that is a context decides its column
    (else inbox); other tags become labels."""
    r = _post("/mcp/propose", {"kind": "add", "desc": desc, "tags": tags or [],
                               "project": project, "due": due, "priority": priority})
    return r.get("message", "")


@mcp.tool()
def propose_note(text: str) -> str:
    """Set a one-line summary shown on the proposal window."""
    return _post("/mcp/note", {"text": text}).get("message", "")


@mcp.tool()
def propose_obsidian(subject: str, dest: str, snippet: str, ids: list[str] | None = None,
                     context: str = "", project: str = "", tag: str = "", search: str = "") -> str:
    """Stage turning a Trello inbox item (an information piece, not a task) into
    an Obsidian note. Target the source card with ids/filters; give `subject`
    (header) and `dest` (vault path, e.g. 30-Areas/PhD/GRAB-NE.md). For
    card-sourced notes the body is always the card's verbatim text — whatever
    `snippet` you pass is ignored for those, so don't bother paraphrasing;
    Alex wants his original material unaltered, typos and all. `snippet` only
    matters for a cardless info note (omit ids). Shows in the proposal
    workspace's note stager. On approve it appends the section to today's
    staging doc (Alex pastes into the vault) and archives the source card."""
    r = _post("/mcp/propose", {"kind": "obsidian", "subject": subject, "dest": dest,
                               "snippet": snippet,
                               "filter": _filter(ids, context, project, tag, search)})
    return r.get("message", "")


@mcp.tool()
def save_note(title: str, content: str) -> str:
    """Write a processed note to the Obsidian STAGING area (an intermediate .md
    Alex reviews and pastes into his vault himself — never write to the vault
    directly). `content` is markdown; give each chunk a heading marking its vault
    destination, e.g. '## -> 30-Areas/PhD/GRAB-NE.md'. Written directly (not
    staged/approved). Appears in the /notes GUI."""
    return _post("/mcp/save_note", {"title": title, "content": content}).get("message", "")


@mcp.tool()
def save_email_draft(title: str, to: str, body: str) -> str:
    """Append a quick email draft to today's email-drafts markdown file. Use for
    GTD two-minute email actions during reviews. Alex edits/sends from /emails."""
    return _post("/mcp/save_email_draft", {"title": title, "to": to, "body": body}).get("message", "")


# --- day/week plan draft (the /plan GUI page) -------------------------------
# Drafting a time-blocked plan with Alex out loud. Start a draft, add blocks one
# at a time (each shows live on /plan), then wait_for_button for his GUI approval
# (event kind `plan_approve`). Only after that do you write the .md files, using
# plan_result to read exactly what he approved (skipped blocks are dropped).

@mcp.tool()
def plan_start(day_label: str = "", day_date: str = "", week_label: str = "") -> str:
    """Begin a fresh time-blocked plan draft on the /plan GUI page, clearing any
    previous draft. `day_label` is a human date like 'Friday 03 July 2026',
    `day_date` the YYYY-MM-DD, `week_label` a heading for the weekly overview
    (e.g. '2026-W27'). Call this once at the start of a morning/weekly review."""
    return _post("/mcp/plan_start", {"day_label": day_label, "day_date": day_date,
                                     "week_label": week_label}).get("message", "")


@mcp.tool()
def plan_block(activity: str, time: str = "", scope: str = "day", day: str = "",
               date: str = "", source: str = "", card_id: str = "", priority: str = "") -> str:
    """Add one block to the plan draft; it appears live on /plan as you draft.
    `scope` is 'day' (default) or 'week'. `time` is free text like '09:00–11:30'.
    For week blocks set `day` to a weekday ('Mon'..'Sun') and optionally `date`.
    `source` colours the block: fixed/calendar, trello, deep/science, admin,
    email, errand. Set `card_id` when the block comes from a Trello card (shows
    the #id) and `priority` H|M|L to flag it. Draft each item with Alex before
    adding it; never auto-fill the whole day."""
    return _post("/mcp/plan_block", {"activity": activity, "time": time, "scope": scope,
                                     "day": day, "date": date, "source": source,
                                     "card_id": card_id, "priority": priority}).get("message", "")


@mcp.tool()
def plan_show() -> str:
    """Show the current plan draft as text (what /plan is displaying)."""
    return _post("/mcp/plan_show", {}).get("text", "")


@mcp.tool()
def plan_clear() -> str:
    """Discard the current plan draft and its approved snapshot."""
    return _post("/mcp/plan_clear", {}).get("message", "")


@mcp.tool()
def plan_result() -> str:
    """Read the plan Alex approved in the GUI (blocks he skipped are already
    dropped). Call this after wait_for_button returns kind `plan_approve`, then
    write these blocks into the daily/weekly .md files."""
    return _post("/mcp/plan_result", {}).get("text", "")


# --- commit / cancel --------------------------------------------------------

@mcp.tool()
def commit() -> str:
    """Apply all staged changes to Trello, then clear the proposal. The
    human-approved step. Backs up the board first and writes an audit log."""
    r = _post("/mcp/commit", {})
    msg = r.get("message", "")
    if r.get("errors"):
        msg += "\nerrors:\n" + "\n".join(r["errors"])
    return msg


@mcp.tool()
def cancel() -> str:
    """Discard the staged proposal and clear the board highlight."""
    return _post("/mcp/cancel", {}).get("message", "")


if __name__ == "__main__":
    mcp.run()
