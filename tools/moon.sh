#!/bin/bash
# The Moon behind the third location, from nothing to what the game loads. Run it from the project folder: tools/moon.sh [folder for the raw pictures]
# Needs numpy and pillow (10 or newer) for python3, 1 GB for the scans it fetches and 5 GB of free memory. About five minutes on a graphics card (DEVICE=OPTIX,
# CUDA or HIP), hours without one. A quick look: COARSE=3 PX=620 SPP=32 KEEP=1 TO=/tmp/look tools/moon.sh. KEEP=1 leaves the game alone.
# Strips that are already there are kept, so it can be stopped and started again. After changing the place, empty the folder.
# If Blender is a Flatpak, the folder has to be one it may see, inside your home.
set -e; T=$(realpath -m "${1:-$HOME/.cache/moon}"); IN=$(realpath -m "${ASSETS:-$HOME/.cache/moon-assets}"); TO=$(realpath -m "${TO:-shaders/moon}"); PX=${PX:-1875}; H=$PWD/tools; mkdir -p "$T/raw" "$TO"; say() { grep -E '^(saved|DEVICE|RENDER|rover|counter|queue|window)|Error' || true; }
[ -f "$IN/np/moon_track_04.npy" ] || python3 tools/moon_get.py "$IN"
[ -f "$T/moon.blend" ] || { python3 tools/moon_ground.py "$IN" "$T/ground" coarse="${COARSE:-1}" $([ -n "$KEEP" ] || echo way=src/world/moon_way.gd); blender -b --factory-startup -P "$H/moon.py" -- in="$IN" ground="$T/ground" save="$T/moon.blend" 2>&1 | say; }
[ -f "$T/moon.blend" ] || { echo "the place was not built"; exit 1; }
blender -b "$T/moon.blend" -P "$H/moon_render.py" -- out="$T/raw" win=-1.72,1.72,-0.26,0.78 px="$PX" spp="${SPP:-128}" noise=.01 strips=3 2>&1 | say
python3 tools/moon_grade.py "$T/raw" "$TO" ground="$T/ground" px="$PX" & blender -b "$T/moon.blend" -P "$H/moon_light.py" -- raw="$T/light" out="$TO" 2>&1 | say; wait $!
[ -n "$KEEP" ] || { blender -b --factory-startup -P "$H/moon_rover.py" -- in="$IN" out="$PWD/models/moon_rover.glb" 2>&1 | say; godot --headless --path . --import > /dev/null 2>&1; }; echo done
