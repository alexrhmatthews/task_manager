# HANDOFF — Trello-backed task system (for the next AI/dev)

This is a debugging-continuation doc. It captures the full current state so you
can continue without the prior chat. Read this, then `README.md` (setup) and
`CLAUDE.md` (agent behaviour/taxonomy). Working dir:
`/home/alexmatthews/Documents/LifeOS/Task_manager`.

Date of this handoff: 2026-07-01. User: Alex (PhD; see CLAUDE.md for tone).

---

## 1. What we're building (and why)

We replaced the old **Taskwarrior**-backed task system with one whose source of
truth is a **Trello board**, driven by a **custom MCP** + an always-on local
**backend** that also serves the existing kanban GUI. The old files are in
`legacy/` (kept until this is fully verified).

Hard requirements from the user:
- Trello is the only store. **No local database.** (Reads come from an in-RAM
  cache + the daily backup file.) Rationale + revisit path: the vault note
  `~/Documents/LifeOS/LifeOS/11-AI-Generated/Productivity System/local-db-tradeoff.md`.
- **Rate limiting is mandatory** — one queue, paced, 429 backoff.
- **Daily backup**: every change writes `backups/YYYY-MM-DD.json` (today's
  date), overwritten all day, so one file per day = that day's final state.
- Keep the **propose → approve → commit** workflow and the GUI (live board +
  proposal window) the user already knows.
- **Safety**: MCP only stages; nothing hits Trello until `commit`; scoped to one
  board; delete = archive (recoverable) by default.
- The board must **mirror the actual Trello lists** (see the pivot in §5).

---

## 2. Architecture

```
Claude Code ──stdio──> mcp_server.py (thin) ──localhost HTTP──> trello_server.py
                                                                   │
   Browser (board + /proposal) ──HTTP──────────────────────────────┤
                                                                   │
                                     rate-limit queue ──HTTPS──> Trello API
                                                                   │
                                     backups/YYYY-MM-DD.json (each change)
```

- **trello_server.py** (always-on, own terminal, port 8787): owns ALL Trello
  access, the in-RAM board cache (refreshed every 15s + after every write), the
  daily backup writer, the audit log, serves the GUI + a localhost `/mcp/*` API.
- **mcp_server.py** (launched by Claude Code via `.mcp.json`): thin FastMCP
  server; every tool just POSTs to `trello_server`'s `/mcp/*`. No Trello here.
- The GUI (`/` board, `/proposal` window) is served by trello_server and reads
  the cache (never Trello directly), so polling can't blow the rate limit.

Two write paths:
- `/api/action` — Alex's own manual board edits, applied to Trello immediately.
- `/mcp/*` — Claude stages proposals; nothing hits Trello until `/mcp/commit`.

---

## 3. Files (all in the working dir unless noted)

| File | Role |
|------|------|
| `trello_client.py` | ONLY code that calls the Trello REST API. Rate-limit queue (`_pace`, ~8/s, 80/10s window, 429 `Retry-After`). Reads vs writes split. `_assert_on_board` scoping guard. `load_config()` reads `config.json`. |
| `trello_server.py` | Backend + GUI + `/mcp/*` API. Cache (`CACHE`,`refresh_cache`), backup (`write_backup`), audit (`audit`), staging (`stage_*`), `commit`, `do_action` (GUI), `handle_mcp`. |
| `board_pages.py` | `PAGE` (live board) + `PROPOSAL_PAGE` HTML, reused verbatim from the old server. |
| `mcp_server.py` | FastMCP tools: `show,count,proposal,propose_delete/move/due/priority/project/tag/add,propose_note,commit,cancel`. |
| `gtd_map.py` | GTD taxonomy constants + label parsing (`parse_labels`, `is_done_list`, `project_label_name`, `PRIORITY_LABEL`). NOTE: list→context remapping is NO LONGER used for the board (see §5); `context_for_list` still exists but is dead for display. |
| `trello_bulk_import.py` | Standalone loader. Mirrors a Trello JSON export: recreates source lists by name+order, places cards in same-named lists. Requires `--board`; has `--dry-run`. |
| `config.json` | Secrets (gitignored). Already filled in & valid. Keys: `api_key,token,board_id,port`. |
| `config.example.json` | Template. |
| `.mcp.json` | Registers the MCP with Claude Code (absolute path to `mcp_server.py`). |
| `requirements.txt` | `requests`, `mcp`. |
| `legacy/` | Old Taskwarrior files (`kanban_server.py`, `tw`, etc.) + a README. Not used. |
| `8oydQL27 - gtd.json` | The user's REAL Trello export (369 cards) — for the eventual real import, not yet imported. |
| `memory.md`, `CLAUDE.md`, `README.md` | Notes / manual / setup. |

