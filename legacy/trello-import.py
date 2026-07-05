#!/usr/bin/env python3
"""
trello-import.py

Reads a Trello JSON export and generates Taskwarrior `task add` commands.
Outputs a shell script you can review before running.

Usage:
    python3 trello-import.py my-board.json
    python3 trello-import.py my-board.json --dry-run     # just print, don't write file
    python3 trello-import.py my-board.json --execute      # import directly (brave)

The LIST_MAP below maps your Trello list names to Taskwarrior tags.
Edit it to match your board before running.
"""

import json
import re
import sys
import subprocess
import shlex
from datetime import datetime
from pathlib import Path

# ============================================================
# EDIT THIS: Map your Trello list names to Taskwarrior tags/attributes.
#
# Format: "Trello List Name": {"tags": [...], "wait": "date-or-None"}
#
# The script does case-insensitive prefix matching, so
# "Someday" matches "Someday/Maybe", "Someday items", etc.
# ============================================================

LIST_MAP = {
    # Exact names from Alex's "GTD" Trello board (8oydQL27 - gtd.json)

    "🔬 @lab":                {"tags": ["lab"]},
    "💻 @analysis":           {"tags": ["analysis"]},
    "📖 @read":               {"tags": ["read"]},
    "📋 @admin - personal":   {"tags": ["admin_personal"]},
    "📋 @admin - phd":        {"tags": ["admin_phd"]},
    "understanding -phd":     {"tags": ["understanding_phd"]},
    "📧 @emails":             {"tags": ["emails"]},
    "✍️ @write":              {"tags": ["write"]},
    "🍜📞 @social":            {"tags": ["social"]},
    "connections":            {"tags": ["connections"]},
    "⏳ @waiting":            {"tags": ["waiting"]},
    "🛒 @errands":            {"tags": ["errands"]},
    "💰 @financial":          {"tags": ["financial"]},
    "😴 @low_energy":         {"tags": ["low_energy"]},
    "🏃🏻 @sports":            {"tags": ["sports"]},

    "someday/maybe":          {"tags": ["someday"]},

    # Tickler (uses Taskwarrior's wait: attribute to hide until date)
    "📅 tickler - next week":  {"tags": ["tickler"], "wait": "monday"},
    "📅 tickler - this month": {"tags": ["tickler"], "wait": "eom"},
    "📅 tickler - future":     {"tags": ["tickler"], "wait": "eoy"},

    "done":                   {"status": "completed"},
    "inbox\\":                {"tags": ["inbox"]},

    # Ambiguous lists: no clean taxonomy match, left unmapped on purpose
    # so they fall through to +inbox for Alex to triage by hand:
    #   "Projects", "🏡 @Home", "to take", "📋 @Admin"
}

# ============================================================
# EDIT THIS: Map Trello labels to Taskwarrior tags or priority.
# ============================================================

LABEL_MAP = {
    "priority":  {"priority": "H"},
    "urgent":    {"priority": "H"},
    "high":      {"priority": "H"},
    "medium":    {"priority": "M"},
    "low":       {"priority": "L"},
    "phd":       {"tags": ["phd"]},
    "pentathlon": {"tags": ["pentathlon"]},
    "personal":  {"tags": ["personal"]},
    "admin":     {"tags": ["admin"]},
}


def match_list(list_name: str) -> dict:
    """Match a Trello list name to our mapping (case-insensitive prefix)."""
    name_lower = list_name.lower().strip()
    # Exact match first
    if name_lower in LIST_MAP:
        return LIST_MAP[name_lower]
    # Prefix match
    for key, val in LIST_MAP.items():
        if name_lower.startswith(key):
            return val
    # No match: dump to inbox
    return {"tags": ["inbox"], "_unmatched": True}


def match_labels(labels: list) -> dict:
    """Extract tags and priority from Trello labels."""
    result = {"tags": [], "priority": None}
    for label in labels:
        name = (label.get("name") or "").lower().strip()
        if name in LABEL_MAP:
            mapping = LABEL_MAP[name]
            result["tags"].extend(mapping.get("tags", []))
            if mapping.get("priority"):
                result["priority"] = mapping["priority"]
        elif name:
            # Unknown label becomes a tag. Taskwarrior tags may only
            # contain alphanumerics, '-' and '_', so strip everything
            # else (e.g. "P: Noradrenaline" -> "p-noradrenaline").
            safe = re.sub(r"[^a-z0-9_]+", "-", name).strip("-")
            if safe:
                result["tags"].append(safe)
    return result


