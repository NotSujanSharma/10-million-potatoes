#!/bin/bash
# Cousin Timmy from nothing to what the game loads. Run it from the project folder: tools/timmy.sh yard.blend [folder for the raw pictures]
# yard.blend is the scene tools/backyard.sh builds.
# Needs MPFB 2.0.18 (extensions.blender.org) installed in the Blender folder BLENDER_USER_RESOURCES points to, its asset pack
# makehuman_system_assets_cc0.zip unpacked in ASSETS, and numpy, scipy and pillow for python3. Takes about an hour on a laptop; the film can be stopped and started again.
# TO=folder KEEP=1 puts the result somewhere else and leaves the game alone.
set -e; YARD=$1; T=${2:-/tmp/timmy}; TO=${TO:-shaders/yard/timmy}; export ASSETS=${ASSETS:-$HOME/.cache/timmy-assets/assets}; mkdir -p "$T/raw" "$T/plate" "$T/layer" "$TO"; say() { grep -E '^(moved|kept|picture (empty|plate|full|station)|AT box|panorama|sun through)|Error' || true; }
[ -f "$T/raw/gobo.exr" ] || blender -b "$YARD" -P tools/timmy_light.py -- out="$T/raw" | say                     # the light in his corner
for stage in body move dress; do blender -b -P tools/timmy.py -- stage=$stage out="$T" | say; done               # the boy, what he does, his clothes cut out
python3 tools/timmy_cloth.py "$T" tee & python3 tools/timmy_cloth.py "$T" dungarees & wait; python3 tools/timmy_fit.py "$T"      # and how they hang
shot() { nice blender -b "$1" -P tools/timmy_render.py -- dir="$T" "${@:2}" | say; }
[ -f "$T/plate/plate.exr" ] || shot "$YARD" out="$T/plate/" mode=yard frames=0 spp=72                              # his corner of the yard, empty and with everything but him
shot "$T/dressed.blend" out="$T/layer/" mode=layer frames=station; shot "$T/dressed.blend" out="$T/layer/" mode=layer frames=0:182 spp=48 noise=.015 threads=6 & shot "$T/dressed.blend" out="$T/layer/" mode=layer frames=182:363 spp=48 noise=.015 threads=6 & wait
python3 tools/timmy_grade.py "$T" "$TO"
[ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
