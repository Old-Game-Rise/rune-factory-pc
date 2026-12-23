#!/bin/sh
# Launch DeSmuME with the Rune Factory UNDUB ROM.
# Usage: sh tools/launch_emulator.sh [--start-paused] [extra desmume args]
# The ROM is passed read-only from roms/original/; roms/ is never modified.
ROM="roms/original/Rune_Factory_A_Fantasy_Harvest_Moon_(U)(Xenophobia)UNDUB.nds"
exec desmume "$@" "$ROM"