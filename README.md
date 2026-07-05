# LifeOS Task Manager (Trello-backed)

A personal GTD task system whose source of truth is a **Trello board**, driven
conversationally by **Claude Code** through a **custom MCP**, with a local
**board GUI** (live board + proposal window) for visual review.

This README explains the whole system and how to set it up from scratch. For
day-to-day use, read `USER_GUIDE.md`.

---

## 1. What it is

Four layers:

1. **Trello** — the store. Every task is a Trello card. Lists are context
   columns, labels carry tags/priority/project, the card due date is the due
   date. Nothing else holds task state.
2. **`trello_server.py`** — an always-on local backend. It owns *all* Trello
   access (through `trello_client.py`, the single rate-limited path), keeps an
   in-memory cache of the board, writes the daily backup, serves the GUI, and
   exposes a localhost API for the MCP.
3. **`mcp_server.py`** — a thin MCP that Claude Code drives. Its tools
   (`show`, `count`, `digest`, `button_status`, `wait_for_button`,
   `propose_*`, `cancel`) just forward to the
   backend. It never touches Trello directly, so the rate-limit queue stays a
   single chokepoint and the board stays up independent of Claude.
4. **Claude Code or Codex** — the agent. It reads `CLAUDE.md` (the operating
   manual) and uses the MCP tools. You talk to it: "process my inbox",
   "weekly review".

Design goal: **capture everything, see it clearly, never lose a task, and never
act on a batch of cards without seeing exactly which ones first.**

```
Claude Code ──stdio──> mcp_server.py ──localhost──> trello_server.py
   Browser (board + /proposal) ──HTTP──────────────────┤
                                    rate-limit queue ──HTTPS──> Trello API
                                    backups/YYYY-MM-DD.json (each change)
```

---

## 2. Prerequisites

- Linux/macOS with a desktop browser
- **Python 3.10+**
- `pip install -r requirements.txt` (`requests`, `mcp`)
- A **Trello account** and an API key + token (see setup below)
- **Claude Code** — https://claude.com/claude-code

> ⚠️ Contexts use **underscores**, never hyphens (`admin_personal`,
> `low_energy`), kept consistent across the whole taxonomy.

---

## 3. Setup from scratch

```bash
cd ~/Documents/LifeOS/Task_manager
pip install -r requirements.txt
```

**Get Trello credentials:**

1. Go to https://trello.com/power-ups/admin and create a Power-Up (any name) to
   get an **API key**.
2. On that page, use the "Token" link to generate a **token** authorizing your
   account (read + write).
3. Find your **board id**: open the board in the browser; the id is the code in
   the URL `trello.com/b/<BOARD_ID>/...` (the short link works too).

**Configure:**

```bash
cp config.example.json config.json
# edit config.json: api_key, token, board_id, (optional) port
```

`config.json` is gitignored (it holds secrets). Start the backend:

```bash
python3 trello_server.py          # http://127.0.0.1:8787  (+ /proposal)
```

Run Claude Code from this directory; it picks up `.mcp.json` and launches the
`trello-tasks` MCP automatically. For Codex voice reviews, run
`./codex-voice.sh morning` from this directory. The backend must be running for
the tools to work.

---

## 4. The files

| File | Purpose |
|------|---------|
| `CLAUDE.md` | The operating manual Claude reads. Voice/tone, GTD taxonomy, protocols, tool access. **Source of truth for behaviour.** |
| `USER_GUIDE.md` | Alex-facing guide: what to open, what to say, which command to use, and how GUI approval works. |
| `trello_client.py` | The only code that talks to the Trello REST API. Single rate-limit queue (paced ~8/s, 429 backoff), read/write split, board-scoping guard. |
| `trello_server.py` | Always-on backend: board cache, GUI (live board + proposal window), localhost MCP API, daily backup writer, audit log, `--clear-done`. |
| `board_pages.py` | HTML pages served by the backend: board, proposals, notes, and email drafts. |
| `mcp_server.py` | Thin MCP (FastMCP, stdio) exposing the task tools; forwards to the backend. |
| `gtd_map.py` | Single source of truth for the Trello↔GTD mapping (contexts↔lists, labels↔tags/priority/project). |
| `trello_bulk_import.py` | Standalone loader: reads a big Trello JSON export and re-creates it on a target board. Requires `--board`; has `--dry-run`. |
| `config.example.json` | Template for `config.json` (your keys). |
| `.mcp.json` | Registers the MCP with Claude Code. |
| `legacy/` | The old Taskwarrior-based files, kept for reference until this is verified. |
| `memory.md` | Long-lived project notes Claude maintains. |

