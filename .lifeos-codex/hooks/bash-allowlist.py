#!/usr/bin/env python3
"""PreToolUse hook for LifeOS Codex voice sessions.

The goal is to keep voice-review Codex sessions on a narrow command surface:
read-only inspection, the scripted brief helpers, paper radar, and the weekly
Done clear command after the assistant has asked Alex.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path


REPO = Path("/home/alexmatthews/Documents/LifeOS/Task_manager").resolve()
VAULT = Path("/home/alexmatthews/Documents/LifeOS/LifeOS").resolve()

READ_COMMANDS = {"pwd", "ls", "rg", "sed", "cat", "head", "tail", "wc", "find"}
SHELL_META = re.compile(r"[\n;&|<>`$]")


def block(reason: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }))


def path_ok(value: str) -> bool:
    if value.startswith("-"):
        return True
    try:
        p = Path(value)
        if not p.is_absolute():
            p = (REPO / p).resolve()
        else:
            p = p.resolve()
    except OSError:
        return False
    return p == REPO or p == VAULT or REPO in p.parents or VAULT in p.parents


def basename(token: str) -> str:
    return os.path.basename(token)


def script_name(token: str) -> str:
    return os.path.basename(token)


def localhost_curl(tokens: list[str]) -> bool:
    urls = [t for t in tokens[1:] if t.startswith("http://") or t.startswith("https://")]
    if not urls:
        return False
    return all(
        u.startswith("http://127.0.0.1:")
        or u.startswith("http://localhost:")
        or u.startswith("https://127.0.0.1:")
        or u.startswith("https://localhost:")
        for u in urls
    )


def allowed(tokens: list[str]) -> bool:
    if not tokens:
        return True

    exe = basename(tokens[0])

    if exe == "date":
        return True

    if exe in READ_COMMANDS:
        return all(path_ok(t) for t in tokens[1:] if not t.startswith("-") and "/" in t)

    if exe == "curl":
        return localhost_curl(tokens)

    if exe in {"bash", "sh"}:
        return len(tokens) == 2 and script_name(tokens[1]) == "start-voice.sh"

    if exe == "start-voice.sh":
        return len(tokens) == 1

    if exe != "python3":
        return False

    if len(tokens) >= 2 and script_name(tokens[1]) in {"morning_brief.py", "paper_scout.py"}:
        return True

    if len(tokens) >= 4 and tokens[1:3] == ["-m", "py_compile"]:
        return all(path_ok(t) and t.endswith(".py") for t in tokens[3:])

    if tokens[1:] == ["trello_server.py", "--clear-done"]:
        return True

    return False


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0

    tool_name = event.get("tool_name")
    if tool_name != "Bash":
        return 0

    command = (event.get("tool_input") or {}).get("command", "")
    if not command:
        return 0

    if SHELL_META.search(command):
        block("Blocked by LifeOS voice policy: shell control operators are not allowed in voice-review sessions.")
        return 0

    try:
        tokens = shlex.split(command)
    except ValueError as exc:
        block(f"Blocked by LifeOS voice policy: could not parse command ({exc}).")
        return 0

    if allowed(tokens):
        return 0

    block("Blocked by LifeOS voice policy: this Codex voice session only allows review helper commands and safe reads.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