State/output (gitignored): `backups/`, `mcp-audit.log`, `.kanban-proposal.json`,
`.kanban-highlight.json`, `.kanban-done-since`.

---

## 4. Data model / mapping

- Trello **list** = board column = a card's "context" (its list NAME, verbatim).
- Trello **label** = tag / priority / project:
  - priority labels: `priority-high|priority-med|priority-low` (also reads loose
    `high/medium/low/urgent/priority`), see `gtd_map.PRIORITY_LABEL`.
  - project label: `project:<name>` prefix.
  - any other label → a tag.
- Card **due** → due date. Internally shaped as `YYYYMMDDT000000Z` so the board
  JS (which slices the first 8 chars) works unchanged.
- Cards carry `uuid` = Trello card id, `id` = card short number (`idShort`).
- "Done" = a list matching `is_done_list` (name starts "done" or has ✅).

---

## 5. IMPORTANT recent pivot: dynamic lists

Originally the board remapped Trello lists onto a FIXED set of 19 GTD contexts
via `gtd_map.context_for_list`. On the user's debug board (lists: `LAB`, `Home`,
`AI_TODO`, `done`) that dumped everything into an `inbox` column, because the
names didn't match. **Fixed** by making the board mirror the actual Trello
lists:

- `list_context_map` now sets context = the list's own name (Done special-cased).
- `build_board` sets `contexts` = live non-done list names in board order,
  `labels` = identity.
