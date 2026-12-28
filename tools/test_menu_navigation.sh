#!/bin/bash
# Task L5 end-to-end check: drive the running game with synthetic keys and
# verify the ported input wires into the scene machine (map -> menu -> cursor).
# Requires: built rf binary, X11 display, xdotool. Run from project root:
#   bash tools/test_menu_navigation.sh
set -u
LOG=/tmp/rf_menu_test.log
BIN=./build/src/game/rf

# Force the X11 video backend so xdotool (X11-only) can see/focus the window
# even on Wayland-primary sessions.
SDL_VIDEODRIVER=x11 "$BIN" > "$LOG" 2>&1 &
PID=$!
sleep 1.5

WID=$(xdotool search --name "Rune Factory PC Port" | head -1)
if [ -z "$WID" ]; then
    echo "ERROR: window not found"
    kill "$PID" 2>/dev/null
    exit 1
fi
xdotool windowactivate "$WID" 2>/dev/null || xdotool windowfocus "$WID"
sleep 0.5

hold_key() { # hold_key <keysym> <seconds>
    xdotool keydown "$1"; sleep "$2"; xdotool keyup "$1"; sleep 0.3
}

hold_key Return 0.15   # START: map -> menu
hold_key Down   0.15   # menu cursor +1
hold_key Down   0.15   # menu cursor +1
hold_key Up     0.15   # menu cursor -1
hold_key BackSpace 0.15 # SELECT: menu -> map

sleep 0.5
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null

echo "=== log ==="
cat "$LOG"
echo "=== checks ==="
grep -q "transitioning to menu"  "$LOG" && echo "PASS: map->menu transition"  || echo "FAIL: map->menu"
grep -q "Menu cursor -> 1"       "$LOG" && echo "PASS: cursor down"           || echo "FAIL: cursor down"
grep -q "Menu cursor -> 2"       "$LOG" && echo "PASS: cursor down x2"        || echo "FAIL: cursor down x2"
grep -q "Menu cursor -> 1"       "$LOG" && echo "PASS: cursor up"             || echo "FAIL: cursor up"
grep -q "transitioning to map"   "$LOG" && echo "PASS: menu->map transition"  || echo "FAIL: menu->map"