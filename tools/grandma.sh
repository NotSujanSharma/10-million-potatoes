#!/bin/bash
# Grandma from nothing to what the game loads. Run it from the project folder: tools/grandma.sh yard.blend [folder for the raw pictures]
# yard.blend is the scene tools/backyard.sh builds. Needs what tools/timmy.sh needs. Takes about an hour and a half on a laptop; the film can be stopped and started again.
# TO=folder KEEP=1 puts the result somewhere else and leaves the game alone.
set -e; YARD=$1; T=${2:-/tmp/grandma}; TO=${TO:-shaders/yard/grandma}; export WHO=grandma ASSETS=${ASSETS:-$HOME/.cache/timmy-assets/assets}; mkdir -p "$T/raw" "$T/plate" "$T/layer" "$TO"; say() { grep -E '^(moved|kept|lap|picture (empty|plate|full|station)|AT box|panorama|sun through)|Error' || true; }
[ -f "$T/raw/gobo.exr" ] || blender -b "$YARD" -P tools/timmy_light.py -- out="$T/raw" | say                     # the light at her place
for stage in body move dress; do blender -b -P tools/grandma.py -- stage=$stage out="$T" | say; done             # herself, what she does, her clothes cut out
python3 tools/timmy_cloth.py "$T" skirt & python3 tools/timmy_cloth.py "$T" cardigan & wait; python3 tools/grandma_fit.py "$T"      # and how they hang
shot() { nice blender -b "$1" -P tools/grandma_render.py -- dir="$T" "${@:2}" | say; }
[ -f "$T/plate/plate.exr" ] || shot "$YARD" out="$T/plate/" mode=yard frames=0 spp=72                              # her corner of the yard, empty and with everything but her and her chair
shot "$T/dressed.blend" out="$T/layer/" mode=layer frames=station; shot "$T/dressed.blend" out="$T/layer/" mode=layer frames=0:216 spp=32 noise=.02 threads=6 & shot "$T/dressed.blend" out="$T/layer/" mode=layer frames=216:432 spp=32 noise=.02 threads=6 & wait
python3 tools/timmy_grade.py "$T" "$TO"
[ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
