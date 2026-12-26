#!/bin/bash
# Who works on the Moon and in heaven: Cousin Timmy, Grandma, the frying pan and the deep fryer, photographed again in the light of that place. On the Moon the two of them wear helmets.
# Run it from the project folder: tools/far_crew.sh moon moon.blend [folder for the raw pictures] [who ...]      or: tools/far_crew.sh heaven heaven.blend ...      The scenes are those of tools/moon.sh and tools/heaven.sh.
# Needs what tools/roadside_crew.sh and tools/deepfryer.sh need. DEVICE=OPTIX (or CUDA, HIP) films on a graphics card, about an hour and a half for each place with an RTX 3080; it can be stopped and started again.
# They are the same people as in the yard: the folder of tools/roadside_crew.sh holds their bodies and clothes, the fries and the fire, and saves simulating them once more. JOBS=n pictures at a time (3). KEEP=1 does not import into the game.
set -e; set -o pipefail; W=$1; SCENE=$(realpath "$2"); T=$(realpath -m "${3:-/tmp/crew}"); shift; shift; shift || true; J=${JOBS:-3}; H=$PWD/tools; case $W in moon) export MOON=$SCENE;; heaven) export HEAVEN=$SCENE;; *) echo "moon or heaven?"; exit 1;; esac
say() { grep -E '^(moved|kept|settled|tossed|picture (empty|plate|glow|still|flame|station)|panorama|AT box)|Error' || true; }
export ASSETS=${ASSETS:-$HOME/.cache/timmy-assets/assets} PAN_ASSETS=${PAN_ASSETS:-$HOME/.cache/pan-assets} FRYER_ASSETS=${FRYER_ASSETS:-$HOME/.cache/fryer-assets} OPENBLAS_NUM_THREADS=1
place() { export WHO=$1; K=$T/$1; D=$T/$W/$1; TO=${OUT:-shaders/$W}/$1; mkdir -p "$K" "$D"/{raw,plate,layer} "$TO"; }      # K: what is the same everywhere, D: what belongs to this place
share() { for f in "$@"; do ln -sfn "$K/$f" "$D/$f"; done; }
light() { [ -f "$D/raw/pano.exr" ] || blender -b "$SCENE" -P "$H/timmy_light.py" -- out="$D/raw" 2>&1 | say; }
split() { local n=$1 i; shift; for i in $(seq 0 $((J - 1))); do "$@" $((n * i / J)):$((n * (i + 1) / J)) & done; wait; }
full() { local n=$(ls "$D/$2" | grep -cE '^[0-9]{3}\.exr$' || true); [ "$n" = "$1" ] || { echo "Error: $WHO has $n of $1 pictures; run it again"; exit 1; }; }
sitter() {      # who, how many pictures, clothes
	place $1; if [ ! -f "$K/clothes.npz" ]; then for s in body move dress; do blender -b -P "$H/$1.py" -- stage=$s out="$K" 2>&1 | say; done; for c in $3; do python3 tools/timmy_cloth.py "$K" $c & done; wait; python3 tools/$1_fit.py "$K"; fi
	share clothes.npz skin_body.npz bones.npz dressed.blend; light; blender -b "$SCENE" -P "$H/$1_render.py" -- dir="$D" out="$D/plate/" mode=yard frames=0 spp=256 2>&1 | say
	shot() { blender -b "$(realpath "$K/dressed.blend")" -P "$H/${WHO}_render.py" -- dir="$D" out="$D/layer/" mode=layer spp=48 noise=.015 frames=$1 2>&1 | say; }; [ -f "$D/layer/station.exr" ] || shot station; split $2 shot; full $2 layer; python3 tools/timmy_grade.py "$D" "$TO"; }
pan() {
	place pan; python3 tools/pan_get.py "$PAN_ASSETS"; [ -f "$K/fries.npz" ] || { blender -b --factory-startup -P "$H/pan_sim.py" -- stage=fries out="$K" 2>&1 | say; python3 tools/pan_fit.py "$K"; }; [ -d "$K/gas/data" ] || blender -b --factory-startup -P "$H/pan_sim.py" -- stage=fire out="$K" 2>&1 | say
	share fries.npz gas; light; blender -b "$SCENE" -P "$H/pan_render.py" -- dir="$D" out="$D/plate/" mode=yard spp=256 2>&1 | say
	shot() { blender -b --factory-startup -P "$H/pan_render.py" -- dir="$D" out="$D/layer/" mode=layer spp=48 frames=$1 2>&1 | say; }; split 288 shot; full 288 layer; python3 tools/pan_grade.py "$D" "$TO"; }
deepfryer() {      # steel is a mirror: every picture is taken in the whole place, one after the other, because that takes a lot of memory
	place deepfryer; python3 tools/deepfryer_get.py "$FRYER_ASSETS"; [ -f "$K/fries_1.npz" ] || blender -b --factory-startup -P "$H/deepfryer_sim.py" -- stage=fries out="$K" 2>&1 | say; [ -f "$K/gas/done" ] || { blender -b --factory-startup -P "$H/deepfryer_sim.py" -- stage=steam out="$K" 2>&1 | say; touch "$K/gas/done"; }
	share fries_0.npz fries_1.npz gas; mkdir -p "$D/$W/plate" "$D/$W/layer"; shoot() { blender -b "$SCENE" -P "$H/deepfryer_render.py" -- dir="$D" "$@" 2>&1 | say; }
	shoot out="$D/$W/plate/" mode=plate spp=512; shoot out="$D/$W/layer/" mode=layer frames=0:384 spp=96; full 384 $W/layer; python3 tools/deepfryer_grade.py "$D" "$TO" $W; }
for w in ${@:-timmy grandma pan deepfryer}; do case $w in timmy) sitter timmy 363 "tee dungarees";; grandma) sitter grandma 432 "skirt cardigan";; pan) pan;; deepfryer) deepfryer;; esac; done
[ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
