#!/usr/bin/env bash
# Start a LifeOS voice-review session in Codex.
#
# Examples:
#   ./codex-voice.sh morning
#   ./codex-voice.sh endday
#   ./codex-voice.sh review
#   ./codex-voice.sh --check
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CODEX_BIN="${CODEX_BIN:-codex}"
MODE="${1:-morning}"

usage() {
  cat <<'EOF'
Usage: ./codex-voice.sh [morning|endday|inbox|review|monthly|plan|cleanup]
       ./codex-voice.sh --check

Starts the local task backend, Whisper, Kokoro, then launches Codex with the
LifeOS voice prompt, Trello MCP allowlist, VoiceMode MCP, and a narrow Bash
allowlist hook.
EOF
}

CHECK_ONLY=0
case "$MODE" in
  -h|--help)
    usage
    exit 0
    ;;
  --check)
    CHECK_ONLY=1
    MODE="morning"
    ;;
  morning|endday|inbox|review|monthly|plan|cleanup)
    ;;
  *)
    usage >&2
    exit 2
    ;;
esac

PROMPT_FILE="$REPO/.lifeos-codex/prompts/lifeos-voice.md"
BASH_POLICY="$REPO/.lifeos-codex/hooks/bash-allowlist.py"
VOICE_STATUS="$REPO/.lifeos-codex/hooks/voice-status.sh"

TRELLO_TOOLS='["show","count","digest","proposal","button_status","wait_for_button","propose_delete","propose_move","propose_due","propose_priority","propose_project","propose_tag","propose_add","propose_edit","propose_note","propose_obsidian","save_note","save_email_draft","plan_start","plan_block","plan_show","plan_clear","plan_result","cancel"]'
VOICE_TOOLS='["converse","pause_conversation"]'

CODEX_ARGS=(
  --cd "$REPO"
  --add-dir "/home/alexmatthews/Documents/LifeOS/LifeOS/11-AI-Generated"
  --ask-for-approval untrusted
  -c 'features.hooks=true'
  -c 'default_permissions="lifeos-voice"'
  -c 'permissions.lifeos-voice.description="LifeOS voice reviews: repository write, LifeOS vault read, generated-vault write, localhost voice/backend network."'
  -c 'permissions.lifeos-voice.extends=":workspace"'
  -c 'permissions.lifeos-voice.filesystem={"/home/alexmatthews/Documents/LifeOS/LifeOS"="read"}'
  -c 'permissions.lifeos-voice.network.enabled=true'
  -c 'permissions.lifeos-voice.network.domains={"127.0.0.1"="allow",localhost="allow"}'
  -c 'mcp_servers.trello-tasks.command="python3"'
  -c "mcp_servers.trello-tasks.args=[\"$REPO/mcp_server.py\"]"
  -c "mcp_servers.trello-tasks.cwd=\"$REPO\""
  -c 'mcp_servers.trello-tasks.default_tools_approval_mode="auto"'
  -c "mcp_servers.trello-tasks.enabled_tools=$TRELLO_TOOLS"
  -c 'mcp_servers.trello-tasks.disabled_tools=["commit"]'
  -c 'mcp_servers.trello-tasks.startup_timeout_sec=20'
  -c 'mcp_servers.voicemode.command="/home/alexmatthews/.local/bin/voicemode-mcp-launcher"'
  -c "mcp_servers.voicemode.enabled_tools=$VOICE_TOOLS"
  -c 'mcp_servers.voicemode.default_tools_approval_mode="auto"'
  -c 'mcp_servers.voicemode.startup_timeout_sec=30'
  -c 'mcp_servers.voicemode.tool_timeout_sec=180'
  -c 'mcp_servers.voicemode.env={VOICEMODE_TOOLS_ENABLED="converse",VOICEMODE_STT_BASE_URLS="http://127.0.0.1:2022/v1",VOICEMODE_TTS_BASE_URLS="http://127.0.0.1:8880/v1",VOICEMODE_PREFER_LOCAL="true",VOICEMODE_VOICES="af_sky",VOICEMODE_DEFAULT_LISTEN_DURATION="120",VOICEMODE_DISABLE_SILENCE_DETECTION="false",VOICEMODE_SILENCE_THRESHOLD_MS="1000"}'
  -c "hooks.PreToolUse=[{matcher=\"^Bash$\",hooks=[{type=\"command\",command=\"python3 $BASH_POLICY\",timeout=10}]},{matcher=\"^mcp__voicemode__converse$\",hooks=[{type=\"command\",command=\"bash $VOICE_STATUS speaking\",timeout=5}]}]"
  -c "hooks.PostToolUse=[{matcher=\"^mcp__voicemode__converse$\",hooks=[{type=\"command\",command=\"bash $VOICE_STATUS idle\",timeout=5}]}]"
)

if [ "$CHECK_ONLY" -eq 1 ]; then
  exec "$CODEX_BIN" "${CODEX_ARGS[@]}" mcp list
fi

cd "$REPO"
"$REPO/start-voice.sh"

if [ "$MODE" = "morning" ]; then
  python3 morning_brief.py >/dev/null 2>"$REPO/.morning-brief.err" || true
fi

PROMPT=$(cat <<EOF
Run the LifeOS Codex voice workflow for mode: $MODE.

Read $PROMPT_FILE, then read CLAUDE.md and .claude/commands/$MODE.md.
Use the Trello and VoiceMode MCP tools configured for this session.
Ask Alex directly for calendar context before drafting any day or week plan.
Do not call Trello commit; GUI approval is the only commit path.
EOF
)

exec "$CODEX_BIN" "${CODEX_ARGS[@]}" "$PROMPT"
