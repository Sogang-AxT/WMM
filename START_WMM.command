#!/bin/bash
# WMM macOS launcher — Apple Silicon and Intel (Python 3.10+).
cd -- "$(dirname -- "$0")" || exit 1
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin:$PATH"
export PYTHONUTF8=1
fail() {
  printf '\n%s\n' "$1"
  printf 'Press Return to close this window... '
  read -r _
  exit 1
}
PY=""
for candidate in python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
  if "$candidate" -c 'import sys; assert sys.version_info >= (3,10)' >/dev/null 2>&1; then
    PY="$candidate"
    break
  fi
done
if [ -z "$PY" ]; then
  fail 'Python 3.10 or newer is required. Install from https://www.python.org/downloads/macos/ and open this file again.'
fi
if [ ! -f browser_app.py ]; then fail 'Extract the entire WMM folder first.'; fi
if [ ! -x .venv/bin/python ] || ! .venv/bin/python -c 'import sys; assert sys.version_info >= (3,10)' >/dev/null 2>&1; then
  echo 'Preparing local Python environment...'
  "$PY" -m venv .venv || fail 'Could not create .venv. Install a recent Python from python.org and try again.'
fi
if ! .venv/bin/python -c 'import serial' >/dev/null 2>&1; then
  echo 'Installing pyserial for ESP32 (internet required for first setup)...'
  .venv/bin/python -m pip install --disable-pip-version-check pyserial==3.5 || echo 'pyserial install failed. Screen mode is available; reconnect internet and restart for USB.'
fi
echo 'WMM starting. Keep this Terminal window open.'
.venv/bin/python -u browser_app.py
status=$?
if [ "$status" -ne 0 ] && [ "$status" -ne 130 ]; then fail 'WMM startup failed. See the error above.'; fi
