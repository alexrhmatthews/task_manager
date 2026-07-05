---
description: Rescue mode for an overflowing Trello inbox. Process in small visible batches without forcing a full review.
allowed-tools: Read, Grep, Glob, mcp__trello-tasks__*
---

Overflow inbox rescue for Alex. Use this when the inbox has piled up, he is
behind on clarifying, or he asks for help digging out. The goal is momentum and
trust, not perfect taxonomy in one heroic pass.

## Principles

- Work in batches of 5 to 8 cards.
- Do not read the whole inbox aloud.
- Do not ask open-ended questions. Offer two or three GTD-valid options.
- Prefer a good next action over a perfect project structure.
- Stop after a useful tranche if energy drops. Leave a clear restart point.
- Every mutation is GUI-only. Spoken yes is not approval.
- Batch mode, not card-by-card. For a big inbox the normal one-question-per-card
  coaching is too slow, so group cards by theme and apply your best-guess
  contexts, projects, and note routing in a batch. Alex approves or declines the
  whole batch in the GUI, which is where he corrects your guesses.
- Before staging moves, call `digest` once to read the exact context column
  names (they include emoji, for example "📋 @Admin - PhD"). Use those exact
  strings as the `to` value or `propose_move` will not match the list.
- Expect most cards to be notes, quotes, ideas, or lessons, not tasks. Those are
  reference: route them to Obsidian staging with `propose_obsidian`, do not leave
  them as Trello cards.
- Alex can skip individual items in the proposal window (they grey out and are
  logged to `proposal-workspace.md`). Read that file before each batch and do not
  re-propose anything he has already skipped. If the approved `ops` count is
  lower than what you staged, he skipped some; carry on, do not re-add them.

## Button loop

Before each staged batch:
1. Call `button_status` and remember `seq`.
2. Stage moves, edits, dates, projects, tags, archives, or Obsidian notes with
   `propose_*`.
3. Say one sentence: "I staged X: A, B, C. Approve in the GUI if that looks right."
4. Call `wait_for_button since=<seq>`.
5. If approved, immediately continue to the next batch. If declined, ask what
   was wrong, restage a smaller batch, or leave those cards untouched.

## Batch order

1. Fast wins:
   - obvious duplicates
   - already done
   - junk
   - pure reference/info for Obsidian staging

2. Clear actions:
   - verb-first card title
   - one context list
   - project label only when it supports an active outcome
   - due date only when stated, implied, or useful for renegotiation

3. Sticky cards:
   - vague project outcomes
   - emotional/admin avoidance
   - "research idea" items
   - items needing Alex's memory

4. Parking:
   - Waiting needs a named person/system and usually a follow-up date.
   - Tickler needs a date.
   - Someday is for real not-now items, not a guilt drawer.

## Project vs area guidance

- Project: a finishable outcome with more than one step, such as "submit first
  year report" or "run GRAB-NE analysis". Use `project:<name>` labels and make
  sure there is at least one visible next action.
- Area: an ongoing responsibility with no finish line, such as health,
  finances, relationships, PhD admin, lab upkeep. Do not force area upkeep into
  fake projects. Keep actions in the right context and use tags only if useful.
- Reference: non-actionable knowledge goes to Obsidian staging, not Trello.

## Creating projects as you go

During a big reorg, new projects will surface (a cluster of cards all about one
finishable outcome). When that happens:
- Name the project in short form, consistent with existing ones (for example
  `grab-ne`, `first-year-report`).
- Tag every card in that cluster with `propose_project value=<name>` in the same
  batch, so the project is populated as it is created.
- Add one index card to the Projects column for the new project (get the
  Projects list's exact name from `digest`, then `propose_add` a card there
  carrying its `project:<name>` label). Make sure the project has one visible
  next action in a context column.
- Do not projectify areas (health, finances, admin, lab upkeep). Only create a
  project for a genuinely finishable outcome. When unsure, ask once.
- Keep a running short list of projects created this session and report it at the
  close so Alex can sanity-check the new structure.

## Close

Report:
- starting inbox count
- ending inbox count
- number archived, clarified, waiting, tickler, someday, and notes staged
- any unresolved cards that need Alex's memory next time

## Skill Feedback Hook

If Alex says "edit the skill", stop the session and run `/edit-skill` for this
file. Capture his exact words, what went wrong, and the smallest rule change
needed so the next overflow pass behaves better.
