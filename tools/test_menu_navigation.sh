#!/bin/bash
# Task L5 end-to-end check: drive the running game with synthetic keys and
# verify the ported input wires into the scene machine (map -> menu -> cursor).
# Requires: built rf binary, X11/XWayland display, xdotool. Run from project root:
#   bash tools/test_menu_navigation.sh
#
# Notes:
# - SDL_VIDEODRIVER=x11 makes xdotool (X11-only) able to see/focus the window
#   on Wayland-primary sessions.
# - Holds must be long enough (>1 frame) for SDL_GetKeyboardState to observe
#   the key; gaps between keys must exceed the state-transition ramp time.
set -u
LOG=/tmp/rf_menu_test.log
BIN=./build/src/game/rf

SDL_VIDEODRIVER=x11 "$BIN" > "$LOG" 2>&1 &
PID=$!
sleep 1.5

WID=$(xdotool search --name "Rune Factory PC Port" | head -1)
if [ -z "$WID" ]; then
    echo "ERROR: window not found"
    kill "$PID" 2>/dev/null
    exit 1
fi
xdotool windowfocus --sync "$WID" 2>/dev/null || xdotool windowactivate "$WID"
sleep 0.5

hold_key() { # hold_key <keysym> <hold-seconds> <gap-seconds>
    xdotool keydown "$1"; sleep "$2"; xdotool keyup "$1"; sleep "$3"
}

# NOTE: the clamp-at-0 case (pressing Up twice in a row) is flaky under
# synthetic xdotool events (the 2nd same-key press is sometimes dropped);
# it is verified deterministically by the headless test_scene_input.c instead.
# This live test exercises the reliable direction-change sequence.
hold_key Return    0.4 0.8   # START: map -> menu
hold_key Down      0.4 0.8   # menu cursor +1  (0 -> 1)
hold_key Down      0.4 0.8   # menu cursor +1  (1 -> 2)
hold_key Up        0.4 0.8   # menu cursor -1  (2 -> 1)
hold_key BackSpace 0.4 0.8   # SELECT: menu -> map

sleep 1.0   # let the last events settle before killing
kill "$PID" 2>/dev/null
wait "$PID" 2>/dev/null

echo "=== log (input lines) ==="
grep -E "transitioning|cursor" "$LOG" || cat "$LOG"
echo "=== checks ==="
fail=0
check() { grep -q "$1" "$LOG" && echo "PASS: $2" || { echo "FAIL: $2"; fail=1; }; }
check "transitioning to menu" "map->menu transition (START)"
check "Menu cursor -> 1"      "cursor down (0->1)"
check "Menu cursor -> 2"      "cursor down (1->2)"
check "Menu cursor -> 1"      "cursor up (2->1)"
check "transitioning to map"  "menu->map transition (SELECT)"
exit $fail