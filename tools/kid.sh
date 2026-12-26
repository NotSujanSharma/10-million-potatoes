#!/bin/bash
# The Tray Kid from nothing to what the game loads. Run it from the project folder: tools/kid.sh yard.blend [folder for the raw pictures]
# yard.blend is the scene tools/backyard.sh builds; ASSETS and BLENDER_USER_RESOURCES as for tools/timmy.sh. SKATES=1 films him on roller skates instead.
# Needs numpy, scipy and pillow for python3. Takes one to two hours on a laptop, most of it the film; that can be stopped and started again.
# TO=folder KEEP=1 puts the result somewhere else and leaves the game alone.
set -e; set -o pipefail; YARD=$1; T=${2:-/tmp/kid${SKATES:+_skates}}; TO=${TO:-shaders/yard/kid${SKATES:+_skates}}; export WHO=kid; mkdir -p "$T/raw" "$T/layer" "$TO"; say() { grep -E '^(moved|kept|picture|window|shadow|panorama|sun through)|points|Error' || true; }
[ -f "$T/raw/gobo.exr" ] || blender -b "$YARD" -P tools/timmy_light.py -- out="$T/raw" | say                       # the light where he stands
for s in body move dress; do blender -b -P tools/kid.py -- stage=$s out="$T" | say; done                             # who he is, what he does, what he wears
for n in tee shorts bib panel; do OPENBLAS_NUM_THREADS=1 python3 tools/timmy_cloth.py "$T" $n & done; wait         # how his clothes hang
python3 tools/kid_fit.py "$T"; shoot() { nice blender -b "$T/dressed.blend" -P tools/kid_render.py -- dir="$T" out="$T/layer/" "$@" | say; }; shoot frames=track
shoot frames=0:786:2 spp=28 threads=6 & shoot frames=1:786:2 spp=28 threads=6 & wait
python3 tools/kid_grade.py "$T" "$TO"; godot --headless --path . --import > /dev/null 2>&1; godot --headless --path . -s tools/kid_pack.gd -- "$T" "$TO"
[ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
