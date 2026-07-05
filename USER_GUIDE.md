# How to Use the Trello GTD System

This is the everyday guide for Alex.

## Start It

From this folder:

```bash
python3 trello_server.py
```

Open:
- Board: `http://127.0.0.1:8787/`
- Proposal window: `http://127.0.0.1:8787/proposal`
- Notes staging: `http://127.0.0.1:8787/notes`
- Email drafts: `http://127.0.0.1:8787/emails`

Keep the proposal window visible during voice sessions. That is where you check
what the assistant is about to do.

## Codex Voice Reviews

For Codex-driven reviews with the same local Whisper and Kokoro services:

```bash
./codex-voice.sh morning
./codex-voice.sh endday
./codex-voice.sh review
```

The launcher starts the Trello backend, Whisper, and Kokoro, then opens Codex
with the LifeOS voice prompt. Codex asks you directly for calendar context
before drafting a day or week plan, then uses the plan/proposal GUI for
approval.

The Codex voice session is deliberately narrow: it exposes Trello staging tools,
VoiceMode conversation tools, LifeOS vault read access, generated-vault write
access, and a small shell allowlist for review helpers. Trello `commit` is not
available to Codex; use the GUI Approve button or shortcut.

## The Approval Rule

The assistant can stage changes, but it cannot normally commit them from speech.

Normal loop:
1. You talk to the assistant.
2. It stages a batch.
3. You visually check the proposal window or board banner.
4. You click **Approve** or use the shortcut you configured in the GUI settings.
5. Trello writes happen in the background.
6. The assistant continues to the next item.

Saying "yes", "go", or "approve" should not commit anything. Use the GUI button
or your configured GUI shortcut.

The sync badge tells you whether Trello is still writing.

## What to Say

Daily:
- "Run morning."
- "Plan today."
- "Run endday."
- "Shutdown today."

Inbox:
- "Process my inbox."
- "Run inbox."
- "Clarify my inbox."
- "My inbox is overflowing."
- "Run inbox overflow."

Reviews:
- "Run weekly review."
- "Do my GTD weekly review."
- "Run monthly review."
- "Do a cleanup."

Quick email drafts:
- "Draft that quick email."
- "That's a two-minute email, draft it."
- "Put that email in the drafts page."

Quick planning:
- "What should I do next?"
- "Help me plan the next hour."
- "I have low energy, what should I do?"
- "I have two hours for deep work."

Fixing assistant behavior:
- "Edit the skill."
- "Edit the inbox skill."
- "That was wrong, edit the skill."
- "Next time don't do that, edit the skill."

When you say this, the assistant should update the relevant command file and
log the exact example in `.claude/skill-feedback-log.md`.

## Which Skill to Use

`/morning`
Drafts the whole day (Top 3, blocks, carryover) from the brief and calendar;
you adjust and approve it once on the plan page.

`/endday`
Confirms what got done, stages carryover with sensible defaults you can skip,
writes the EOD note.

`/inbox`
Inbox filing. Handles the normal daily trickle, and switches itself to batch
rescue mode when the inbox is large, stale, or stressful.

`/review`
Weekly GTD review: inbox, Done, deadlines, waiting, projects, next-week plan.

`/monthly`
Higher-level review: project mix, areas pulse, Someday, next month's focus.

`/cleanup`
Board hygiene: stale cards, duplicates, orphaned projects, misfiled cards.

`/plan`
Quick next-action planning.

`/edit-skill`
Safely changes the command docs when the assistant behaves badly.

## Two-Minute Tasks

During inbox processing and reviews, anything that genuinely takes under two
minutes should be done immediately instead of turned into another Trello card.

For quick emails, the assistant should draft them into:

`http://127.0.0.1:8787/emails`

Each draft should have:
- title/name
- who it is to
- the email body

You edit/send it yourself.

## GTD Rules This System Uses

Trello list = context:
- where or how the task gets done
- examples: lab, analysis, write, emails, errands, waiting, someday

Project label = finishable outcome:
- use for things like first-year report, GRAB-NE, manuscript submission
- every active project should have at least one next action

Area = ongoing responsibility:
- health, finances, relationships, general PhD admin, lab upkeep
- do not force these into fake projects

Due date = hope-to date:
- calendar is for hard commitments
- Trello dates are useful planning pressure unless explicitly hard

Reference/info:
- not a Trello task
- goes to Obsidian staging for you to paste/edit later

## Good Corrections to Give

Use concrete feedback:
- "Edit the skill: don't read the whole inbox aloud."
- "Edit the skill: when I decline a batch, ask what was wrong before restaging."
- "Edit the skill: don't turn health into a project."
- "Edit the skill: ask for a date before marking something urgent."

The assistant should log the exact feedback, what went wrong, and how the skill
changed.