State/output (all gitignored): `backups/YYYY-MM-DD.json`, `mcp-audit.log`,
`.kanban-proposal.json`, `.kanban-highlight.json`, `.kanban-done-since`,
`obsidian-staging/`, `email-drafts/`.

---

## 5. The taxonomy (GTD)

Full detail in `CLAUDE.md`. Essentials:

- **Contexts** — one primary context per card = which Trello list it's in:
  `inbox lab analysis read write understanding_phd admin_phd admin_personal
  emails social connections errands financial sports low_energy hmw waiting
  tickler someday`.
- **Projects** — a Trello label named `project:<name>` (e.g. `project:grab-ne`).
- **Tags / priority** — Trello labels. Priority labels are recognised
  (`priority-high/med/low`, plus loose `high/medium/low`).
- **Done** — a Trello "Done" list. `--clear-done` archives its cards.

`gtd_map.py` maps list names ↔ contexts, so a board with emoji list names
(`🔬 @lab`) or our created names (`🔬 Lab`) both resolve correctly. Missing
context lists are created on demand (so an empty board bootstraps itself).

---

## 6. Bulk import from a Trello export

For loading a big board (e.g. after a cleanup, or onto a fresh debug board):

```bash
python3 trello_bulk_import.py export.json --board <BOARD_ID> --dry-run   # preview
python3 trello_bulk_import.py export.json --board <BOARD_ID>             # write
```

It refuses to write without an explicit `--board`, so it can't be aimed at the
wrong board by accident. Cards in the source Done list are skipped.

---

## 7. The GUI

### Live board — `trello_server.py` (`/`)

