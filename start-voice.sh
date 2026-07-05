#!/usr/bin/env bash
# One command to bring the whole system up for a voice session:
#   1. the task server (Trello backend + board/proposal GUI on :8787)
#   2. the local VoiceMode services (Whisper STT + Kokoro TTS)
# Safe to run repeatedly: it only starts what is not already up, then reports
# health. Run it with a leading bang in Claude Code:  ! ./start-voice.sh
set -u

export PATH="$HOME/.local/bin:$PATH"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

BOARD_URL="http://127.0.0.1:8787/"
WHISPER_URL="http://127.0.0.1:2022/health"
KOKORO_URL="http://127.0.0.1:8880/health"

# Wait up to $2 seconds for the health URL $1 to respond. Returns 0 if up.
wait_health() {
  local url="$1" secs="${2:-40}"
  for ((i = 0; i < secs; i += 2)); do
    curl -s -m 3 "$url" >/dev/null 2>&1 && return 0
    sleep 2
  done
  return 1
}

# --- 1. task server --------------------------------------------------------
echo "Starting task server (Trello backend + GUI)..."
if pgrep -f "trello_server.py" >/dev/null 2>&1; then
  echo "  already running (:8787)."
else
  ( cd "$REPO" && nohup python3 trello_server.py >"$REPO/server.log" 2>&1 & )
  if wait_health "$BOARD_URL" 25; then
    echo "  up (:8787)."
  else
    echo "  NOT responding. Check $REPO/server.log" >&2
  fi
fi
echo "  board:    http://127.0.0.1:8787/"
echo "  proposal: http://127.0.0.1:8787/proposal"
echo

# --- 2. voice services -----------------------------------------------------
if ! command -v voicemode >/dev/null 2>&1; then
  echo "voicemode CLI not found on PATH (~/.local/bin). Backend is up; voice is not." >&2
  echo "Install with: uvx voice-mode-install --yes" >&2
  exit 1
fi

echo "Starting Whisper (speech-to-text)..."
timeout 30 voicemode service start whisper 2>&1 | tail -1

echo "Starting Kokoro (voice)..."
timeout 30 voicemode service start kokoro 2>&1 | tail -1

echo "Waiting for services to report healthy..."
whisper_ok=no; kokoro_ok=no
wait_health "$WHISPER_URL" 40 && whisper_ok=yes
wait_health "$KOKORO_URL" 60 && kokoro_ok=yes

echo
echo "  whisper: $([ "$whisper_ok" = yes ] && echo 'up (:2022)' || echo 'NOT responding')"
echo "  kokoro:  $([ "$kokoro_ok" = yes ] && echo 'up (:8880)' || echo 'NOT responding')"
echo

if [ "$whisper_ok" = yes ] && [ "$kokoro_ok" = yes ]; then
  echo "All set. In Claude Code, run /voicemode:converse to talk."
  echo "For Codex daily reviews, run: ./codex-voice.sh morning"
  exit 0
else
  echo "One or more voice services did not come up. Check logs:" >&2
  echo "  voicemode service logs whisper" >&2
  echo "  voicemode service logs kokoro" >&2
  exit 1
fi