def parse_due(due_str: str) -> str | None:
    """Convert Trello due date to Taskwarrior format."""
    if not due_str:
        return None
    try:
        dt = datetime.fromisoformat(due_str.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d")
    except (ValueError, TypeError):
        return None


def card_to_task_cmd(card: dict, list_map_result: dict,
                     label_result: dict) -> str | None:
    """Convert a single Trello card to a `task add` command string."""

    if list_map_result.get("skip"):
        return None
    if list_map_result.get("status") == "completed":
        return None  # Skip already-done cards
    if card.get("closed"):
        return None  # Archived cards

    desc = card.get("name", "").strip()
    if not desc:
        return None

    # Escape description for shell
    desc_escaped = shlex.quote(desc)

    parts = [f"task add {desc_escaped}"]

    # Tags from list mapping
    all_tags = list(list_map_result.get("tags", []))
    # Tags from labels
    all_tags.extend(label_result.get("tags", []))
    # Deduplicate
    all_tags = list(dict.fromkeys(all_tags))

    for tag in all_tags:
        parts.append(f"+{tag}")

    # Priority from labels
    if label_result.get("priority"):
        parts.append(f"priority:{label_result['priority']}")

    # Due date
    due = parse_due(card.get("due"))
    if due:
        parts.append(f"due:{due}")

    # Wait date (tickler)
    if list_map_result.get("wait"):
        parts.append(f"wait:{list_map_result['wait']}")

    # Card description as annotation (first 200 chars if present)
    card_desc = (card.get("desc") or "").strip()
    if card_desc:
        annotation = card_desc[:200].replace("\n", " ").replace("'", "'\\''")
        parts.append(f"&& task +LATEST annotate '{annotation}'")

    return " ".join(parts)


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 trello-import.py <trello-export.json> [--dry-run|--execute]")
        print()
        print("Export your Trello board: Board menu > Print & Export > Export as JSON")
        sys.exit(1)

    json_path = Path(sys.argv[1])
    dry_run = "--dry-run" in sys.argv
    execute = "--execute" in sys.argv

    if not json_path.exists():
        print(f"File not found: {json_path}")
        sys.exit(1)

    with open(json_path, "r", encoding="utf-8") as f:
        board = json.load(f)

    board_name = board.get("name", "Unknown Board")
    lists = {lst["id"]: lst["name"] for lst in board.get("lists", [])}
    cards = board.get("cards", [])

    print(f"Board: {board_name}")
    print(f"Lists found: {len(lists)}")
    print(f"Cards found: {len(cards)}")
    print()

    # Show list mapping
    unmatched = []
    print("List mapping:")
    for list_id, list_name in lists.items():
        mapping = match_list(list_name)
        status = "SKIP" if mapping.get("skip") else \
                 "DONE (skipped)" if mapping.get("status") == "completed" else \
                 f"tags: {mapping.get('tags', [])}" + \
                 (f", wait: {mapping['wait']}" if mapping.get('wait') else "")
        marker = " ⚠ UNMATCHED (will go to inbox)" if mapping.get("_unmatched") else ""
        print(f"  {list_name:30s} -> {status}{marker}")
        if mapping.get("_unmatched"):
            unmatched.append(list_name)
    print()

    if unmatched:
        print(f"⚠  {len(unmatched)} list(s) didn't match any mapping and will be imported as +inbox.")
        print(f"   Edit LIST_MAP in this script to add mappings for: {unmatched}")
        print()

    # Generate commands
    commands = []
    skipped = 0
    for card in cards:
        list_name = lists.get(card.get("idList"), "Unknown")
        list_mapping = match_list(list_name)
        label_result = match_labels(card.get("labels", []))
        cmd = card_to_task_cmd(card, list_mapping, label_result)
        if cmd:
            commands.append((list_name, card["name"], cmd))
        else:
            skipped += 1

    print(f"Tasks to import: {len(commands)}")
    print(f"Skipped (archived/done/empty): {skipped}")
    print()

    if dry_run:
        print("=== DRY RUN: Commands that would be generated ===")
        for list_name, card_name, cmd in commands:
            print(f"# [{list_name}] {card_name}")
            print(cmd)
            print()
        return

    # Write import script
    output_path = json_path.with_name("import-tasks.sh")
    with open(output_path, "w") as f:
        f.write("#!/bin/bash\n")
        f.write(f"# Taskwarrior import from Trello board: {board_name}\n")
        f.write(f"# Generated: {datetime.now().isoformat()}\n")
        f.write(f"# Tasks: {len(commands)}\n")
        f.write("#\n")
        f.write("# Review this file, then run: bash import-tasks.sh\n")
        f.write("# To undo: each task gets an ID, use `task <id> delete`\n")
        f.write("\nset -e\n\n")

        for list_name, card_name, cmd in commands:
            f.write(f"# [{list_name}] {card_name}\n")
            f.write(f"{cmd}\n\n")

        f.write(f'echo "Done. Imported {len(commands)} tasks."\n')
        f.write('echo "Run `task inbox` to see inbox items."\n')
        f.write('echo "Run `task next` to see prioritised tasks."\n')

    output_path.chmod(0o755)
    print(f"Import script written to: {output_path}")
    print(f"Review it, then run: bash {output_path}")

    if execute:
        print()
        print("=== EXECUTING IMPORT ===")
        for list_name, card_name, cmd in commands:
            print(f"  [{list_name}] {card_name}")
            # Only run the task add part (not annotations for safety)
            subprocess.run(cmd.split("&&")[0], shell=True, check=True)
        print(f"Imported {len(commands)} tasks.")


if __name__ == "__main__":
    main()