Keep it running in its own terminal. In the browser you can add cards, tick
them off (moves to Done list), drag between columns (moves the Trello list),
edit descriptions inline, set due dates, and cycle priority. These are *your*
direct edits and hit Trello immediately. It polls every 15s so Trello-app edits
show up too. Un-ticking a card in Done sends it back to the list it came from
(read from Trello's move history), not just the first column.

When Claude has staged a proposal, a banner appears with an **✓ Approve**
button: click it or use your configured GUI shortcut to write the staged changes
to Trello, or **✕** to decline. In normal use, spoken approval does not commit
anything. You can bind approve to a key combo or a non-left mouse button in the
settings panel (default `Ctrl+Enter`).

### Proposal window — `/proposal`

Pop this out into its own window. It shows Claude's currently staged changes as
a before → after list, with **✓ Approve · write to Trello** and **Decline**
buttons. Nothing here is real until you approve with the GUI button or shortcut.
Staged cards also get a coloured ring on the main board.

It also carries two always-live extras, independent of what's staged:

- **Inbox total** — a `📥 Inbox · N` badge in the header, counting cards in
  whatever list the board uses as its inbox. Inbox is detected as a concept
  (any list whose name contains "inbox" or 📥), not a fixed name, so it works on
  any board (`gtd_map.is_inbox_list`). Click the badge to peek at the items. The
  same count also shows in the main board's header stats.
- **Voice orb** — an equaliser animation that reacts while Claude is speaking in
  voice mode. It's driven by a signal flag, not audio: your voice MCP / TTS
  layer POSTs to `/api/voice` to toggle it. `GET /api/voice` returns the state.

  ```bash
  curl -XPOST localhost:8787/api/voice -d '{"speaking":true}'    # orb reacts
  curl -XPOST localhost:8787/api/voice -d '{"speaking":false}'   # settles
  curl -XPOST localhost:8787/api/voice -d '{"active":false}'     # leave voice mode
  ```

  `speaking:true` implies `active:true` (in voice mode) and auto-expires after a
  few seconds, so a missed "stopped" ping can't leave the orb stuck on. When not
  active the orb is hidden and the window looks exactly as before.

### Email drafts — `/emails`

Quick two-minute email actions from inbox processing or reviews are drafted into
`email-drafts/YYYY-MM-DD-email-drafts.md`. Open `/emails` to edit and send them
manually. Each draft has a title, recipient, and body.

---

## 8. The agent workflow (propose → GUI approval → background write)

The core loop:

1. Claude stages changes with `propose_*` (they appear in `/proposal` and ring
   the cards on the board).
2. Claude tells you in one line what it proposes.
3. You approve by clicking the **Approve** button in the GUI or using the
   configured GUI shortcut. Spoken "yes" or "approve" is not a commit path in
   normal use.
4. The write happens in the background. The GUI Approve button runs the backend
   commit path, backs the board up first, and appends to `mcp-audit.log`.
   `cancel` / Decline discards.
5. Agents use `button_status` and `wait_for_button` to continue immediately
   after a GUI approval or decline event.

Safety guardrails baked into the MCP/backend:

- **Board scoping** — every write is pinned to the configured board and
  verified (`idBoard`) before touching a card; there is no tool that takes a
  raw board id.
- **No inline writes from tools** — MCP tools only stage; GUI approval applies.
- **Delete = archive** (recoverable) by default; hard delete needs `hard=true`.
- **Rate limiting** — one queue paces all Trello calls; the GUI reads the cache,
  not Trello, so polling never multiplies API traffic.

---

## 9. Backups

Every change writes `backups/YYYY-MM-DD.json` (today's date), overwriting it all
day. So each date file ends up holding that day's final board state: **one file
per day, no scheduler.** A commit also writes the pre-commit state to that file
first, so any commit can be reconstructed from the day's backup.

Note: the store is Trello (cloud), so there's no local task database. The daily
backup is the local copy. See `memory.md` / the vault note on the local-DB
tradeoff if you ever want to read from it for speed.

---

## 10. Review cadence (skills)

The GTD sessions are Claude Code skills in `.claude/commands/`, designed for
voice mode and tiered by model so dailies are fast and cheap:

- `/morning` (sonnet) — drafts the whole day (Top 3, blocks, carryover) from
  the scripted brief and calendar, stages it to the `/plan` page for one GUI
  approval, then writes the day plan to `11-AI-Generated/Daily Plans/`.
- `/endday` (haiku) — shutdown: confirm what got done, stage carryover with
  sensible defaults, write `11-AI-Generated/EOD/<date>.md`.
- `/inbox` (haiku) — the daily filer: contexts, projects, dates on cards; info
  items get recommended vault destinations via `propose_obsidian`. Switches
  itself to batch rescue mode when the inbox is large or stale.
- `/review` (main model + haiku gatherer subagents) — weekly: inbox to zero,
  Done vs plan, next 3 weeks of deadlines (calendar = non-negotiable, Trello
  dates = hope-tos), waiting-for follow-ups, project health and deep review,
  then next week's top outcomes and protected deep-work blocks into
  `11-AI-Generated/Time Blocking/<YYYY-Www>.md`.
- `/monthly` (main model) — direction: projects audit, someday deep review,
  areas pulse, next month's focus.
- `/cleanup` — Trello hygiene: stale, duplicate, orphaned, overdue, and misfiled
  cards.
- `/plan` — quick next-action planning from the live board.
- `/edit-skill` — safely edits command docs from Alex's feedback and logs exact
  examples in `.claude/skill-feedback-log.md`.

The skills apply the GTD two-minute rule: if something genuinely takes under two
minutes, do it immediately instead of making more Trello work. Quick emails are
drafted with `save_email_draft` and reviewed at `/emails`.

A PreToolUse hook (`.claude/hooks/vault-guard.py`) enforces that the agent can
read the whole Obsidian vault but write only inside `11-AI-Generated/`.

Google Calendar holds appointments and hard deadlines; Trello holds todos with
leeway. Connect the claude.ai Google Calendar connector once and the skills
pick the calendar up automatically.
