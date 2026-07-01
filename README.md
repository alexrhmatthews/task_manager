# LifeOS Task Manager

A personal GTD (Getting Things Done) task system built on **Taskwarrior**,
driven conversationally by **Claude Code**, with two **kanban boards** (a
static snapshot and a live, editable web board) for visual review.

This README explains the whole system and how to set it up from scratch on
any Linux machine.

---

## 1. What it is

Three layers working together:

1. **Taskwarrior** — the database and CLI. All tasks live here. Nothing else
   stores task state; the boards and Claude only ever read/write through the
   `task` command.
2. **Claude Code** — an AI agent that reads `CLAUDE.md` (the operating manual)
   and runs the `task` CLI on your behalf. You talk to it in a terminal:
   "process my inbox", "weekly review", "plan today". It never edits the
   Taskwarrior database directly; it shells out to `task`.
3. **Kanban boards** — `kanban.py` (a static HTML snapshot) and
   `kanban_server.py` (a live local web app you can click, drag, type, and
   tick things off in). Both read Taskwarrior; the live one writes back.

The design goal: **capture everything, see it clearly, never lose a task, and
never act on a batch of tasks without seeing exactly which ones first.**

---

## 2. Prerequisites

- Linux (tested on Ubuntu 22.04, X11). macOS works for Taskwarrior + boards;
  the browser-open helper assumes a desktop session.
- **Taskwarrior 2.6.x** (`task`)
- **Python 3.10+** (standard library only — no pip packages needed)
- A web browser
- **Claude Code** (optional but central to the workflow) —
  https://claude.com/claude-code

> ⚠️ **Taskwarrior tag names must not contain hyphens.** A hyphen is parsed as
> the `-tag` (remove) operator, so `+admin-personal` does NOT create a tag — it
> silently overwrites the task description. This whole system uses **underscores**
> in multi-word tags (`admin_personal`, `low_energy`, …). Keep it that way.

---

## 3. Installation (from scratch)

```bash
# 1. Install Taskwarrior + Python
#    Debian/Ubuntu:
sudo apt install taskwarrior python3
#    Arch:   sudo pacman -S task python
#    Fedora: sudo dnf install task python3

# 2. Get this directory onto the machine (clone or copy), then cd into it
cd ~/Documents/LifeOS/Task_manager

# 3. Configure Taskwarrior with the GTD taxonomy (reports, contexts, urgency).
#    Safe to re-run; only appends if not already present.
bash setup-taskwarrior.sh

# 4. (Optional) import existing tasks from a Trello export — see section 6.

# 5. Start the live board (leave this terminal open):
python3 kanban_server.py
#    -> opens http://127.0.0.1:8787 in your browser
```

`kanban_server.py` defines a `color` UDA in Taskwarrior on first run (used for
manual card colours) and seeds the Done-column marker. Nothing else to set up.

If you use Claude Code, run it from this directory so it picks up `CLAUDE.md`
and the slash-commands in `.claude/commands/`.

---

## 4. The files

| File | Purpose |
|------|---------|
| `CLAUDE.md` | The operating manual Claude reads. Voice/tone, the GTD taxonomy, and every protocol (inbox, weekly review, plan, morning, board, data-handling rules). **The source of truth for behaviour.** |
| `setup-taskwarrior.sh` | One-time Taskwarrior config: custom reports (`inbox`, `wait`, `someday`, `tickler`, `review`), urgency coefficients, contexts, colours. |
| `kanban.py` | Static HTML board. Renders a snapshot to `task-board.html` and opens it. Accepts a Taskwarrior filter so you can snapshot any subset. |
| `kanban_server.py` | Live, editable web board (the one you actually work in). Serves a local app that writes changes back to Taskwarrior. Also serves the **proposal window** (`/proposal`) and the real-time highlight channel, and owns the Done-column marker. |
| `tw` | **The agent interface.** A single command-line tool the AI agent drives for every task operation (`tw show`, `tw propose ...`, `tw commit`). Hides all the Taskwarrior/jq/loop work so each action is one fast, low-token command. |
| `trello-import.py` | Converts a Trello JSON export into `task add` commands. Edit its `LIST_MAP` to map your Trello lists to tags. |
| `import-tasks.sh` | A generated import script (output of a past `trello-import.py` run). One-off historical artifact. |
| `.claude/commands/*.md` | Claude Code slash-commands: `/inbox`, `/review`, `/plan`, `/morning`, `/cleanup`. Thin wrappers that invoke the protocols in `CLAUDE.md`. |
| `memory.md` | Long-lived project notes Claude maintains (term dates, weekly-review history, priorities). |
| `.kanban-done-since` | State file: timestamp the Done column counts completions from. Managed by `--clear-done`. |
| `.kanban-highlight.json` | State file: the current set of cards Claude has highlighted as a proposal. Managed by `--highlight` / `--clear-highlight`. |
| `task-board.html` | Generated output of `kanban.py` (git-ignorable). |

