---
description: End-of-day shutdown. Confirm done, stage carryover with sensible defaults, write the EOD note.
model: haiku
allowed-tools: Read, Grep, Glob, Write, Edit, Bash(date *), mcp__trello-tasks__*
---

End-of-day shutdown for Alex. Target: two minutes. Draft the carryover, do
not interview him about it. Never clear the Done column here; only `/review`
does that.

Paths: vault `/home/alexmatthews/Documents/LifeOS/LifeOS`, today
`date +%d-%m-%Y`, output `11-AI-Generated/EOD/<DD-MM-YYYY>.md`.

## Steps

1. Load today's plan from `11-AI-Generated/Daily Plans/`, falling back to
   this week's time-block file.
2. Ask one question: what got done. Stage moves to Done for everything he
   confirms (completing means moving to Done, never archiving).
3. Draft the carryover with defaults instead of asking per card: unfinished
   planned cards default to tomorrow (or their obvious next date);
   months-overdue or clearly dead cards default to archive. Stage it all in
   the same batch; the GUI skip is his veto. Ask aloud only about a card you
   genuinely cannot judge.
4. Sweep today's inbox captures. File only what is urgent now; leave the rest
   for `/inbox`.
5. One sentence: what is staged, approve in the GUI. Wait for the button per
   the approval loop.
6. Write the EOD note: one-line day summary, done highlights, where each
   unfinished item went, tomorrow's likely first move.
7. Close with one sentence.
