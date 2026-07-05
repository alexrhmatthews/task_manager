---
description: End-of-day shutdown. Confirm done, reschedule or carry over the rest, and write the EOD note.
model: haiku
allowed-tools: Read, Grep, Glob, Write, Edit, Bash(date *), mcp__trello-tasks__*
---

End-of-day shutdown for Alex. Keep it short and concrete. Never clear the Done
column here. Done is cleared only during weekly review after Alex has seen the
week's wins.

Assume voice mode: short spoken replies, one question at a time, no read-out
lists. See CLAUDE.md "Voice Mode". Completing a card always means moving it to
the Done list, never archiving it, so the week's progress stays reviewable.

Paths:
- Vault: `/home/alexmatthews/Documents/LifeOS/LifeOS`
- Today: `date +%d-%m-%Y`
- EOD output: `11-AI-Generated/EOD/<DD-MM-YYYY>.md`

## GUI-only changes

For every Trello mutation:
1. Call `button_status` and remember `seq`.
2. Stage the batch with `propose_*`.
3. Ask Alex to approve in the GUI.
4. Call `wait_for_button since=<seq>` and continue after the button event.
5. A spoken "yes" is not approval. Do not call `commit` in the normal flow.

## Steps

1. Load today's plan from `11-AI-Generated/Daily Plans/`, falling back to this
   week's time-block file.
2. Ask what got done. If any confirmed-done cards are still open, stage a move
   to the Done list and wait for the button.
3. For planned-but-not-done cards, ask one quick question each: tomorrow, new
   date, someday, or drop/archive.
4. Sweep today's inbox captures. File urgent cards now; leave non-urgent inbox
   cleanup for `/inbox` or `/inbox-overflow`.
5. Stage one batch of due/context/archive changes and wait for the button.
6. Write `11-AI-Generated/EOD/<DD-MM-YYYY>.md` with:
   - one-line day summary
   - done highlights
   - not done today and where each item went
   - tomorrow's likely first move
7. Close with one sentence.

## Skill Feedback Hook

If Alex says "edit the skill", stop the session and run `/edit-skill` for this
file. Capture his exact words, what went wrong, and the smallest rule change
needed so the next shutdown behaves better.
