#!/usr/bin/env python3
"""
morning_brief.py — the scripted half of /morning.

Gathers everything the morning review needs that a shell/script can reach
deterministically, so voice-mode Claude does almost no tool calls before it
starts talking:

  - Trello cards due today, overdue, and high priority
  - the inbox (new, unfiled cards) as a list
  - yesterday's EOD note, to carry over

It does NOT touch Google Calendar: the only calendar path here is Claude's
Google Calendar MCP, which a script can't call. /morning makes that one call
itself and drops it into the "Calendar" slot below.

Source of truth is the running task server's read-only board API
(http://127.0.0.1:8787/api/board). If the server is down we fall back to a
direct read via TrelloClient. Either way this is reads only; it never mutates.

Writes the brief to morning-brief.md (next to this file) and prints it to
stdout so /morning can just `cat` it.
"""

import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
BRIEF_FILE = HERE / "morning-brief.md"

VAULT = Path("/home/alexmatthews/Documents/LifeOS/LifeOS")
EOD_DIR = VAULT / "11-AI-Generated" / "EOD"

BOARD_URL = "http://127.0.0.1:8787/api/board"


# --- data source ------------------------------------------------------------

def load_board() -> dict:
    """Board payload (pending/done/inbox), from the live server if it's up,
    otherwise straight from Trello via the read client."""
    try:
        with urlopen(BOARD_URL, timeout=5) as r:
            return json.loads(r.read().decode())
    except Exception:
        pass
    # fallback: build the same shape ourselves from Trello reads
    sys.stderr.write("morning_brief: server not up, reading Trello directly\n")
    from trello_client import TrelloClient
    import gtd_map as G

    client = TrelloClient()
    lists = client.get_lists()
    labels = client.get_labels()
    cards = client.get_cards()
    labels_by_id = {l["id"]: (l.get("name") or "") for l in labels}
    list_ctx, done_id = {}, None
    for l in lists:
        if G.is_done_list(l["name"]):
            list_ctx[l["id"]] = "done"
            done_id = l["id"]
        else:
            list_ctx[l["id"]] = l["name"]
    inbox_name = next(
        (l["name"] for l in lists
         if not G.is_done_list(l["name"]) and G.is_inbox_list(l["name"])),
        None,
    )

    def shape(c):
        names = [(l.get("name") or "") for l in c.get("labels", []) if l.get("name")]
        if not names:
            names = [labels_by_id.get(i, "") for i in c.get("idLabels", [])]
        tags, priority, project = G.parse_labels([n for n in names if n])
        due = c.get("due") or ""
        due8 = due[:10].replace("-", "") if due else ""
        ctx = list_ctx.get(c.get("idList"), "")
        return {
            "id": c.get("idShort", ""),
            "context": ctx,
            "description": c.get("name", ""),
            "due": f"{due8}T000000Z" if due8 else "",
            "priority": priority,
            "project": project,
        }

    pending = [shape(c) for c in cards if c.get("idList") != done_id]
    inbox_cards = [c for c in pending if c["context"] == inbox_name] if inbox_name else []
    return {"pending": pending, "inbox": {"list": inbox_name, "cards": inbox_cards}}


# --- helpers ----------------------------------------------------------------

def due8(card: dict) -> str:
    """The YYYYMMDD day part of a card's due, or '' if none."""
    d = card.get("due") or ""
    return d[:8] if len(d) >= 8 and d[:8].isdigit() else ""


def human_due(d8: str) -> str:
    try:
        return datetime.strptime(d8, "%Y%m%d").strftime("%a %d %b")
    except ValueError:
        return d8


def tags_note(card: dict) -> str:
    bits = []
    if card.get("project"):
        bits.append(f"project:{card['project']}")
    if card.get("priority"):
        bits.append(card["priority"])
    return f"  ({', '.join(bits)})" if bits else ""


def line(card: dict, with_due=False) -> str:
    ctx = card.get("context") or "?"
    s = f"- [{ctx}] {card.get('description', '').strip()}{tags_note(card)}"
    if with_due:
        d = due8(card)
        if d:
            s += f"  — due {human_due(d)}"
    return s


def section(title: str, cards: list) -> str:
    if not cards:
        return f"## {title}\n(none)\n"
    body = "\n".join(line(c, with_due=(title.lower().startswith("overdue"))) for c in cards)
    return f"## {title} ({len(cards)})\n{body}\n"


# --- carryover from yesterday's EOD note ------------------------------------

def carryover(today: date) -> str:
    y = today - timedelta(days=1)
    f = EOD_DIR / f"{y.strftime('%d-%m-%Y')}.md"
    if not f.exists():
        return f"## Carryover from yesterday's EOD ({y.strftime('%d-%m-%Y')})\n(no EOD note found)\n"
    text = f.read_text().strip()
    if not text:
        return f"## Carryover from yesterday's EOD ({y.strftime('%d-%m-%Y')})\n(EOD note is empty)\n"
    return f"## Carryover from yesterday's EOD ({y.strftime('%d-%m-%Y')})\n{text}\n"


# --- build ------------------------------------------------------------------

def main() -> int:
    today = date.today()
    today8 = today.strftime("%Y%m%d")

    board = load_board()
    pending = board.get("pending", [])
    inbox_cards = (board.get("inbox") or {}).get("cards", [])
    inbox_ids = {c.get("id") for c in inbox_cards}

    def sort_key(c):
        return (due8(c) or "99999999", c.get("context") or "")

    due_today = sorted((c for c in pending if due8(c) == today8), key=sort_key)
    overdue = sorted((c for c in pending if due8(c) and due8(c) < today8), key=sort_key)
    dt_ids = {c.get("id") for c in due_today}
    od_ids = {c.get("id") for c in overdue}
    # high priority worth surfacing = H and not already shown as due-today/overdue
    high = sorted(
        (c for c in pending
         if c.get("priority") == "H" and c.get("id") not in dt_ids | od_ids),
        key=sort_key,
    )
    # inbox = new / unfiled, excluding anything already surfaced above
    inbox = [c for c in inbox_cards if c.get("id") not in dt_ids | od_ids]

    numbers = (f"Due today {len(due_today)} · Overdue {len(overdue)} · "
               f"High priority {len(high)} · Inbox {len(inbox)}")

    parts = [
        f"# Morning brief — {today.strftime('%A %d %B %Y')}",
        "",
        "## Numbers",
        numbers,
        "",
        section("Due today", due_today),
        section("Overdue", overdue),
        section("High priority (not already above)", high),
        section("Inbox / new & unfiled", inbox),
        carryover(today),
        "## Calendar",
        "(Claude fills this: one Google Calendar MCP call for today's events.)",
        "",
    ]
    out = "\n".join(parts).rstrip() + "\n"
    BRIEF_FILE.write_text(out)
    sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
