#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$ROOT/.venv-autonomy"
PY="$VENV/bin/python"

if [ ! -x "$PY" ]; then
  python3 -m venv "$VENV"
fi

"$PY" -m pip install -r "$ROOT/pc_host/requirements-autonomy.txt"
"$PY" "$ROOT/pc_host/autonomy/face_tracking_demo.py" \
  --config "$ROOT/pc_host/autonomy/config/face_tracking.example.json"

