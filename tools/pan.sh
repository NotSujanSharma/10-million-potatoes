#!/bin/bash
# The frying pan from nothing to what the game loads. Run it from the project folder: tools/pan.sh yard.blend [folder for the raw pictures]
# yard.blend is the scene tools/backyard.sh builds. Needs numpy, scipy and pillow for python3. Takes about an hour and a half on a laptop, most of it the film; that can be stopped and started again.
# TO=folder KEEP=1 puts the result somewhere else and leaves the game alone.
set -e; YARD=$1; T=${2:-/tmp/pan}; TO=${TO:-shaders/yard/pan}; export WHO=pan PAN_ASSETS=${PAN_ASSETS:-$HOME/.cache/pan-assets}; mkdir -p "$T/raw" "$T/plate" "$T/layer" "$TO"; say() { grep -E '^(settled|tossed|bake|picture|AT box|panorama|sun through)|frames|Error' || true; }
python3 tools/pan_get.py "$PAN_ASSETS"                                                                              # stones, burned ground, bark, rust
[ -f "$T/raw/gobo.exr" ] || blender -b "$YARD" -P tools/timmy_light.py -- out="$T/raw" | say                       # the light where it stands
[ -f "$T/fries.npz" ] || { blender -b --factory-startup -P tools/pan_sim.py -- stage=fries out="$T" | say; python3 tools/pan_fit.py "$T"; }      # the fries fall, are tossed, and find their places again
[ -d "$T/gas/data" ] || blender -b --factory-startup -P tools/pan_sim.py -- stage=fire out="$T" | say              # the fire and the steam
[ -f "$T/plate/glow.exr" ] || nice blender -b "$YARD" -P tools/pan_render.py -- dir="$T" out="$T/plate/" mode=yard spp=72 | say      # its corner of the yard: empty, with the stones, and the light of the fire alone
shot() { nice blender -b --factory-startup -P tools/pan_render.py -- dir="$T" out="$T/layer/" mode=layer frames=$1 spp=32 threads=6 | say; }; shot 0:144 & shot 144:288 & wait
python3 tools/pan_grade.py "$T" "$TO"
[ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
