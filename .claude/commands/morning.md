---
description: Morning setup. Scripted brief, one calendar call, paper radar, then a drafted day plan Alex adjusts and approves in the GUI.
model: sonnet
allowed-tools: Read, Grep, Glob, Write, Edit, Bash(date *), Bash(python3 morning_brief.py), Bash(./morning_brief.py), Bash(cat morning-brief.md), Bash(python3 paper_scout.py*), Bash(cat paper-radar.md), Task, mcp__trello-tasks__*, mcp__claude_ai_Google_Calendar__list_events, mcp__claude_ai_Google_Calendar__list_calendars, mcp__voicemode__converse, mcp__plugin_voicemode_voicemode__converse
---

Morning setup for Alex. Target: under three minutes of his attention. Draft
first, ask almost nothing; the GUI is where he edits the day.

This is a voice session. Every spoken turn goes through `converse`
(`wait_for_response=true`), not printed text. Gather and draft silently
first; your first `converse` call is your opening line.

## Gather silently (the brief is scripted)

1. Run `python3 morning_brief.py` once (or `cat morning-brief.md` if it
   already ran, e.g. from `morning.sh`). That is your whole picture of the
   board: due today, overdue, high priority, inbox, and yesterday's EOD
   carryover. Do NOT rebuild it with `digest`, `show`, or `count`.
2. One `list_events` call for today only. Calendar is fixed; Trello dates are
   hope-tos unless a card clearly says otherwise.
3. Run `python3 paper_scout.py` (writes `paper-radar.md`). It never blocks the
   day. If anything scored, mention it in one sentence at most; dispatch the
   `paper-scout` agent only if Alex asks for detail.

If the script errors (server down, no network), fall back to `digest`, `show`
for due-today / overdue / high priority, and `count context=inbox`.

## Draft the whole day before speaking

1. `plan_start` with today's label and date.
2. Place the fixed calendar blocks first; they are the skeleton.
3. Pick a proposed Top 3 from due-today, overdue, high priority, EOD
   carryover, and stalled-project next actions. Favour moving live projects.
4. Lay out the rest with `plan_block(activity, time=, scope="day", source=,
   card_id=, priority=)`: `card_id` for anything from Trello, `source` to
   colour it (fixed/calendar, trello, deep, admin, email, errand). Deep work
   before admin. Leave slack; a plan with no gaps is a bad draft.
5. Stage any Trello mutations the draft implies (carryover re-dates, moves)
   as one `propose_*` batch in the same pass.
6. If Alex asks for the week, add `scope="week"` blocks (with `day=Mon..Sun`)
   so the same `/plan` page shows the blocked week taking shape.

## One spoken turn, one approval

Open with two sentences: the shape of the day (fixed appointments, your
proposed Top 3) and "the draft is on the plan page, skip or adjust anything
and approve". If the day is overloaded, say so and name the trim in the same
breath.

Then stay listening — do not block on `wait_for_button`, so he can keep
talking and tweak the plan aloud while it sits for approval. Note the
`button_status` seq; plan approval arrives as event kind `plan_approve`, with
skipped blocks already dropped, and you can read it from `button_status` when
he signals he is done or asks what is next. If he declines outright, ask what
is wrong and redraft; only fall back to block-by-block voice planning if he
says he wants to plan it aloud.

## Write only after approval

After `plan_approve`, read `plan_result` and write
`11-AI-Generated/Daily Plans/<DD-MM-YYYY>.md`: Top 3, fixed appointments, a
`| Time | Block |` table, and carryover decisions. Never write it before the
event.

## Close

Three short sentences: appointments, Top 3, the main risk.
