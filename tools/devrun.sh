#!/bin/bash
# Run a script on a Tildagon with Dev Screen on: the badge shows the script's name, a
# running timer, its print() output and how it ended (and keeps a record the Dev
# Screen app shows later). Output still comes back here as usual.
#   tools/devrun.sh PORT script.py
# PORT: the badge's serial port (e.g. /dev/serial/by-id/usb-...-if00).
# Copies devscreen.py to the badge root (only when it changed) and the script to
# /devrun_<name>, then runs it through devscreen.run_file().
set -e
PORT=$1; SCRIPT=$2
[ -e "$PORT" ] && [ -f "$SCRIPT" ] || { echo "usage: $0 PORT script.py"; exit 1; }
HERE=$(cd "$(dirname "$0")/.." && pwd)
NAME=$(basename "$SCRIPT")
mp() { mpremote connect "$PORT" resume "$@"; }
mp fs cp "$HERE/devscreen.py" :/devscreen.py >/dev/null 2>&1 || true   # "Up to date" exits 1
mp fs cp -f "$SCRIPT" ":/devrun_$NAME" >/dev/null
mp exec "import sys
sys.modules.pop('devscreen', None)
import devscreen
devscreen.run_file('/devrun_$NAME')"
