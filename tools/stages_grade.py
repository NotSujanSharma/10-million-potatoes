"""Makes ui/stage_*.webp out of what tools/stages.py photographed.
python3 tools/stages_grade.py /tmp/stages ui      (Pillow 10 or newer: older ones spoil the colours next to what is see-through)"""
import sys, PIL, numpy as np; from PIL import Image
if int(PIL.__version__.split(".")[0]) < 10: raise SystemExit("Error: Pillow 10 or newer is needed")
from scipy import ndimage as nd
D, OUT = sys.argv[1:3]
for n in ("spud", "raw", "carton"):      # square, with the thing itself in the middle and as large as it goes
    i = Image.open(D + "/%s.png" % n).convert("RGBA"); x0, y0, x1, y1 = i.getchannel("A").point(lambda v: 255 * (v > 20)).getbbox(); s = max(x1 - x0, y1 - y0) + 24; cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    a = np.asarray(i.crop((cx - s // 2, cy - s // 2, cx - s // 2 + s, cy - s // 2 + s)).resize((256, 256), Image.LANCZOS)).copy(); j = nd.distance_transform_edt(a[..., 3] < 230, return_distances=False, return_indices=True); a[..., :3] = a[..., :3][j[0], j[1]]; Image.fromarray(a).save(OUT + "/stage_%s.webp" % n, quality=94, method=6)
for n in ("tube", "tube_slow"): Image.open(D + "/%s.png" % n).convert("RGB").crop((120, 6, 1416, 250)).resize((512, 96), Image.LANCZOS).save(OUT + "/stage_%s.webp" % n, quality=94, method=6)
