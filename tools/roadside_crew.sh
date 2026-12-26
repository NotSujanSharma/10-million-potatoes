#!/bin/bash
# Who works at the roadside at night: Cousin Timmy, Grandma, the frying pan and the Tray Kid (on foot and on skates), photographed again with the lamps of the road.
# Run it from the project folder: tools/roadside_crew.sh road.blend [folder for the raw pictures] [who ...]      road.blend is the scene tools/roadside.sh builds
# Needs what tools/timmy.sh and tools/pan.sh need, and Pillow 10 or newer. DEVICE=OPTIX (or CUDA, HIP) films on a graphics card, about two hours with an RTX 3080; the films can be stopped and started again.
# JOBS=n pictures at a time (3): each takes up to 2 GB of memory. They are the same people as in the yard: only light and pictures differ. KEEP=1 does not import into the game.
set -e; set -o pipefail; export NIGHT=$(realpath "$1"); T=${2:-/tmp/crew}; shift; shift || true; TO=shaders/road; J=${JOBS:-3}; say() { grep -E '^(moved|kept|settled|tossed|picture (empty|plate|glow|station)|panorama|window|shadow|AT box)|Error' || true; }
python3 -c 'import PIL, sys; sys.exit(int(PIL.__version__.split(".")[0]) < 10 and "Pillow 10 or newer is needed: older ones spoil the colours next to what is see-through")'
export ASSETS=${ASSETS:-$HOME/.cache/timmy-assets/assets} PAN_ASSETS=${PAN_ASSETS:-$HOME/.cache/pan-assets} OPENBLAS_NUM_THREADS=1
light() { [ -f "$D/raw/pano.exr" ] || blender -b "$NIGHT" -P tools/timmy_light.py -- out="$D/raw" 2>&1 | say; }
split() { local n=$1 i; shift; for i in $(seq 0 $((J - 1))); do "$@" $((n * i / J)):$((n * (i + 1) / J)) & done; wait; }
sitter() {      # who, how many pictures, clothes
	export WHO=$1; D=$T/$1; mkdir -p "$D"/{raw,plate,layer} $TO/$1; light; if [ ! -f "$D/clothes.npz" ]; then for s in body move dress; do blender -b -P tools/$1.py -- stage=$s out="$D" 2>&1 | say; done; for c in $3; do python3 tools/timmy_cloth.py "$D" $c & done; wait; python3 tools/$1_fit.py "$D"; fi
	blender -b "$NIGHT" -P tools/$1_render.py -- dir="$D" out="$D/plate/" mode=yard frames=0 spp=256 2>&1 | say; shot() { blender -b "$D/dressed.blend" -P tools/${WHO}_render.py -- dir="$D" out="$D/layer/" mode=layer spp=48 noise=.015 frames=$1 2>&1 | say; }
	shot station; split $2 shot; python3 tools/timmy_grade.py "$D" $TO/$1; }
pan() {
	export WHO=pan; D=$T/pan; mkdir -p "$D"/{raw,plate,layer} $TO/pan; python3 tools/pan_get.py "$PAN_ASSETS"; light; [ -f "$D/fries.npz" ] || { blender -b --factory-startup -P tools/pan_sim.py -- stage=fries out="$D" 2>&1 | say; python3 tools/pan_fit.py "$D"; }
	[ -d "$D/gas/data" ] || blender -b --factory-startup -P tools/pan_sim.py -- stage=fire out="$D" 2>&1 | say; blender -b "$NIGHT" -P tools/pan_render.py -- dir="$D" out="$D/plate/" mode=yard spp=256 2>&1 | say
	shot() { blender -b --factory-startup -P tools/pan_render.py -- dir="$D" out="$D/layer/" mode=layer spp=48 frames=$1 2>&1 | say; }; split 288 shot; python3 tools/pan_grade.py "$D" $TO/pan; }
kid() {
	export WHO=kid; D=$T/kid${SKATES:+_skates}; O=$TO/kid${SKATES:+_skates}; mkdir -p "$D"/{raw,layer} $O; light; if [ ! -f "$D/clothes.npz" ]; then for s in body move dress; do blender -b -P tools/kid.py -- stage=$s out="$D" 2>&1 | say; done; for c in tee shorts bib panel; do python3 tools/timmy_cloth.py "$D" $c & done; wait; python3 tools/kid_fit.py "$D"; fi
	shot() { blender -b "$D/dressed.blend" -P tools/kid_render.py -- dir="$D" out="$D/layer/" spp=32 frames=$1 2>&1 | say; }; shot track; split 786 shot; python3 tools/kid_grade.py "$D" $O; godot --headless --path . -s tools/kid_pack.gd -- "$D" $O; }
for w in ${@:-timmy grandma pan kid kid_skates}; do case $w in timmy) sitter timmy 363 "tee dungarees";; grandma) sitter grandma 432 "skirt cardigan";; pan) pan;; kid) kid;; kid_skates) SKATES=1 kid;; esac; done
[ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
