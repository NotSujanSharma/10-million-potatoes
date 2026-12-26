#!/bin/bash
# Heaven from nothing to what the game loads. Run it from the project folder: tools/heaven.sh [folder for the raw pictures]
# Needs numpy, pillow (10 or newer) and numba for python3, and a graphics card: DEVICE=OPTIX (or CUDA, HIP). About an hour. A quick look: PX=460 SPP=32 SKYSPP=24
# TO=folder KEEP=1 puts the result somewhere else and leaves the game alone. ONLY=scene, sky or place does a part of the work.
# Pictures that are already there are kept, so it can be stopped and started again. After changing tools/heaven_sky.py or heaven.py, empty the folder raw.
set -e; T=${1:-/tmp/heaven}; H="$(cd "$(dirname "$0")" && pwd)"; PX=${PX:-1875}; SPP=${SPP:-256}; SKYSPP=${SKYSPP:-128}; SKYPX=${SKYPX:-$((PX * 2 / 3))}; TO=${TO:-shaders/heaven}; PY=${PY:-python3}; mkdir -p "$T/clouds" "$T/raw" "$TO"; say() { grep -E '^(saved|DEVICE|RENDER|CLEAN|grown|packed|window)|Error:' || true; }
if [ ! -f "$T/clouds/sea.vdb" ]; then $PY "$H/heaven_clouds.py" "$T/clouds"; blender -b --factory-startup -P "$H/heaven_vdb.py" -- "$T/clouds" 2>&1 | say; rm -f "$T"/clouds/*.npy; fi
[ -f "$T/pano.exr" ] || blender -b --factory-startup -P "$H/heaven_sky.py" -- clouds="$T/clouds" out="$T/pano" pano=1536 spp=192 png=1 2>&1 | say
[ -f "$T/heaven.blend" ] || blender -b --factory-startup -P "$H/heaven.py" -- clouds="$T/clouds" pano="$T/pano.exr" save="$T/heaven.blend" 2>&1 | say
[ -f "$T/heaven.blend" ] || { echo "the scene was not built"; exit 1; }; [ "$ONLY" != scene ] || exit 0
# the terrace, then the clouds; the far sides at half the size, because only very wide screens show them; clouds are soft, two thirds of the size do. The noise is taken out while the next picture is made
W="0.42 0.88 1;-0.02 0.44 1;-0.46 0.00 1;-0.88 -0.44 1;0.86 1.72 2;-1.72 -0.86 2"; rm -f "$T"/raw/*.ok "$T/raw/end"
clean() { n="${1%.ok}"; blender -b --factory-startup -P "$H/roadside_clean.py" -- in="${n}_raw.exr" out="$n" alpha=1 2>&1 | say; [ -s "${n}_clean.exr" ] || { echo "Error: no picture: $n"; exit 1; }; rm -f "${n}_raw.exr" "$1"; }
export -f clean say; export H; ( while :; do e=0; [ ! -f "$T/raw/end" ] || e=1; find "$T/raw" -name "*.ok" -print0 | xargs -0 -r -P 2 -I{} bash -c 'clean "{}"'; [ $e = 0 ] || exit 0; sleep 1; done ) & C=$!
for f in "$T"/raw/*_raw.exr; do [ -f "$f" ] && touch "${f%_raw.exr}.ok"; done
[ "$ONLY" = sky ] || blender -b "$T/heaven.blend" -P "$H/heaven_render.py" -- strips="$W" folder="$T/raw" px=$PX spp=$SPP noise=${NOISE:-.008} 2>&1 | say
[ "$ONLY" = place ] || blender -b --factory-startup -P "$H/heaven_sky.py" -- clouds="$T/clouds" strips="$W" folder="$T/raw" px=$SKYPX spp=$SKYSPP noise=${NOISE:-.008} 2>&1 | say
touch "$T/raw/end"; wait $C
[ -z "$ONLY" ] || exit 0
$PY "$H/heaven_grade.py" "$T/raw" "$TO" px=$PX pano="$T/pano.exr" ${PRINT:+print=$PRINT}; [ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
