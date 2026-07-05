#!/usr/bin/env python3
"""PreToolUse guard: block Write/Edit/NotebookEdit into the Obsidian vault
anywhere outside 11-AI-Generated/. The vault stays human-edited; the agent
reads anywhere but writes only in its own folder. Exit 2 = block."""
import json
import os
import sys

VAULT = "/home/alexmatthews/Documents/LifeOS/LifeOS"
ALLOWED = os.path.join(VAULT, "11-AI-Generated")

try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(0)

tool_input = data.get("tool_input", {}) or {}
path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
if not path:
    sys.exit(0)

p = os.path.realpath(path)
if p.startswith(VAULT + os.sep) and not (
    p == ALLOWED or p.startswith(ALLOWED + os.sep)
):
    print(
        "Blocked: the Obsidian vault is human-edited. Agent writes are only "
        "allowed inside 11-AI-Generated/. Stage vault content there (or via "
        "propose_obsidian) instead of editing " + p,
        file=sys.stderr,
    )
    sys.exit(2)

sys.exit(0)
