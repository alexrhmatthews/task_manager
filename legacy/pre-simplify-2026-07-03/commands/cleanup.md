---
description: Trello task hygiene cleanup. Find stale, orphaned, duplicate, overdue, and misfiled cards.
allowed-tools: Read, Grep, Glob, mcp__trello-tasks__*
---

Run a practical Trello cleanup session. This is for system hygiene, not a full
weekly review. Be calm and incremental: make the board a bit more trustworthy.

## GUI-only changes

Every mutation is staged and then approved only in the GUI:
1. Call `button_status` and remember `seq`.
2. Stage with `propose_*`.
3. Ask Alex to approve in the GUI.
4. Call `wait_for_button since=<seq>`.
5. Spoken yes is not approval.

## Inspect

Use `digest`, `show`, and `count` through the Trello MCP. Do not call Trello
directly. Collect a consolidated briefing before staging changes.

Look for:
- overdue or suspicious due dates
- duplicate or near-duplicate card titles
- inbox cards that should have been clarified
- cards with no project that look like part of a real active outcome
- projects with no visible next action
- Someday cards that are no longer interesting
- Waiting cards with no named person/system or no follow-up date
- cards sitting in the wrong context list

## GTD decisions

- Archive only after Alex has seen the exact cards.
- If an action genuinely takes under two minutes, do it immediately instead of
  creating more Trello work.
- Quick emails count as two-minute actions when they are simple. Draft them with
  `save_email_draft` and tell Alex to open `/emails` to edit/send.
- Project labels are for finishable outcomes, not ongoing areas.
- Standalone tasks are fine. Do not force errands, admin, or maintenance into
  projects unless there is a real outcome.
- Use Someday for not-now commitments, not as a dumping ground for unclear
  actions.
- For Waiting, the card title should make the blocker obvious.

## Present

Open with one sentence: "I found X things worth cleaning up across Y groups."
Then walk group by group. For each group, offer one concrete batch proposal or
skip it.

## Close

Summarise how many cards were archived, moved, re-dated, assigned to projects,
or left deliberately unchanged. Update `memory.md` only if a project was
created, retired, or renamed.

## Skill Feedback Hook

If Alex says "edit the skill", stop the session and run `/edit-skill` for this
file. Capture his exact words, what went wrong, and the smallest rule change
needed so the next cleanup behaves better.
