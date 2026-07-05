#!/usr/bin/env bash
# Start of day, one command:
#   1. bring the whole stack up (task server + voice services) via start-voice.sh
#   2. generate today's morning brief (Trello + yesterday's EOD) with a script,
#      so voice Claude does almost no tool calls before it starts talking
#   3. drop straight into Claude running /morning
#
# Run it with a leading bang in Claude Code, or from a terminal:
#   ./morning.sh
set -u

export PATH="$HOME/.local/bin:$PATH"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO" || exit 1

# --- 1. stack up (server + voice). Safe to run repeatedly. ------------------
if [ -x "$REPO/start-voice.sh" ]; then
  "$REPO/start-voice.sh"
else
  echo "start-voice.sh not found; starting task server only." >&2
  pgrep -f "trello_server.py" >/dev/null 2>&1 || \
    ( nohup python3 "$REPO/trello_server.py" >"$REPO/server.log" 2>&1 & )
fi

# --- 2. morning brief (deterministic; server should be up from step 1) ------
echo
echo "Building morning brief..."
if python3 "$REPO/morning_brief.py" >/dev/null 2>"$REPO/.morning-brief.err"; then
  echo "  written to morning-brief.md"
else
  echo "  brief generation had trouble; see .morning-brief.err" >&2
fi

# --- 3. into Claude on /morning ---------------------------------------------
if ! command -v claude >/dev/null 2>&1; then
  echo "claude CLI not found on PATH. Brief is ready in morning-brief.md; open Claude and run /morning." >&2
  exit 1
fi

echo
echo "Starting Claude on /morning..."
exec claude "/morning"
