#!/usr/bin/env python3
"""
gtd_map.py — the single source of truth for how Alex's GTD taxonomy maps onto
Trello. Shared by trello_server.py (live board + MCP backend) and
trello_bulk_import.py (one-off loader).

Model mapping (see the plan / README):
  - Trello LIST  == context column   (one primary context per card)
  - Trello LABEL == tag / priority / project
  - Trello DUE   == due date
"""

import re

# Contexts, in board column order. Mirrors CLAUDE.md's taxonomy.
CONTEXTS = [
    "inbox", "lab", "analysis", "read", "write", "understanding_phd",
    "admin_phd", "admin_personal", "emails", "social", "connections",
    "errands", "financial", "sports", "low_energy", "hmw", "waiting",
    "tickler", "someday",
]

# Human labels + the exact Trello list name we CREATE for a context when the
# board doesn't already have a matching list (empty-board bootstrap).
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

# The list that holds completed cards ("Done" column). Created if absent.
DONE_CONTEXT = "done"
DONE_LIST_NAME = "✅ Done"

# Canonical active projects (keep in sync with CLAUDE.md). A project with no
# pending card is stalled; the projects view flags it.
ACTIVE_PROJECTS = [
    "grab-ne", "first-year-report", "cholinergic-manuscript",
    "sdt-wagering", "neurips-2026", "k-limbic", "cumpc-secretary",
]

# Lifted from the old trello-import.py: map a Trello list name to a context.
# Case-insensitive prefix match. Anything unmatched falls through to inbox.
_LIST_MAP = {
    "🔬 @lab": "lab", "💻 @analysis": "analysis", "📖 @read": "read",
    "📋 @admin - personal": "admin_personal", "📋 @admin - phd": "admin_phd",
    "understanding -phd": "understanding_phd", "📧 @emails": "emails",
    "✍️ @write": "write", "🍜📞 @social": "social", "connections": "connections",
    "⏳ @waiting": "waiting", "🛒 @errands": "errands",
    "💰 @financial": "financial", "😴 @low_energy": "low_energy",
    "🏃🏻 @sports": "sports", "someday/maybe": "someday",
    "📅 tickler": "tickler", "inbox": "inbox",
    # our own created names also map cleanly back:
    "📥 inbox": "inbox", "🔬 lab": "lab", "📊 analysis": "analysis",
    "📖 read": "read", "✍️ write": "write", "🧠 understanding": "understanding_phd",
    "🎓 admin (phd)": "admin_phd", "🏠 admin (personal)": "admin_personal",
    "📧 emails": "emails", "👋 social": "social", "🤝 connections": "connections",
    "🏃 errands": "errands", "💰 financial": "financial", "🏅 sports": "sports",
    "🔋 low energy": "low_energy", "💡 hmw": "hmw", "⏳ waiting": "waiting",
    "⏰ tickler": "tickler", "🌤 someday": "someday",
}

# Priority labels: the Trello label name we use to carry a priority.
PRIORITY_LABEL = {"H": "priority-high", "M": "priority-med", "L": "priority-low"}
_PRIORITY_FROM_LABEL = {v: k for k, v in PRIORITY_LABEL.items()}
# Also honour looser names on an imported board.
_PRIORITY_ALIASES = {
    "priority": "H", "urgent": "H", "high": "H",
    "medium": "M", "med": "M", "low": "L",
}

PROJECT_LABEL_PREFIX = "project:"


def context_for_list(list_name: str) -> str:
    """Map a Trello list name to a context tag (case-insensitive prefix)."""
    n = (list_name or "").lower().strip()
    if n in _LIST_MAP:
        return _LIST_MAP[n]
    for key, ctx in _LIST_MAP.items():
        if n.startswith(key):
            return ctx
    return "inbox"


def is_done_list(list_name: str) -> bool:
    n = (list_name or "").lower().strip()
    return n.startswith("done") or "✅" in n or n == DONE_LIST_NAME.lower()


def is_inbox_list(list_name: str) -> bool:
    """Whatever the board calls its inbox. Inbox is a concept, not a fixed list
    name, so we detect it: the word 'inbox' anywhere, or the 📥 tray emoji.
    This is how the API decides what counts as 'the inbox' on any board."""
    n = (list_name or "").lower().strip()
    return "inbox" in n or "📥" in n


def parse_labels(label_names: list[str]):
    """Split a card's Trello label names into (tags, priority, project)."""
    tags, priority, project = [], "", ""
    for raw in label_names:
        name = (raw or "").strip()
        low = name.lower()
        if low in _PRIORITY_FROM_LABEL:
            priority = _PRIORITY_FROM_LABEL[low]
        elif low in _PRIORITY_ALIASES:
            priority = _PRIORITY_ALIASES[low]
        elif low.startswith(PROJECT_LABEL_PREFIX):
            project = name[len(PROJECT_LABEL_PREFIX):].strip()
        elif name:
            safe = re.sub(r"[^a-z0-9_]+", "_", low).strip("_")
            if safe:
                tags.append(safe)
    return tags, priority, project


def project_label_name(project: str) -> str:
    return f"{PROJECT_LABEL_PREFIX}{project}"