- `board_pages.py` render shows ALL columns (removed the "only show inbox when
  empty" special case).
- `ensure_context_list` resolves/creates a list by its exact name.
- Move/add/create validate `to`/`context` against LIVE list names
  (`live_list_names`), not the fixed taxonomy; reopen (undone) → first list.
- `trello_bulk_import.py` recreates source list names verbatim (no remapping).

`gtd_map.CONTEXTS/CONTEXT_LABELS/context_for_list` are now effectively dead for
display. Left in place; safe to remove later. The GTD taxonomy in CLAUDE.md still
describes the INTENDED real board; the software just mirrors whatever exists.

Open UX question raised with the user (undecided): the real board uses emoji
list names (`🔬 @lab`); the board will show those verbatim rather than tidy tag
names. Leave faithful, or normalise display names? Awaiting decision.

---

## 6. Current status: what's VERIFIED vs NOT

VERIFIED:
- All 6 Python files compile.
- Trello **reads** work against the live debug board (credentials + connectivity
  good): `get_lists`/`get_cards` returned 4 lists, 6 cards.
- Pure-logic smoke tests pass: `parse_labels`, `build_board` shaping,
  `resolve_cards` (by context + by ids), staging, `proposal_text`, `show_text`,
  and the dynamic-list model (columns = LAB/Home/AI_TODO, cards in place).
- `trello_bulk_import.py --dry-run` parses the real 369-card export.
- **Trello WRITE, both paths, live (2026-07-01).** MCP path end to end:
  `propose_due` (via Claude Code MCP tool) -> `proposal` -> `commit` set a due
  on a card, confirmed by a direct `get_cards` read (not the cache), then
  reverted; `mcp-audit.log` recorded both ops. Manual path: `POST /api/action`
  `op:due` wrote immediately to Trello and reverted clean (`{"ok":true}`).
  Confirms: MCP is installed & Claude Code reaches the backend; `set_due`,
  commit machinery, audit log, and the `/api/action` path all work.

NOT YET TESTED (do these next):
- **Remaining write ops.** Only `due` has been exercised on each path. Still
  unproven: `move_card`, `set_priority` (label add/remove), `set_project`,
  `archive_card`, `create_card`, and the GUI done/undone/move/description edits.
- **Backup writing** confirmed present (`backups/2026-07-01.json` exists);
  per-commit pre-backup not separately eyeballed.
- **`--clear-done`**, highlight rings on the live board, `/proposal` live poll.
DONE since handoff (2026-07-01, uncommitted):
- **Un-done returns a card to its origin list.** `trello_client.get_card_list_moves`
  + `trello_server.origin_before_done` read Trello's move history; the `undone`
  op sends the card back to the list it left, falling back to the first column
  only if there's no usable history. Verified live (Home card round-tripped).
- **GUI approve control.** New `/api/action` `op:"approve"` runs the same
  `commit` as the MCP tool. Board banner has an ✓ Approve button; `/proposal`
  has Approve · write to Trello + Decline buttons. A configurable approve
  shortcut (key combo or non-left mouse button, stored in localStorage
  `kb_approvebind`, default Ctrl+Enter) is recorded in the ⚙ settings panel and
  honoured on both pages. Verified live via a throwaway server on :8790 (stage
  -> approve -> Trello write -> proposal cleared -> empty-approve graceful).
  NOTE: only tested through the HTTP endpoint + curl; the actual button clicks /
  hotkey JS have NOT been clicked in a browser yet.

REMAINING: the running server (Alex's terminal) must be restarted to pick up
all of the above; a browser click-through of the Approve button + shortcut is
still unverified.

---

## 7. How to run / test

```bash
cd ~/Documents/LifeOS/Task_manager
pip install -r requirements.txt          # ensure `mcp` + `requests`
python3 trello_server.py                 # terminal 1: backend + GUI (:8787)
```
Then in Claude Code (run from this dir so `.mcp.json` loads): use `show`,
`propose_move`, `commit`, etc. The backend must be up for the MCP tools to work.

Quick manual API checks without Claude:
```bash
curl -s localhost:8787/api/board | python3 -m json.tool | head
curl -s -XPOST localhost:8787/mcp/show -d '{"filter":{}}'
curl -s -XPOST localhost:8787/mcp/propose -d '{"kind":"move","to":"Home","filter":{"context":"LAB"}}'
curl -s -XPOST localhost:8787/mcp/proposal -d '{}'
curl -s -XPOST localhost:8787/mcp/commit  -d '{}'      # WRITES to Trello
```

Read-only board inspection (bypasses server):
```bash
python3 -c "from trello_client import TrelloClient as T;c=T();print([l['name'] for l in c.get_lists()])"
```

---

## 8. Debug board state (as of handoff)

Board id is in `config.json`. Lists: `LAB` (3 cards), `Home` (2), `AI_TODO` (1),
`done` (0). 6 open cards total. Safe to experiment on. The REAL board (369 cards,
`8oydQL27 - gtd.json`) will be imported by the user later via
`trello_bulk_import.py`, AFTER a cleanup pass — do not import it without asking.

---

## 9. Gotchas / things to watch

- **config.json** previously had a stray leading backslash (`\{`) that broke JSON
  parsing; fixed. If you see `Expecting value: line 1 column 1`, check for stray
  leading chars/BOM.
- **Extra API calls on writes**: every write method calls `get_card` first for
  board scoping, and `set_priority`/`set_project` also `get_card` + per-label
  add/remove. A large multi-op `commit` = many calls, but the queue paces them
  (~8/s). Fine for now; if it feels slow, consider caching card labels.
- **Rate limiter** lives in `trello_client._pace` (single lock). Don't add a
  second code path to Trello outside `trello_client`.
- **Priority as labels** is unproven on live Trello; verify add/remove works and
  that reading round-trips (`parse_labels`).
- **Emoji list names** on the real board will become column names verbatim; and
  filtering by `context="🔬 @lab"` is awkward — prefer targeting by `ids` from
  `show`. (Design decision still open, see §5.)
- **do_action `undo`** returns "not available on Trello" (Trello has no global
  undo). `color` action is a no-op.
- Git: repo initialised, baseline commit `8b08fb5` on `master`. New work is
  UNCOMMITTED (user reviews diffs first). No GitHub remote (user declined the
  cloud handoff). Don't push without asking.

---

## 10. Suggested next steps

1. Confirm `mcp` is installed; start `trello_server.py`; load the MCP in Claude
   Code.
2. Do a full live write test on the debug board: stage a move via MCP, watch the
   `/proposal` window + ring on the board, `commit`, verify the card moved in the
   Trello app, and confirm `backups/<today>.json` + `mcp-audit.log` updated.
3. Test each op type once (move/due/priority/project/tag/add/delete-archive) on
   the debug board.
4. Test GUI direct edits (tick done, drag, edit text, set due, cycle priority).
5. Only then discuss importing the real board.
