---
description: Weekly GTD review. Get clear, review Done, check deadlines, audit projects, and set next week's priorities.
allowed-tools: Read, Grep, Glob, Write, Edit, Bash(date *), Bash(python3 trello_server.py --clear-done), Bash(python3 paper_scout.py*), Task, mcp__trello-tasks__*
---

Full weekly review for Alex: a guided conversation, not a report dump. Target
15 to 20 minutes. The Done column is the week's progress record and feeds the
per-project progress check, so review Done before auditing projects.

Paths: vault `/home/alexmatthews/Documents/LifeOS/LifeOS`, weekly plan output
`11-AI-Generated/Time Blocking/<YYYY-Www>.md`, review output
`11-AI-Generated/Reviews/Weekly-<YYYY-Www>.md`.

## Phase 1: Get clear

1. `count context=inbox`, then `digest` for a compact board summary.
2. If the inbox is small, run the `/inbox` normal-mode logic; if large,
   process in overflow style only enough to make the review trustworthy.
3. Sweep this week's EOD and Daily Plan files for carryover that never became
   a Trello card.

## Phase 2: Reflect

1. Brief Alex on the Done column: count, grouped by project or area, what
   mattered scientifically, what got neglected.
2. Ask whether he is ready to clear Done. Only after he confirms, run
   `python3 trello_server.py --clear-done`.

## Phase 3: Get current

Look ahead three weeks. Calendar items are non-negotiable; Trello dates are
hope-tos. Draft decisions and stage them in batches per the approval loop:
- Overdue cards: still real, reschedule, someday, or archive (months-overdue
  defaults to archive unless clearly live).
- Waiting cards older than seven days: follow-up action or a reason to keep
  waiting.
- Tickler cards due soon: one-line heads-up.

## Phase 4: Projects and areas

Walk the Projects column card by card, checking each against the live board
(`show project=<name>`) and Done:

1. Next action: at least one pending card in a context column? If not, the
   project is stalled: define a next action, demote to someday, or close it.
2. Progress: did any card with this label reach Done this week? Zero progress
   gets named plainly; agree a concrete next step or an honest "parked".

Report each project in one spoken line: name, has a next action or not, moved
this week or not. Also flag untagged cards that clearly belong to a project
(stage the tag), projects with too many competing next actions, and any new
finishable outcome that deserves a project.

For any project that made zero progress, sprawled, or that Alex sounds uneasy
about, dispatch `track-keeper` with the stated outcome versus the week's
actual effort and relay its verdict in one line. Do not run it on every
project.

## Phase 5: Plan next week (light)

1. Ask for the top three outcomes.
2. Place calendar commitments, then protect the deep-work blocks that serve
   the top three. Do not time-block every hour of every weekday; the morning
   command plans each day.
3. If the week is overloaded, say so and offer a trim.
4. Write the time-block file with must-dos and the protected blocks.

## Close

Write the weekly summary to `11-AI-Generated/Reviews/Weekly-<YYYY-Www>.md`.
Update `memory.md` with the date, decisions, and next week's priorities.
