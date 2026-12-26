#!/bin/bash
# The deep fryer from nothing to what the game loads. Run it from the project folder: tools/deepfryer.sh yard.blend [folder for the raw pictures]
# By the road at night: NIGHT=1 tools/deepfryer.sh road.blend [the same folder]. The scenes are those of tools/backyard.sh and tools/roadside.sh.
# Needs numpy, scipy and Pillow 10 or newer for python3, and a graphics card: DEVICE=OPTIX (default), CUDA, HIP or ONEAPI. About an hour for each place with an RTX 3080, most of it the film; that can be stopped and started again.
# TO=folder KEEP=1 puts the result somewhere else and leaves the game alone.
set -e; SCENE=$(realpath "$1"); T=${2:-/tmp/deepfryer}; mkdir -p "$T"; T=$(realpath "$T"); HERE=$(cd "$(dirname "$0")" && pwd); W=yard; if [ -n "$NIGHT" ]; then W=road; export NIGHT=$SCENE; fi; TO=${TO:-shaders/$W/deepfryer}; mkdir -p "$T/$W/plate" "$T/$W/layer" "$TO"
export WHO=deepfryer DEVICE=${DEVICE:-OPTIX} FRYER_ASSETS=${FRYER_ASSETS:-$HOME/.cache/fryer-assets}; say() { grep -E '^(settled|bake|picture|AT box)|frames|Error' || true; }
python3 tools/deepfryer_get.py "$FRYER_ASSETS"                                                                              # the propane bottle
[ -f "$T/fries_1.npz" ] || blender -b --factory-startup -P "$HERE/deepfryer_sim.py" -- stage=fries out="$T" 2>&1 | say      # the fries come to rest in their baskets
[ -f "$T/gas/done" ] || { blender -b --factory-startup -P "$HERE/deepfryer_sim.py" -- stage=steam out="$T" 2>&1 | say; touch "$T/gas/done"; }      # the steam
shoot() { nice blender -b "$SCENE" -P "$HERE/deepfryer_render.py" -- dir="$T" "$@" 2>&1 | say; }
shoot out="$T/$W/plate/" mode=plate spp=512
shoot out="$T/$W/layer/" mode=layer frames=0:384 spp=96
python3 tools/deepfryer_grade.py "$T" "$TO" $W
[ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
