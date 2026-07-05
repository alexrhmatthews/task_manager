---
description: Weekly GTD review. Get clear, review Done, check deadlines, audit projects, and time-block next week.
allowed-tools: Read, Grep, Glob, Write, Edit, Bash(date *), Bash(python3 trello_server.py --clear-done), Bash(python3 paper_scout.py*), Task, mcp__trello-tasks__*
---

Full weekly review for Alex. This is a guided conversation, not a report dump.
Use the main model for judgement. Use fast subagents only for mechanical reading
when available. Target 15 to 25 minutes.

Assume voice mode: speak in short turns, one question at a time, summarise
instead of reading cards or lists. See CLAUDE.md "Voice Mode". The Done column is
the week's progress record; it feeds the per-project progress check in Phase 4,
so review Done before auditing projects.

Paths:
- Vault: `/home/alexmatthews/Documents/LifeOS/LifeOS`
- Agent writes only in `11-AI-Generated/`
- Weekly plan output: `11-AI-Generated/Time Blocking/<YYYY-Www>.md`

## GUI-only changes

For every Trello mutation:
1. Call `button_status` and remember `seq`.
2. Stage the batch with `propose_*`.
3. Ask Alex to approve in the GUI.
4. Call `wait_for_button since=<seq>` and continue after the click.
5. If declined, ask what was wrong and restage smaller. Spoken yes is not a
   commit path.

## Phase 1: Get clear

1. Check `count context=inbox`.
2. Call `digest` for a compact board summary.
3. If inbox is small, run the `/inbox` logic.
4. If inbox is large or Alex sounds blocked, recommend `/inbox-overflow` and
   process only enough to make the review trustworthy.
5. Sweep recent AI-generated EOD and Daily Plans for carryover that was not
   converted into a Trello card.

## Phase 2: Reflect

1. Brief Alex on the Done column:
   - count
   - grouped by project or area
   - what mattered scientifically
   - what got neglected
2. Ask whether he is ready to clear Done.
3. Only after he confirms, run `python3 trello_server.py --clear-done`.

## Phase 3: Get current

Look ahead three weeks.
- Calendar items are non-negotiable.
- Trello due dates are hope-tos unless the card text says otherwise.
- Overdue cards need a decision: still real, reschedule, someday, or archive.
- Waiting cards older than seven days need a follow-up action or a reason to
  keep waiting.
- Tickler cards due soon need a one-line heads-up.

Stage reschedules and follow-ups in small batches and wait for the button.

## Two-minute actions

During the review, do not create new Trello work for actions that genuinely take
under two minutes. Do them immediately. Quick emails count:
- Draft the email with `save_email_draft`.
- Use a clear title, the recipient in `to`, and a ready-to-send body.
- Tell Alex the draft is in `/emails` for review/sending.
- If the email needs thought, research, attachments, or a longer reply, it is
  not a two-minute action. Clarify it into Trello instead.

## Phase 4: Projects and areas

Use proper GTD distinctions:
- Project: finishable outcome requiring more than one step. It should have a
  `project:<name>` label and at least one next action.
- Area: ongoing responsibility with no finish line. Do not create fake projects
  for health, finances, relationships, lab upkeep, or general admin.
- Reference: non-actionable information belongs in Obsidian staging, not Trello.

Walk the Projects column card by card. For each active project, check two things
against the live board using `show project=<name>` and the Done column:

1. Next action: does it have at least one pending card in a context column? If
   not, the project is stalled. Define a next action with Alex, or demote it to
   someday, or close it.
2. Progress this week: did any card tagged with this project reach Done this
   week? If a project made zero progress, name it plainly and ask Alex why, then
   agree either a concrete next step or an honest "parked this week".

Report each project in one spoken line: name, has-a-next-action yes or no, moved
this week yes or no. Do not read out the cards; summarise.

Also flag:
- project with too many competing next actions: pick the real next visible one.
- untagged cards that clearly belong to a project: offer to tag them.
- new outcome discovered this week: propose a project label plus a Projects-
  column card only if it is truly finishable.

Ask Alex to choose up to three priority projects for a deeper review.

### Scientific drift check

For any project that made zero progress, sprawled, or that Alex sounds uneasy
about, dispatch the `track-keeper` agent with the project's stated outcome and
what he actually did this week. Relay its verdict in one spoken line (on track /
drifting / off track and the one correction). This is the guardrail against
polishing side quests instead of moving the science. Do not run it on every
project — only where drift is plausible.

## Phase 5: Plan next week

1. Ask for the top three outcomes.
2. Put calendar commitments first.
3. Add deep work before admin where possible.
4. Batch context work.
5. If the week is overloaded, say so and offer a trim.
6. Write `11-AI-Generated/Time Blocking/<YYYY-Www>.md` with must-dos and one
   `| Time | Block |` table per weekday.

## Close

Write a concise weekly summary to
`11-AI-Generated/Reviews/Weekly-<YYYY-Www>.md`. Update `memory.md` with the
date, decisions, and next week's priorities.

## Skill Feedback Hook

If Alex says "edit the skill", stop the session and run `/edit-skill` for this
file. Capture his exact words, what went wrong, and the smallest rule change
needed so the next weekly review behaves better.