---

## 5. The taxonomy (GTD)

Full detail is in `CLAUDE.md`; the essentials:

- **Projects** — multi-step outcomes, `project:name` (e.g. `project:grab-ne`).
  Every project should have at least one next action.
- **Contexts** — one primary context tag per task. Where/how/energy:
  `+inbox +lab +analysis +read +write +understanding_phd +admin_phd
  +admin_personal +emails +social +connections +errands +financial +sports
  +low_energy +hmw +waiting +tickler +someday`
- **Inbox** — `+inbox` is unclarified capture. Process it; never work it.
- **Tickler** — `wait:<date> +tickler` hides a task until its date arrives.
- **Someday** — `+someday`, reviewed periodically, sunk by urgency weighting.

Custom reports from `setup-taskwarrior.sh`: `task inbox`, `task wait`,
`task someday`, `task tickler`, `task review`.

---

## 6. Importing from Trello (optional)

1. Export your Trello board as JSON (Trello: Show Menu → More → Print and
   Export → Export as JSON).
2. Edit `LIST_MAP` in `trello-import.py` so each Trello list name maps to the
   right Taskwarrior tag(s)/attributes. Use **underscored** tag names.
3. Generate and review the import script:
   ```bash
   python3 trello-import.py my-board.json      # writes import-tasks.sh
   less import-tasks.sh                         # review before running
   bash import-tasks.sh                         # execute
   ```
   Or `--dry-run` to just print, `--execute` to import directly.

Everything imports as `+inbox` (or the mapped tag) so you can process it with
`/inbox` afterwards.

---

## 7. The boards

### Static snapshot — `kanban.py`

```bash
python3 kanban.py                    # all pending, grouped by context
python3 kanban.py --by project       # grouped by project
python3 kanban.py +inbox             # any task filter -> just that subset
python3 kanban.py --title "..." 12 34 56   # label + specific IDs
```

Writes `task-board.html` and opens it. Read-only.

### Live board — `kanban_server.py`

```bash
python3 kanban_server.py             # serves http://127.0.0.1:8787
python3 kanban_server.py --port 9000 # alternate port
python3 kanban_server.py --no-open   # don't auto-open a browser
```

Keep it running in its own terminal. In the browser you can:

- **+ add card** at the top of every column → type a description, Enter to
  create the task directly in Taskwarrior with that column's context tag
- **Tick a card off** → completes it (`task done`), moves it to the Done column
- **Click the green ✓ in Done** → un-completes it, back to its context column
- **Drag a card** to another column → re-tags its context
- **Click the description** → edit inline (Enter or click-away saves)
- **Date field** → set / clear the due date
- **Click `!`/`!!`/`!!!`** → cycle priority
- **Ctrl/Cmd+Z** → undo the last card action (done, move, delete, edit…) via
  Taskwarrior's undo stack. While editing text in a card it does normal text
  undo instead.
- **⚙ settings** → toggle "Show Claude's proposals on this board" (turn the
  agent overlay on/off) and "Show colour swatches" (off by default; colours
  persist via the `color` UDA)
- **Decline a proposal** → when Claude has staged something, the banner shows
  an ✕; click it to dismiss the proposal and clear the rings (same as
  `tw cancel`)

The board polls every 15s, so edits you make in the `task` CLI elsewhere show
up automatically.

#### Done column (your weekly accomplishments)

The Done column shows everything completed **since the last manual clear** —
not a rolling 7 days. It is never cleared automatically:

```bash
python3 kanban_server.py --clear-done
```

If you skip a week, completions keep accumulating so nothing goes unseen. This
clear is wired into the weekly-review protocol in `CLAUDE.md`.

#### Real-time proposals (the "watch Claude" workflow)

When Claude is about to act on a set of tasks (especially a delete), it lights
those cards up on your live board so you can see exactly what it means before
confirming:

