---
description: Quick planning session. Pick the next useful work from the live Trello board.
model: haiku
allowed-tools: Read, Grep, Glob, mcp__trello-tasks__*
---

Run a quick planning session for Alex. Keep it under two minutes unless he asks
for more depth. Assume voice mode: short spoken turns, one question at a time, no
read-out lists. See CLAUDE.md "Voice Mode".

1. Use `digest` for board pressure; `count context=inbox` for inbox size. Only
   `show` a specific slice if you need it, and summarise rather than reciting.
2. Ask what kind of work is available now if context is unclear: deep work,
   admin, errands, low energy, or social.
3. Recommend the next one to three actions. Favour moving live projects forward:
   if a chosen action belongs to a project, name the project so Alex sees it is
   progressing. If a project has no visible next action, gently flag it.
4. If any Trello changes are needed, use the GUI-only loop:
   `button_status`, stage with `propose_*`, ask Alex to approve in the GUI, then
   `wait_for_button`.

Spoken yes is not approval. Do not call `commit` in the normal flow.

## Skill Feedback Hook

If Alex says "edit the skill", stop the session and run `/edit-skill` for this
file. Capture his exact words, what went wrong, and the smallest rule change
needed so the next planning session behaves better.
