#!/usr/bin/env python3
"""
trello_bulk_import.py — standalone one-off loader (NOT part of the MCP).

Reads a big Trello JSON export and re-creates it on a target Trello board:
maps each source list to a GTD context (via gtd_map), ensures the matching
context list exists, ensures labels exist, and creates the cards (name, desc,
due, labels). All writes go through trello_client, so it obeys the single
rate-limit queue.

Safety: it REFUSES to run without an explicit --board <id>, so it can never be
aimed at the wrong board by accident. Use --dry-run first.

Usage:
    python3 trello_bulk_import.py export.json --board <BOARD_ID> --dry-run
    python3 trello_bulk_import.py export.json --board <BOARD_ID>

API key + token come from config.json (same as the rest of the system).
"""

import argparse
import json
import sys
from pathlib import Path

import gtd_map as G
from trello_client import TrelloClient, TrelloError, load_config


def parse_due(due):
    return due if due else None  # Trello accepts the ISO string back directly


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("export", help="Trello JSON export file")
    ap.add_argument("--board", help="target board id (REQUIRED to actually write)")
    ap.add_argument("--dry-run", action="store_true", help="print, don't write")
    args = ap.parse_args()

    path = Path(args.export)
    if not path.exists():
        print(f"File not found: {path}")
        sys.exit(1)
    board = json.loads(path.read_text())

    # Mirror the source board faithfully: recreate its lists by name, in order,
    # and place each card in the same-named list. No taxonomy remapping.
    src_lists = [l for l in board.get("lists", []) if not l.get("closed")]
    order = [l["name"] for l in src_lists]
    name_by_id = {l["id"]: l["name"] for l in src_lists}
    cards = [c for c in board.get("cards", []) if not c.get("closed")
             and c.get("idList") in name_by_id]

    by_list: dict[str, list] = {}
    for c in cards:
        by_list.setdefault(name_by_id[c["idList"]], []).append(c)

    label_names = sorted({(l.get("name") or "").strip()
                          for c in cards for l in c.get("labels", []) if l.get("name")})

    print(f"Source board: {board.get('name','?')}")
    print(f"Lists to mirror: {len(order)}")
    for name in order:
        print(f"  {name[:34]:34} {len(by_list.get(name, []))}")
    print(f"Cards to import: {len(cards)}")
    print(f"Labels to ensure: {len(label_names)}")

    if args.dry_run:
        print("\n(dry run — nothing written)")
        return

    if not args.board:
        print("\nRefusing to write without --board <id>. Re-run with --board, "
              "or use --dry-run to preview.")
        sys.exit(2)

    cfg = load_config()
    cfg["board_id"] = args.board
    client = TrelloClient(cfg)

    # ensure every source list exists on the target (by name, in order)
    list_id = {}
    existing = {l["name"].lower(): l["id"] for l in client.get_lists()}
    for name in order:
        list_id[name] = existing.get(name.lower()) or client.create_list(name)["id"]
    label_id = {}
    for name in label_names:
        label_id[name.lower()] = client.ensure_label(name)["id"]

    made = 0
    for name in order:
        for c in by_list.get(name, []):
            lbls = [(l.get("name") or "").strip() for l in c.get("labels", []) if l.get("name")]
            lids = [label_id[n.lower()] for n in lbls if n.lower() in label_id]
            client.create_card(list_id[name], c.get("name", "").strip(),
                               desc=(c.get("desc") or "").strip(),
                               due=parse_due(c.get("due")), label_ids=lids)
            made += 1
    print(f"Imported {made} card(s) onto board {client.board_id}.")


if __name__ == "__main__":
    try:
        main()
    except TrelloError as e:
        print(f"Trello error: {e}")
        sys.exit(1)