```bash
# light up a proposed set (colour + label + UUIDs or a task filter)
python3 kanban_server.py --highlight red --label "About to delete: dupes" +inbox
# ...you look at the board, confirm in the terminal, Claude acts, then:
python3 kanban_server.py --clear-highlight
```

The proposed cards pulse in the chosen colour, the rest dim, and a banner shows
the label. The board polls this channel every ~2s, so it feels live. The
highlight is just a small JSON file (`.kanban-highlight.json`) in this folder,
so it works no matter who launched the server.

---

## 8. The agent interface (`tw`) and the proposal window

The system is designed so the AI agent drives **one interface**, not raw
Taskwarrior commands. This keeps every action fast and cheap (few tokens),
and makes it safe (you see and approve changes before they happen).

### `tw` — the only thing the agent runs

```
tw show [filter]              compact, terse list of tasks
tw count [filter]             how many match
tw propose delete <filter>
tw propose move <context> <filter>
tw propose due <YYYY-MM-DD|none> <filter>
tw propose priority <H|M|L|none> <filter>
tw propose project <name|none> <filter>
tw propose tag <+tag/-tag>... <filter>
tw propose add "<desc>" [+tag] [project:x] [due:date] [priority:H|M|L]
tw propose note "<summary>"
tw proposal                   show what's staged
tw commit                     apply staged changes, then clear
tw cancel                     discard staged changes
```

Mutations are never applied directly. The agent stages them (`propose`),
they show up in the proposal window, you approve in the terminal, and the
agent runs `tw commit`. Filters are resolved to UUIDs at stage time, so a
commit stays correct even though Taskwarrior renumbers task IDs after every
delete.

### The proposal window — what you watch

Open `http://127.0.0.1:8787/proposal` (pop it out into its own window). It
shows the currently staged changes as a clear before → after list:

- **delete** — red, struck-through
- **add** — green, with its tags/project/due
- **move** — amber, `from → to`
- **due / priority / project** — old → new
- **tag** — `+added` / `-removed`

It polls every ~1.5s, so proposals appear live as the agent stages them.
Nothing in this window is real until you say "go" and the agent commits.
Meanwhile the main board (`/`) is yours for manual work; staged cards also
get a coloured ring there.

This is the core loop: **you chat to the agent in the terminal while
watching the proposal window; the main board is for doing things by hand.**

## 9. The Claude Code workflow

Run Claude Code from this directory. It reads `CLAUDE.md` and follows the
protocols there. Common entry points (slash-commands in `.claude/commands/`):

- `/morning` — quick briefing: due today, overdue, your top priority
- `/plan` — pick 3–5 tasks for today
- `/inbox` — process `+inbox` items into contexts/projects/tickler/someday
- `/review` — full weekly review (inbox zero, last week, overdue, waiting,
  tickler, someday, project health, next-week planning, clears the Done column)
- `/cleanup` — bulk tidy: overdue, stale, orphan, duplicate, unassigned tasks

Two rules baked into `CLAUDE.md` that keep the system safe:

1. **Preview-before-acting.** Claude won't ask you to confirm a batch action
   without first highlighting that exact set on the live board.
2. **Delete by UUID, never by ID.** Taskwarrior renumbers IDs after every
   deletion, so deleting a list of IDs is unsafe — the list slides as tasks
   vanish. Claude resolves the set to UUIDs first, then deletes by UUID.

---

## 10. Gotchas / lessons baked in

- **No hyphens in tag names.** Use underscores. (See the warning in section 2.)
  `setup-taskwarrior.sh` and `trello-import.py` already use underscores.
- **Batch delete/modify by UUID, not ID.** IDs are positional and renumber.
- **Deleted tasks are recoverable.** `task status:deleted export` lists them;
  restore with `task <uuid> modify status:pending`.
- **The live board must stay running** for the browser app to work. Run it in
  its own terminal (or as a service) rather than backgrounding it ad hoc.

---

## 11. State & config summary

| What | Where |
|------|-------|
| Task database | `~/.task/` (Taskwarrior default) |
| Taskwarrior config | `~/.taskrc` (taxonomy appended by `setup-taskwarrior.sh`) |
| `color` UDA | defined automatically by `kanban_server.py` |
| Done-column marker | `.kanban-done-since` in this folder |
| Highlight (board ring) | `.kanban-highlight.json` in this folder |
| Staged proposal | `.kanban-proposal.json` in this folder |
| Agent behaviour | `CLAUDE.md` + `.claude/commands/` |
| Project notes | `memory.md` |
