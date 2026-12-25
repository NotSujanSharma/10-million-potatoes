#!/bin/bash
# Grandma's backyard from nothing to what the game loads. Run it from the project folder: tools/backyard.sh [folder for the raw pictures]
# The full size takes the better part of an hour on a laptop. A quick look: PX=600 SPP=16 tools/backyard.sh
# TO=folder KEEP=1 puts the result somewhere else and leaves the game alone.
# Strips that are already there are kept, so it can be stopped and started again. After changing tools/backyard.py, empty the folder.
set -e; T=${1:-/tmp/backyard}; PX=${PX:-2343}; SPP=${SPP:-72}; TO=${TO:-shaders/yard}; mkdir -p "$T/raw" "$T/dev" "$T/light" "$TO"
[ -f "$T/yard.blend" ] || blender -b --factory-startup -P tools/backyard.py -- save="$T/yard.blend"
shot() { [ -f "$1" ] || { nice blender -b "$T/yard.blend" -P tools/backyard_render.py -- out="$T/part.exr" "${@:2}" | grep -E 'RENDER|Error'; mv "$T/part.exr" "$1"; echo "$1"; }; }
for kind in sun shade; do
  [ $kind = sun ] && how="wind=1 spp=$SPP" || how="sun=0 spp=$((SPP / 2))"
  for w in "0.41 0.88 1" "-0.02 0.45 1" "-0.45 0.02 1" "-0.88 -0.41 1" "-1.72 -0.84 2" "0.84 1.72 2"; do set -- $w; shot "$T/raw/${kind}_$1_$2_-0.26_0.78.exr" win=$1,$2,-0.26,0.78 px=$(python3 -c "print($PX/$3)") noise=0.02 $how; done
done
blender -b --factory-startup -P tools/backyard_grade.py -- in="$T/raw" out="$T/dev" px=$PX | grep -E 'window|ground|developed|Error'
# the film everything is developed on, and the yard's light for the game's own things: its sun through the birches, its sky, its reflections
blender -b --factory-startup -P tools/film.py -- out="$T/dev/film.png" | grep Error || true
nice blender -b "$T/yard.blend" -P tools/yard_light.py -- raw="$T/light" out="$T/dev" | grep -E 'sun gets|written|Error'
python3 - "$T/dev" "$TO" <<'P'
import sys; from PIL import Image; Image.MAX_IMAGE_PIXELS = None; a, b = sys.argv[1:]
for n in ("day", "shade"): Image.open(f"{a}/{n}.png").convert("RGB").save(f"{b}/{n}.webp", quality=95, method=4)
for n in ("wind", "leaves"): Image.open(f"{a}/{n}.png").convert("L").save(f"{b}/{n}.png")
P
cp "$T/dev/"{depth.exr,view.exr,film.png,light.gdshaderinc} "$TO/"
[ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
