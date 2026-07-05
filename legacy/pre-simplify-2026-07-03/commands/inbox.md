---
description: Daily Trello inbox filer. Clarify cards into contexts, projects, dates, waiting, tickler, someday, or Obsidian staging.
model: haiku
allowed-tools: Read, Grep, Glob, mcp__trello-tasks__*
---

Daily inbox processing for Alex. This is the normal lightweight filer. If the
inbox is large or emotionally blocked, switch to `/inbox-overflow`.

Assume voice mode: short spoken replies, one question at a time, no read-out
lists. See CLAUDE.md "Voice Mode". Do the thinking silently, speak the decision.

## GUI-only changes

For every batch:
1. Call `button_status` and remember `seq`.
2. Stage the batch with `propose_*`.
3. Ask Alex to approve in the GUI.
4. Call `wait_for_button since=<seq>` and continue immediately after the click.
5. A spoken "yes" is not approval. Do not call `commit` in the normal flow.

## GTD clarification rules

For each inbox card, decide one outcome:
- Action: rewrite to a clear verb-first next action if needed, move to one
  primary context list, add project label if it belongs to an active outcome.

Project check (light GTD coaching, ask do not act): if a card looks like project
work but has no `project:` label, ask before tagging. Strong signals: coding or
analysis for a study, reading or annotating a specific paper, meeting a named
colleague, or one step of a finishable outcome. Say one line, for example "this
looks like grab-ne work, tag it to that project? or a new project?" Stage
`propose_project` only after Alex agrees. If it is a real one-off, leave it
untagged. If Alex names a new multi-step outcome, offer to create the project (a
`project:<name>` label plus a Projects-column card) with one next action.
- Project: if it is a multi-step outcome, define the next action now. The card
  should not remain as a vague project title.
- Waiting: move to Waiting, make the card say who/what is blocking it, and add
  a follow-up due date if useful.
- Tickler: move to Tickler and set the future date when it should matter.
- Someday: move to Someday only if it is genuinely not active now.
- Reference/info: stage `propose_obsidian` using `obsidian-vault-map.md`.
- Junk/done/duplicate: stage archive, but only after Alex has seen it.

Dates are hope-tos unless the calendar or card text makes them hard. Ask for a
date if the card reads urgent and no date is obvious. Do not invent deadlines.

Two-minute rule: if an inbox action genuinely takes under two minutes, do it
immediately rather than filing it as more Trello work. For a simple quick email,
draft it with `save_email_draft` and tell Alex it is in `/emails` to edit/send.
If it needs thought, research, or attachments, it is not a two-minute action.

## Flow

1. `count context=inbox`. If it is above about 15, recommend `/inbox-overflow`.
2. `show context=inbox`.
3. Process obvious items silently into one small staged batch.
4. Ask one question at a time for ambiguous cards.
5. Wait for the button decision after each batch.
6. Finish with the remaining inbox count and one sentence about what changed.

## Skill Feedback Hook

If Alex says "edit the skill", stop the session and run `/edit-skill` for this
file. Capture his exact words, what went wrong, and the smallest rule change
needed so the next inbox pass behaves better.
