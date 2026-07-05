# TODO — Trello task system

Running list of outstanding work. Newest priorities at top.

## UI / workflow
- [x] **Nav menu** — a small header link bar on every page to switch between
      **Board** (`/`), **Plan** (`/plan`), **Proposals** (`/proposal`),
      **Notes** (`/notes`), and **Emails** (`/emails`).
- [ ] **Write-status indicator** — wire `/api/writestatus` to a visible
      "writing… / ✓ synced" badge on the board + proposal (+ notes), so the
      background write is legible during the voice flow.
- [ ] **Note stager polish** — decide whether to show the source Trello card as
      a full before → after card beside the proposed note (open question).
- [ ] Faster board catch-up after a background write (currently up to 15s or on
      the worker's post-write refresh).

## Setup (deferred earlier)
- [x] **Slim CLAUDE.md** — done 2026-07-03: invariants stated once in CLAUDE.md,
      duplicated blocks stripped from every command; /clarify deleted,
      /inbox-overflow merged into /inbox (old files in
      `legacy/pre-simplify-2026-07-03/`).
- [ ] **Launcher** — `start.sh` that boots the backend in one command.
- [ ] **Reload settings** — restart the Claude Code session so the new
      `.claude/settings.json` permission allowlist takes effect (no more prompts).

## Capabilities
- [ ] Decide on `propose_done` (green "mark done" as a proposal) vs leaving
      "done" as Alex's manual tick. The workspace already renders the visual.
- [ ] Vault map: fill in "new folders worth creating" if any (left blank).

## Testing / hardening
- [ ] Live-test remaining write ops: move, priority, project, archive/delete,
      create. Only due / edit / note are proven against Trello so far.
- [ ] Clear the leftover demo proposal (staged `data` → Obsidian note).

## Housekeeping
- [ ] Docs: add the write queue, `propose_obsidian`/`propose_edit`, and notes to
      README (CLAUDE.md already updated).
- [ ] Commit the work — everything since the baseline is uncommitted (Alex
      reviews diffs first).
