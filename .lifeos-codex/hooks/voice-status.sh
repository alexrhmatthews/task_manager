#!/usr/bin/env bash
set -u

state="${1:-idle}"
url="http://127.0.0.1:8787/api/voice"

case "$state" in
  speaking)
    payload='{"speaking":true}'
    ;;
  idle)
    payload='{"speaking":false}'
    ;;
  off)
    payload='{"active":false}'
    ;;
  *)
    payload='{"speaking":false}'
    ;;
esac

curl -s -m 2 -X POST "$url" -H 'Content-Type: application/json' -d "$payload" >/dev/null 2>&1 || true
