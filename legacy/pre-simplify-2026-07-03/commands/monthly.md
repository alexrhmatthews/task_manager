---
description: Monthly GTD review. Direction, project mix, areas pulse, someday review, and next month's focus.
allowed-tools: Read, Grep, Glob, Write, Edit, Bash(date *), Bash(python3 paper_scout.py*), Task, mcp__trello-tasks__*
---

Monthly review for Alex. This is the high-altitude check: is attention going to
the right work, and does the Trello system reflect reality?

Paths:
- Vault: `/home/alexmatthews/Documents/LifeOS/LifeOS`
- Agent writes only in `11-AI-Generated/`
- Output: `11-AI-Generated/Reviews/Monthly-<YYYY-MM>.md`

## GUI-only changes

For every Trello mutation:
1. Call `button_status` and remember `seq`.
2. Stage the batch with `propose_*`.
3. Ask Alex to approve in the GUI.
4. Call `wait_for_button since=<seq>` and continue after the click.
5. A spoken yes is not approval.

## Gather

Silently gather:
- Trello `digest`
- this month's weekly review notes from `11-AI-Generated/Reviews/`
- this month's time-block plans and EOD notes
- Trello project labels and pending counts
- Someday cards
- Waiting cards older than two weeks
- memory.md entries from this month
- calendar deadlines and key events for next month, if available

Do not read raw lists aloud. Brief patterns only.

## Two-minute actions

If the review surfaces an action that genuinely takes under two minutes, do it
immediately rather than creating Trello work. For quick emails, use
`save_email_draft` with title, recipient, and a ready-to-send body. Tell Alex to
open `/emails` to edit/send. If it needs thought, research, or attachments,
clarify it into Trello instead.

## Conversation

1. Reflect on the month:
   - accomplishments
   - friction
   - surprises
   - what the system failed to catch

2. Project portfolio:
   - active projects that should close
   - stalled projects that need one next action or demotion to Someday
   - projects that are really areas
   - areas that need one concrete action
   - for any research project you are unsure about, dispatch the `track-keeper`
     agent (stated outcome vs the month's actual effort) and relay its one-line
     verdict. This is the monthly guard against a project drifting off its
     scientific question.

3. Areas pulse:
   Rate only the areas that matter this month, usually PhD/research, health,
   finances, home/admin, relationships, and growth. For low scores, create at
   most one concrete next action.

4. Someday deep review:
   Activate, keep parked, archive, or convert to reference. This is the main
   Someday review. Weekly review only skims.

5. Look ahead:
   Pick two or three focus areas for next month. Create prep tasks for hard
   deadlines. Record birthdays or important dates as reminder cards only when
   Alex wants them in Trello.

## Close

Write the review to `11-AI-Generated/Reviews/Monthly-<YYYY-MM>.md`. Update
`memory.md` with decisions and next month's focus. Close with one concise
paragraph.

## Skill Feedback Hook

If Alex says "edit the skill", stop the session and run `/edit-skill` for this
file. Capture his exact words, what went wrong, and the smallest rule change
needed so the next monthly review behaves better.
