#!/bin/bash
# The roadside at night from nothing to what the game loads. Run it from the project folder: tools/roadside.sh [folder for the raw pictures]
# Needs numpy and pillow (10 or newer) for python3. The full size takes about an hour and a half on a laptop. A quick look: PX=620 SPP=40 tools/roadside.sh
# TO=folder KEEP=1 puts the result somewhere else and leaves the game alone. ONLY=scene, ONLY=films or ONLY=place does a part of the work;
# films and place can run side by side once the scene is there. On a graphics card: DEVICE=OPTIX (or CUDA, HIP), and SPP=512 NOISE=.006 costs little.
# Pictures that are already there are kept, so it can be stopped and started again. After changing tools/roadside.py, empty the folder.
set -e; T=${1:-/tmp/roadside}; PX=${PX:-1875}; SPP=${SPP:-128}; TO=${TO:-shaders/road}; mkdir -p "$T/raw" "$T/film" "$TO"; say() { grep -E '^(saved|DEVICE|RENDER|CLEAN|FILMED|window|packed)|Error' || true; }
[ -f "$T/road.blend" ] || blender -b --factory-startup -P tools/roadside.py -- save="$T/road.blend" 2>&1 | say
[ -f "$T/road.blend" ] || { echo "the scene was not built"; exit 1; }; [ "$ONLY" != scene ] || exit 0
# two cars, three pictures for every frame: the car, its shape with its reflection, what its headlights do
[ "$ONLY" = place ] || for car in "pickup 1" "van -1"; do set -- $car; for what in body mask beam; do nice -n 15 blender -b "$T/road.blend" -P tools/roadside_cars.py -- film="$T/film" who=$1 way=$2 what=$what 2>&1 | say; done; done
if [ "$ONLY" != place ]; then for w in "pickup 73 37" "van 67 34"; do set -- $w; [ "$(ls "$T/film/$1"_body_*.exr | wc -l) $(ls "$T/film/$1"_mask_*.exr | wc -l) $(ls "$T/film/$1"_beam_*.exr | wc -l)" = "$2 $2 $3" ] || { echo "frames are missing: $1"; exit 1; }; done; fi
# the place itself, in strips; the far sides at half the size, because only very wide screens show them
[ "$ONLY" = films ] || for w in "-0.02 0.44 1" "-0.46 0.00 1" "0.42 0.88 1" "-0.88 -0.44 1" "-1.72 -0.86 2" "0.86 1.72 2"; do set -- $w; n="$T/raw/c_$1_$2_-0.26_0.78"; [ -f "${n}_clean.exr" ] && continue
	nice -n 15 blender -b "$T/road.blend" -P tools/roadside_render.py -- out="$n" win=$1,$2,-0.26,0.78 px=$(python3 -c "print($PX/$3)") spp=$SPP noise=${NOISE:-.015} 2>&1 | say
	nice -n 15 blender -b --factory-startup -P tools/roadside_clean.py -- in="${n}_raw.exr" out="$n" 2>&1 | say; [ -s "${n}_clean.exr" ] || { echo "no picture: $n"; exit 1; }; rm -f "${n}_raw.exr"
done
[ -z "$ONLY" ] || exit 0
python3 tools/roadside_grade.py "$T/raw" "$TO" px=$PX; python3 tools/roadside_film.py "$T/film" "$T/raw" "$TO" px=$PX
[ -n "$KEEP" ] || godot --headless --path . --import > /dev/null 2>&1; echo done
