"""Makes the pictures of the game out of what tools/scroll.py photographed: ui/scroll.webp, the long peel, and ui/scroll_roll.webp, its rolled end in 24 positions, 12 across.
python3 tools/scroll_grade.py /tmp/scroll ui      (Pillow 10 or newer: older ones spoil the colours next to what is see-through)"""
import sys, PIL, numpy as np; from PIL import Image
if int(PIL.__version__.split(".")[0]) < 10: raise SystemExit("Error: Pillow 10 or newer is needed")
from scipy import ndimage as nd
D, OUT = sys.argv[1:3]
def warm(p):
    a = np.asarray(Image.open(p).convert("RGBA")).astype(np.float32) / 255; c, m = a[..., :3], a[..., 3]; i = nd.distance_transform_edt(m < .9, return_distances=False, return_indices=True); c = c[i[0], i[1]]
    g = c.mean(2, keepdims=True); c = np.clip(g + (c - g) * 1.16, 0, 1); return (np.dstack([np.clip(c, 0, 1), m]) * 255 + .5).astype(np.uint8)
Image.fromarray(warm(D + "/strip.png")).save(OUT + "/scroll.webp", quality=92, method=6)
f = [warm(D + "/roll_%02d.png" % i) for i in range(24)]; f = [np.where((np.arange(192) < 41)[None, :, None], 0, q).astype(np.uint8) for q in f]      # left of the roll lies the strip itself
s = Image.fromarray(np.vstack([np.hstack(f[:12]), np.hstack(f[12:])])); s.save(OUT + "/scroll_roll.webp", quality=92, method=6); print(s.size)
