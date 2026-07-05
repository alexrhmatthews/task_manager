---
description: Morning setup. Build today from a scripted brief (Trello + carryover), one calendar call, a paper radar, then plan the day by voice.
model: haiku
allowed-tools: Read, Grep, Glob, Write, Edit, Bash(date *), Bash(python3 morning_brief.py), Bash(./morning_brief.py), Bash(cat morning-brief.md), Bash(python3 paper_scout.py*), Bash(cat paper-radar.md), Task, mcp__trello-tasks__*, mcp__claude_ai_Google_Calendar__list_events, mcp__claude_ai_Google_Calendar__list_calendars, mcp__voicemode__converse, mcp__plugin_voicemode_voicemode__converse
---

Morning setup for Alex. Keep it under five minutes. Voice mode: short, calm,
one question at a time, no raw task dumps. See CLAUDE.md "Voice Mode": summarise,
never read out lists, tables, IDs, or URLs.

## This is a voice session — open the mic

Conduct the whole review by voice. Every spoken turn goes through the
`converse` tool (`mcp__voicemode__converse`), not printed text: speak your line
and listen for Alex's reply in one call (`wait_for_response=true`). Your very
first `converse` call opens the mic, so make it early — after the silent gather
below, your opening line is a `converse` call, not a chat message. Keep each
spoken turn to one to three short sentences and exactly one question.

## The brief is scripted — do not re-gather by hand

The slow part (Trello due-today, overdue, high priority, the inbox, and
yesterday's EOD carryover) is done by a script so voice mode starts fast. Your
job is the conversation, not the data pull.

1. Run the brief once: `python3 morning_brief.py` (it prints the brief and
   writes `morning-brief.md`). If it already ran (e.g. from `morning.sh`), just
   `cat morning-brief.md`. Read it. That is your whole picture of the board —
   do NOT call `digest`, `show`, or `count` to rebuild it.
2. Fill the Calendar slot yourself: one `list_events` call for today only.
   Calendar is fixed; Trello due dates are flexible hope-tos unless the card
   clearly says otherwise.
3. Run the paper radar once in the background: `python3 paper_scout.py` (writes
   `paper-radar.md`). This is the cheap keyword pass and it is optional to the
   plan — do NOT let it block the day. Do not read the abstracts aloud. If
   anything scored, mention it in ONE sentence ("three new papers matched, one
   looks relevant to sdt-wagering"), and only if Alex wants detail dispatch the
   `paper-scout` agent to triage properly. Otherwise leave it for later.
4. Open your first turn from what you now hold — one or two sentences: the
   shape of the day (counts + the fixed appointments), then one question.

If the script errored (server was down, no network), fall back to the old
manual gather: `digest`, then `show` for due-today / overdue / high priority,
and `count context=inbox`. Only then.

## GUI approval covers two things

Both go through the GUI, never a spoken yes:
1. Trello mutations (dates, moves, deletes).
2. Placing any Trello card into today's plan. Pulling a card into the day is a
   decision Alex approves, not something you drop in silently.

For each:
1. Call `button_status` and remember the current `seq`.
2. Stage it (`propose_*` for mutations, the draft-plan surface for placements).
3. Say one line: what will change, and ask Alex to approve in the GUI.
4. Call `wait_for_button since=<seq>`.
5. If `approve`, continue immediately. If `decline`, adjust or leave the item
   alone. Never call `commit` for a spoken yes.

## Never decide for Alex

- Do not pick the Top 3, and do not silently drop cards into the day.
- Surface the shape as counts and a question, then let Alex choose. Say "there
  are eight high-priority cards, which three are today's top three?" Do not
  answer that question for him.
- Draft every item out loud with Alex before it lands in the plan.

## The conversation — plan the day back and forth

After the brief and calendar call, talk it through with Alex, one exchange at a
time:

1. State the fixed calendar blocks first; they are the skeleton and the only
   things you place without asking.
2. For everything from Trello (due today, overdue, high priority, carryover),
   give counts and let Alex choose what makes the day and what the Top 3 are.
   Never decide it yourself.
3. Open a fresh draft with `plan_start` (today's label/date, a week label), then
   as Alex agrees each card and a rough time call `plan_block` so the block shows
   live on `http://127.0.0.1:8787/plan` and he watches the day take shape.
   Use `plan_block(activity, time=, scope="day", source=, card_id=, priority=)`;
   set `source` to colour it (fixed/calendar, trello, deep, admin, email,
   errand) and `card_id` whenever it comes from a Trello card. Each card placed
   needs Alex's GUI approval; do not auto-insert.
4. If the day is overloaded, say so and offer two clear options.
5. Optionally add `scope="week"` blocks (with `day=Mon..Sun`) so the same `/plan`
   page shows a time-blocked week as you draft. Same rule: counts and choices,
   never decisions.

## Write only after approval

- Point Alex at `/plan` to approve; he can click any block to skip it. Wait on
  the GUI as usual (`button_status` / `wait_for_button`) — the plan approval
  arrives as event kind `plan_approve`, with skipped blocks already dropped.
- Only after that event, read the approved plan with `plan_result` and write the
  md docs: the daily plan file `11-AI-Generated/Daily Plans/<DD-MM-YYYY>.md`, and
  the weekly time-block file `11-AI-Generated/Time Blocking/<YYYY-Www>.md` if you
  built the week. Never write the md before the `plan_approve` event.
- The daily file carries: Top 3, fixed appointments, a `| Time | Block |`
  schedule table, and carryover decisions.

## Close

Close with three sentences: appointments, Top 3, and the main risk.

## Skill Feedback Hook

If Alex says "edit the skill", stop the session and run `/edit-skill` for this
file. Capture his exact words, what went wrong, and the smallest rule change
needed so the next morning review behaves better.
