#!/bin/bash
# The Fry Cart from nothing to what the game loads. Run it from the project folder: tools/cart.sh yard.blend [folder for the raw pictures]
# Elsewhere: NIGHT=1 tools/cart.sh road.blend, MOON=1 tools/cart.sh moon.blend, HEAVEN=1 tools/cart.sh heaven.blend. The scenes are those of tools/backyard.sh, tools/roadside.sh, tools/moon.sh and tools/heaven.sh.
# SIMS is the folder of tools/deepfryer.sh (default /tmp/deepfryer), whose fries and steam it borrows. Needs numpy, scipy and Pillow 10 or newer for python3, and a graphics card: DEVICE=OPTIX (default), CUDA, HIP or ONEAPI.
# Half an hour to an hour for each place with an RTX 3080, most of it the film; that can be stopped and started again. JOBS=2 films from both ends at once and is nearly twice as fast, if there is memory for the scene twice.
# TO=folder KEEP=1 puts the result somewhere else and leaves the game alone.
set -e; SCENE=$(realpath "$1"); T=${2:-/tmp/cart}; mkdir -p "$T"; T=$(realpath "$T"); HERE=$(cd "$(dirname "$0")" && pwd); SIMS=${SIMS:-/tmp/deepfryer}; N=${JOBS:-1}
W=yard; if [ -n "$NIGHT" ]; then W=road; export NIGHT=$SCENE; elif [ -n "$MOON" ]; then W=moon; export MOON=$SCENE; elif [ -n "$HEAVEN" ]; then W=heaven; export HEAVEN=$SCENE; fi
TO=${TO:-shaders/$W/cart}; mkdir -p "$T/$W/plate" "$T/$W/layer" "$TO"; export DEVICE=${DEVICE:-OPTIX} FRYER_ASSETS=${FRYER_ASSETS:-$HOME/.cache/fryer-assets}
[ -f "$T/art/front.png" ] || python3 tools/cart_sign.py "$T/art"                  # the signwriting
shoot() { nice blender -b "$SCENE" -P "$HERE/cart_render.py" -- art="$T/art" sims="$SIMS" "$@" 2>&1 | { grep -E '^(picture|AT box|STAND)|Error' || true; }; }
shoot out="$T/$W/plate/" mode=plate spp=400
for i in $(seq 0 $((N - 1))); do shoot out="$T/$W/layer/" mode=layer frames=$((i * 432 / N)):$(((i + 1) * 432 / N)) spp=96 & done; wait
python3 tools/cart_grade.py "$T" "$TO" $W                                         # says what belongs into STANDS and _sit() in src/world/fry_cart.gd
python3 tools/cart_grade.py rock src/world/fry_cart_rock.gd
[ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
