---
description: Trello task hygiene cleanup. Find stale, orphaned, duplicate, overdue, and misfiled cards.
allowed-tools: Read, Grep, Glob, mcp__trello-tasks__*
---

Practical Trello hygiene session, not a full weekly review. Be calm and
incremental: make the board a bit more trustworthy.

## Inspect

Collect a consolidated briefing with `digest`, `show`, and `count` before
staging anything. Look for:

- overdue or suspicious due dates (months-overdue defaults to archive unless
  clearly still live)
- duplicate or near-duplicate titles
- inbox cards that should have been clarified
- unlabelled cards that clearly belong to an active project
- projects with no visible next action
- Someday cards no longer interesting
- Waiting cards with no named blocker or follow-up date
- cards in the wrong context list

## Decide and stage

- Archive only after Alex has seen the exact cards.
- Apply the two-minute rule and stage-first project tagging from CLAUDE.md.
- Standalone tasks are fine; do not force errands or maintenance into
  projects.
- Someday is for real not-now commitments, not unclear actions.
- Waiting card titles should make the blocker obvious.

Open with one sentence: "I found X things worth cleaning up across Y groups."
Walk group by group, one staged batch proposal per group, per the approval
loop.

## Close

Summarise counts: archived, moved, re-dated, assigned to projects, or left
deliberately unchanged. Update `memory.md` only if a project was created,
retired, or renamed.
