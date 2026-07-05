---
description: Clarify Trello inbox cards. Alias for focused GTD inbox processing.
model: haiku
allowed-tools: Read, Grep, Glob, mcp__trello-tasks__*
---

Clarify Alex's Trello inbox. This is the same operating model as `/inbox`.
Use `/inbox-overflow` instead when the inbox is large, stale, or emotionally
blocked.

Assume voice mode: short spoken replies, one question at a time, no read-out
lists. See CLAUDE.md "Voice Mode".

## Flow

1. `count context=inbox`.
2. If there are more than about 15 items, suggest switching to `/inbox-overflow`.
3. `show context=inbox`.
4. For each card, decide: action, project next action, waiting, tickler,
   someday, reference/info to Obsidian staging, or archive.
   Project check: if it looks like project work (coding/analysis for a study,
   reading a specific paper, meeting a named colleague, one step of a finishable
   outcome) but has no `project:` label, ask before tagging. One line, for
   example "looks like k-limbic, tag it? or new project?" Stage
   `propose_project` only on Alex's yes. Real one-offs stay untagged.
5. Stage a small batch with `propose_*`.
6. Ask Alex to approve in the GUI.
7. Wait with `wait_for_button`.

A spoken yes is not approval. Do not call `commit` in the normal flow.

If a card is a genuine under-two-minute action, do it immediately instead of
turning it into more Trello work. For a quick email, use `save_email_draft` and
tell Alex to open `/emails`.

## Skill Feedback Hook

If Alex says "edit the skill", stop the session and run `/edit-skill` for this
file. Capture his exact words, what went wrong, and the smallest rule change
needed so the next clarification behaves better.
