#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if ! command -v chromium >/dev/null 2>&1; then
  echo "Chromium is missing. Rebuild the Codespace using the devcontainer configuration."
  exit 1
fi

python -m pip install --user -r requirements.txt
python -m playwright install-deps chromium >/dev/null 2>&1 || true

mkdir -p /tmp/runtime
if ! pgrep -x Xvfb >/dev/null 2>&1; then
  Xvfb :1 -screen 0 1360x900x24 -ac >/tmp/xvfb.log 2>&1 &
fi
export DISPLAY=:1

if ! pgrep -f "x11vnc.*5900" >/dev/null 2>&1; then
  x11vnc -display :1 -forever -shared -nopw -rfbport 5900 >/tmp/x11vnc.log 2>&1 &
fi
if ! pgrep -f "websockify.*6080" >/dev/null 2>&1; then
  websockify --web=/usr/share/novnc/ 6080 localhost:5900 >/tmp/novnc.log 2>&1 &
fi

echo "noVNC: port 6080 / App: port 5000"
python app.py
